"""Deck refinement helper.
  python dk.py show 12 13 ...            compact view of decks (flags: [L1]/[L2]/[BAN], ~ = not referenced by/with any other card in deck)
  python dk.py card "Name" ["Name2"...]   stats + effect text of cards (substring match if no exact match)
  python dk.py find <words...> [--kind mon|spell|trap|extra] [--race Machine] [--attr EARTH] [--maxlv 4] [--minatk 1800]
                                         search card names AND effect text for all words (case-insensitive)
  python dk.py set <id> --log <tag> [--note "why"]    replace a deck from stdin. Lines: "3 Card Name"; sections "Main" / "Extra" / "Side".
                                         Validates everything; refuses to write if invalid. Logs the diff to changes/refine_<date>.md
"""
import sys, os, re, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from deckdb import *
import export_decks
sys.stdout.reconfigure(encoding='utf-8')
KIND = {1:'Normal',3:'Effect',5:'Fusion',7:'Fusion',9:'Ritual',11:'Ritual',13:'Toon',15:'Spirit',17:'Union',19:'Gemini',23:'Effect',27:'Spell',29:'Trap',31:'Tuner(Normal)',33:'Tuner',35:'Synchro',37:'Synchro'}
ATTR = {1:'LIGHT',2:'DARK',3:'WATER',4:'FIRE',5:'EARTH',6:'WIND',7:'DIVINE'}
RACE = {1:'Dragon',2:'Zombie',3:'Fiend',4:'Pyro',5:'Sea Serpent',6:'Rock',7:'Machine',8:'Fish',9:'Dinosaur',10:'Insect',11:'Beast',12:'Beast-Warrior',13:'Plant',14:'Aqua',15:'Warrior',16:'Winged Beast',17:'Fairy',18:'Spellcaster',19:'Thunder',20:'Reptile',21:'Psychic',22:'Divine-Beast'}
SUBS = {27:{0:'Normal',5:'Quick-Play',2:'Field',3:'Equip',4:'Continuous',6:'Ritual'}, 29:{0:'Normal',1:'Counter',4:'Continuous'}}
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
NORM = {norm(n): c for c, n in C.items() if P[c]['kind'] != TOKEN}

def line(c):
    p = P[c]
    if p['kind'] in (27, 29): return f"{SUBS[p['kind']].get(p['sub'], '')} {KIND[p['kind']]}"
    return f"{ATTR.get(p['attr'])} {RACE.get(p['race'])} {KIND.get(p['kind'])} L{p['level']} {p['atk']}/{p['df']}"
def flag(c): return {0: '[BAN]', 1: '[L1]', 2: '[L2]'}.get(lim(c), '')

def show(i):
    d, path = load_deck(i)
    present = set(d['main'] + d['extra'])
    linked = set()
    for a in present:
        for b in MENTIONS.get(a, ()):
            if b in present: linked |= {a, b}
        for arch in ARCH.get(a, ()):
            hit = [x for x in present if x != a and arch in C[x]]
            if hit: linked |= {a, *hit}
    print(f"\n=== {os.path.basename(path)[:-4]}  main {len(d['main'])} / extra {len(d['extra'])} / side {len(d['side'])}")
    g = collections.Counter(d['main'])
    for title, test in (('Monsters', lambda c: is_mon(c)), ('Spells', lambda c: P[c]['kind'] == 27), ('Traps', lambda c: P[c]['kind'] == 29)):
        cs = [c for c in dict.fromkeys(d['main']) if test(c)]
        print(f" {title} ({sum(g[c] for c in cs)}): " + '; '.join(f"{g[c]} {C[c]}{flag(c)}{'' if c in linked else '~'}" + (f" ({P[c]['level']}*{P[c]['atk']})" if is_mon(c) else '') for c in cs))
    for sec in ('extra', 'side'):
        if d[sec]: print(f" {sec.title()} ({len(d[sec])}): " + '; '.join(f'{k} {C[c]}' for c, k in collections.Counter(d[sec]).items()))

def resolve(name):
    c = NORM.get(norm(name)) or NORM.get(norm(name).replace('disc', 'disk'))
    return c

def cmd_card(names):
    for n in names:
        c = resolve(n)
        hits = [c] if c else [x for k, x in NORM.items() if norm(n) in k][:12]
        if not hits: print(f'!! no card matching "{n}"')
        for c in hits: print(f"{C[c]} {flag(c)} | {line(c)} | {TEXT.get(c, '').replace(chr(13), ' ').replace(chr(10), ' ')}")

