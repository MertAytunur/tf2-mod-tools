"""Tag Force 5 deck editor - local web UI.  Run:  python deck_editor.py   (opens http://127.0.0.1:8737)"""
import sys, os, re, json, glob, struct, subprocess, datetime, collections, webbrowser, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, export_decks, build
ROOT = os.path.abspath(os.path.join(HERE, '..'))
PORT = 8732   # TF3 editor uses 8733, TF5 8737, TF6 8736; different ports so they can run side by side
C = cards.load()
BYNAME = {v.lower(): k for k, v in C.items()}
def custom_list():
    """Limits from custom_banlist.txt (the Zombie / September 2007 list, tools/zombie_banlist.py)."""
    out, lim = {}, None
    for raw in open(os.path.join(ROOT, 'custom_banlist.txt'), encoding='utf-8'):
        s = raw.strip()
        if not s or s.startswith('//') or s.lower().startswith('name'): continue
        if s.startswith('['): lim = {'[forbidden]': 0, '[limited]': 1, '[semi-limited]': 2}.get(s.lower()); continue
        if lim is not None and s.lower() in BYNAME: out[BYNAME[s.lower()]] = lim
    return out
BAN = custom_list()
FORBIDDEN_ALLOWED = 1   # owner, 2026-12-12: "1 forbidden card is not a illegal deck" (one copy of one forbidden card, as the game allows)
EXTRA_KINDS = {0x05, 0x07}   # TF3/TF5 page codes for Fusion (TF2 has no Synchros)
TF2_KIND = {0: 1, 1: 3, 2: 5, 3: 7, 4: 9, 5: 11, 6: 13, 7: 15, 8: 17, 9: 19, 11: 23, 13: 27, 14: 29}

def card_texts():
    """Effect text decoded from the game (tools/card_text.json); $mNNNN references become card names."""
    try: raw = json.load(open(os.path.join(HERE, 'card_text.json'), encoding='utf-8'))
    except Exception: return {}
    ref = lambda m: C.get(int(m.group(1)), '?')
    return {k: re.sub(r'\$m(\d+)', ref, v).replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10)).strip() for k, v in raw.items()}
TEXTS = card_texts()

def card_table():
    prop = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
    out = []; seen = set()
    for i in range(1, len(prop) // 8):
        a, b = struct.unpack_from('<II', prop, i * 8)
        # TF2 layout: id bits 0-12, ATK/10 13-21, DEF/10 22-30; kind 0-3, attribute 4-7, level 8-11, spell/trap
        # subtype 12-14, race 15-19. The page uses TF3/TF5 kind codes, so TF2's are mapped (10 = token: skipped).
        cid = a & 0x1fff; kind = TF2_KIND.get(b & 0xf)
        if kind is None or cid in seen: continue
        seen.add(cid)
        out.append([cid, C[cid], kind, b >> 4 & 0xf, b >> 15 & 0x1f, b >> 8 & 0xf, (a >> 13 & 0x1ff) * 10, (a >> 22 & 0x1ff) * 10, b >> 12 & 7, BAN.get(cid, 3)])
    return out
CARDS = card_table()
KIND = {c[0]: c[2] for c in CARDS}

def deck_file(i, sub='decks'):
    g = glob.glob(os.path.join(ROOT, sub, f'{i:03d} *.txt'))
    return g[0] if g else None

def read_deck(i, sub='decks'):
    p = deck_file(i, sub)
    return build.parse_txt(p, C, BYNAME) if p else None

def problems(d):
    out = []
    if not 40 <= len(d['main']) <= 60: out.append(f'main deck has {len(d["main"])} cards (needs 40-60)')
    # no extra-deck limit: TF2's own decks have up to 19 (deck 001); the 15-card cap came later
    if len(d['side']) > 15: out.append(f'side deck has {len(d["side"])} cards (max 15)')
    cnt = collections.Counter(d['main'] + d['extra'] + d['side'])
    forb = sum(k for cid, k in cnt.items() if BAN.get(cid, 3) == 0)
    if forb > FORBIDDEN_ALLOWED: out.append(f'{forb} forbidden cards (only {FORBIDDEN_ALLOWED} allowed)')
    for cid, k in cnt.items():
        lim = BAN.get(cid, 3)
        if lim > 0 and k > lim: out.append(f'{C[cid]}: {k} copies (limit {lim})')
    for cid in set(d['main'] + d['side']):
        if KIND.get(cid) in EXTRA_KINDS and cid in d['main']: out.append(f'{C[cid]} is an extra-deck monster in the main deck')
    for cid in set(d['extra']):
        if KIND.get(cid) not in EXTRA_KINDS: out.append(f'{C[cid]} is not an extra-deck monster but is in the extra deck')
    return out

def deck_index():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.txt'))):
        fn = os.path.basename(p); i = int(fn[:3])
        d = build.parse_txt(p, C, BYNAME); o = read_deck(i, 'decks_original')
        out.append({'id': i, 'name': fn[4:-4], 'main': len(d['main']), 'extra': len(d['extra']), 'side': len(d['side']),
                    'modified': d != o, 'problems': len(problems(d))})
    return out

def log_change(i, name, old, new):
    lines = []
    for sec in ('main', 'extra', 'side'):
        a, b = collections.Counter(old[sec]), collections.Counter(new[sec])
        add = [f'+{k} {C[c]}' for c, k in (b - a).items()]; rem = [f'-{k} {C[c]}' for c, k in (a - b).items()]
        if add or rem: lines.append(f'{sec}: ' + ', '.join(rem + add))
    if not lines: return
    entry = f'- {datetime.datetime.now():%H:%M} deck {i:03d} {name} ({len(new["main"])}/{len(new["extra"])}/{len(new["side"])}) — ' + '; '.join(lines) + '\n'
    p = os.path.join(ROOT, 'CHANGELOG.md'); txt = open(p, encoding='utf-8').read()
    day = f'## {datetime.date.today():%Y-%m-%d}'; head = '### Deck edits (deck editor)'
    if day not in txt:
        k = txt.find('\n## '); k = len(txt) if k < 0 else k + 1
        txt = txt[:k] + f'{day}\n\n{head}\n\n' + txt[k:]
    k = txt.index(day)
    nxt = txt.find('\n## ', k + 1); nxt = len(txt) if nxt < 0 else nxt
    if head not in txt[k:nxt]:
        e = txt.index('\n', k) + 1
        txt = txt[:e] + f'\n{head}\n' + entry + txt[e:]
    else:
        e = txt.index('\n', txt.index(head, k)) + 1
        txt = txt[:e] + entry + txt[e:]
    open(p, 'w', encoding='utf-8').write(txt)

def log_build(out):
    p = os.path.join(ROOT, 'CHANGELOG.md'); txt = open(p, encoding='utf-8').read()
    first = out.strip().splitlines()[0] if out.strip() else ''
    day = f'## {datetime.date.today():%Y-%m-%d}'
    if day not in txt:
        k = txt.find('\n## '); k = len(txt) if k < 0 else k + 1
        txt = txt[:k] + f'{day}\n\n' + txt[k:]
    e = txt.index('\n', txt.index(day)) + 1
    txt = txt[:e] + f'\n- {datetime.datetime.now():%H:%M} rebuilt `TF2_mod_stable.iso` from deck editor: {first}\n' + txt[e:]
    open(p, 'w', encoding='utf-8').write(txt)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj, code=200, ctype='application/json'):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        try:
            if self.path == '/': return self.send(open(os.path.join(HERE, 'deck_editor.html'), 'rb').read(), ctype='text/html')
            if self.path == '/api/init': return self.send({'cards': CARDS, 'decks': deck_index(), 'texts': TEXTS})
            m = re.match(r'/art/(\d+)\.png$', self.path)
            if m:
                fp = os.path.join(ROOT, 'card_art', m.group(1) + '.png')
                if not os.path.exists(fp): return self.send({'error': 'no art'}, 404)
                body = open(fp, 'rb').read()
                self.send_response(200); self.send_header('Content-Type', 'image/png'); self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'max-age=86400'); self.end_headers(); self.wfile.write(body); return
            m = re.match(r'/api/deck/(\d+)$', self.path)
            if m:
                i = int(m.group(1)); d = read_deck(i)
                if d is None: return self.send({'error': 'no such deck'}, 404)
                return self.send({'deck': d, 'original': read_deck(i, 'decks_original'), 'problems': problems(d)})
            self.send({'error': 'not found'}, 404)
        except Exception as e: self.send({'error': str(e)}, 500)
    def do_POST(self):
        try:
            if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}'):
                return self.send({'error': 'forbidden'}, 403)
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            m = re.match(r'/api/deck/(\d+)$', self.path)
            if m:
                i = int(m.group(1)); p = deck_file(i)
                if not p: return self.send({'error': 'no such deck'}, 404)
                new = {s: [int(x) for x in body.get(s, [])] for s in ('main', 'extra', 'side')}
                bad = [x for s in new.values() for x in s if x not in C]
                if bad: return self.send({'error': f'unknown card ids {bad[:5]}'}, 400)
                old = build.parse_txt(p, C, BYNAME)
                hdr = open(p, encoding='utf-8').readline().lstrip('# ').strip()
                open(p, 'w', encoding='utf-8').write(export_decks.fmt(hdr, new['main'], new['extra'], new['side'], C))
                log_change(i, os.path.basename(p)[4:-4], old, new)
                return self.send({'ok': True, 'problems': problems(new), 'modified': new != read_deck(i, 'decks_original')})
            if self.path == '/api/build':
                r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build.py')], capture_output=True, text=True)
                out = (r.stdout + r.stderr).strip()
                if r.returncode == 0: log_build(out)
                return self.send({'ok': r.returncode == 0, 'output': out})
            self.send({'error': 'not found'}, 404)
        except Exception as e: self.send({'error': str(e)}, 500)

if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    url = f'http://127.0.0.1:{PORT}'
    print('Tag Force 5 deck editor running at', url, '(Ctrl+C to stop)')
    if '--no-browser' not in sys.argv: threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