def cmd_find(args):
    opt = {}; words = []
    it = iter(args)
    for a in it:
        if a.startswith('--'): opt[a[2:]] = next(it)
        else: words.append(a.lower())
    out = []
    for c, n in C.items():
        p = P[c]
        if p['kind'] == TOKEN: continue
        hay = (n + ' ' + TEXT.get(c, '')).lower()
        if not all(w in hay for w in words): continue
        k = opt.get('kind')
        if k == 'mon' and (not is_mon(c) or p['kind'] in EXTRA): continue
        if k == 'spell' and p['kind'] != 27: continue
        if k == 'trap' and p['kind'] != 29: continue
        if k == 'extra' and p['kind'] not in EXTRA: continue
        if 'race' in opt and (not is_mon(c) or RACE.get(p['race'], '').lower() != opt['race'].lower()): continue
        if 'attr' in opt and (not is_mon(c) or ATTR.get(p['attr'], '').lower() != opt['attr'].lower()): continue
        if 'maxlv' in opt and (not is_mon(c) or p['level'] > int(opt['maxlv'])): continue
        if 'minlv' in opt and (not is_mon(c) or p['level'] < int(opt['minlv'])): continue
        if 'minatk' in opt and (not is_mon(c) or p['atk'] < int(opt['minatk'])): continue
        out.append(c)
    out.sort(key=lambda c: (-P[c]['atk'] if is_mon(c) else 0, C[c]))
    print(f'{len(out)} cards' + (' (showing 60)' if len(out) > 60 else ''))
    for c in out[:60]: print(f"  {C[c]} {flag(c)} | {line(c)} | {TEXT.get(c, '')[:150].replace(chr(13), ' ').replace(chr(10), ' ')}")

def cmd_set(i, note):
    old, path = load_deck(i)
    new = {'main': [], 'extra': [], 'side': []}; sec = 'main'; errs = []
    for raw in sys.stdin.read().splitlines():
        s = re.sub(r'(^|\s)#(?!\d).*$', '', raw).strip()      # comments, but keep names like "Sasuke Samurai #4"
        if not s: continue
        h = s.lower().strip('[]:= ')
        if h in ('main', 'extra', 'side'): sec = h; continue
        m = re.match(r'(\d)\s*x?\s+(.+)$', s)
        n, name = (int(m.group(1)), m.group(2)) if m else (1, s)
        c = resolve(name)
        if c is None: errs.append(f'unknown card: "{name}"'); continue
        new[sec] += [c] * n
    if len(new['main']) != 40: errs.append(f'main deck has {len(new["main"])} cards, must be exactly 40')
    if len(new['extra']) > 15: errs.append(f'extra deck has {len(new["extra"])} cards (max 15)')
    if len(new['side']) > 15: errs.append('side deck over 15')
    for c, k in collections.Counter(new['main'] + new['extra'] + new['side']).items():
        if 0 < lim(c) < k: errs.append(f'{C[c]}: {k} copies, limit is {lim(c)}')   # forbidden cards are not flagged (owner, 2026-12-12)
    for c in set(new['main'] + new['side']):
        if P[c]['kind'] in EXTRA: errs.append(f'{C[c]} is a Fusion/Synchro: must be in Extra')
    for c in set(new['extra']):
        if P[c]['kind'] not in EXTRA: errs.append(f'{C[c]} is not a Fusion/Synchro: cannot be in Extra')
    if errs:
        print('NOT SAVED:'); [print('  -', e) for e in errs]; sys.exit(1)
    if new == old: print('no change'); return
    hdr = open(path, encoding='utf-8').readline().lstrip('# ').strip()
    open(path, 'w', encoding='utf-8').write(export_decks.fmt(hdr, new['main'], new['extra'], new['side'], C))
    parts = []
    for s in ('main', 'extra', 'side'):
        a, b = collections.Counter(old[s]), collections.Counter(new[s])
        rem = ', '.join(f'-{k} {C[c]}' for c, k in (a - b).items()); add = ', '.join(f'+{k} {C[c]}' for c, k in (b - a).items())
        if rem or add: parts.append(f'{s}: ' + ', '.join(x for x in (rem, add) if x))
    mons = sum(1 for c in new['main'] if is_mon(c))
    os.makedirs(os.path.join(ROOT, 'changes'), exist_ok=True)
    with open(os.path.join(ROOT, 'changes', f'refine_{datetime.date.today()}_{LOGTAG}.md'), 'a', encoding='utf-8') as f:
        f.write(f'- **{os.path.basename(path)[:-4]}** ({len(new["main"])}/{len(new["extra"])}/{len(new["side"])}) — {note or "refined"} — ' + '; '.join(parts) + '\n')
    print(f'saved {os.path.basename(path)}: {mons} monsters / {40 - mons} spells+traps; ' + '; '.join(parts))

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == 'show': [show(int(x)) for x in a[1:]]
    elif a[0] == 'card': cmd_card(a[1:])
    elif a[0] == 'find': cmd_find(a[1:])
    elif a[0] == 'set':
        note = a[a.index('--note') + 1] if '--note' in a else ''
        globals()['LOGTAG'] = a[a.index('--log') + 1] if '--log' in a else 'misc'
        cmd_set(int(a[1]), note)
