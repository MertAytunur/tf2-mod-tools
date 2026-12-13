"""Import a real-life decklist (.ydk file or ydke:// link) into an NPC deck.
usage: python ydk_import.py <file.ydk | ydke://...> <deck number> [--dry-run]
.ydk = text: '#main', '#extra', '!side' sections, one 8-digit card passcode per line (YGOPro / most deckbuilders).
ydke:// = the same three lists as base64 of u32 passcodes, separated by '!'.
Passcodes map to TF2 card ids through duelsys/cardinfo_eng CARD_Pass.bin (u32 per card, same order as CARD_Prop.bin;
0 = no passcode). Cards TF2 does not have are reported and left out. Decks 000-001 (the owner's) are refused."""
import sys, os, re, glob, struct, base64
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, export_decks
ROOT = os.path.join(HERE, '..')
OWNER_DECKS = {0}

def passcode_map():
    d = cards.D
    prop = open(os.path.join(d, 'CARD_Prop.bin'), 'rb').read()
    pw = open(os.path.join(d, 'CARD_Pass.bin'), 'rb').read()
    m = {}
    for i in range(len(prop) // 8):
        code = struct.unpack_from('<I', pw, i * 4)[0]
        if code: m[code] = struct.unpack_from('<H', prop, i * 8)[0] & 0x1fff
    for alt, main in ALT_ART.items():
        if main in m: m.setdefault(alt, m[main])
    return m

# Alternate-artwork passcodes used by Format Library -> the passcode TF2 stores (checked by card name)
ALT_ART = {18144507: 18144506, 83764719: 83764718, 83555667: 83555666, 81439174: 81439173, 80604092: 80604091,
           73580472: 73580471, 70095155: 70095154, 32807848: 32807846, 70828913: 70828912}   # last: Premature Burial

def read_list(src):
    secs = {'main': [], 'extra': [], 'side': []}
    if src.startswith('ydke://'):
        parts = src[7:].split('!')
        for name, b in zip(('main', 'extra', 'side'), parts):
            raw = base64.b64decode(b + '=' * (-len(b) % 4)) if b else b''
            secs[name] = list(struct.unpack('<%dI' % (len(raw) // 4), raw))
        return secs
    cur = None
    for line in open(src, encoding='utf-8-sig'):
        line = line.strip()
        if line in ('#main', '#extra', '!side'): cur = secs[line[1:]]; continue
        if cur is not None and re.fullmatch(r'\d+', line): cur.append(int(line))
    return secs

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2: raise SystemExit(__doc__)
    src, num = args[0], int(args[1])
    if num in OWNER_DECKS: raise SystemExit(f'deck {num:03d} is one of the owner\'s starting decks; not changed')
    g = glob.glob(os.path.join(ROOT, 'decks', f'{num:03d} *.txt'))
    if len(g) != 1: raise SystemExit(f'no deck {num:03d} in decks/')
    C, P = cards.load(), passcode_map()
    secs, missing = read_list(src), []
    out = {}
    for name, codes in secs.items():
        out[name] = []
        for code in codes:
            if code in P: out[name].append(P[code])
            else: missing.append((name, code))
    head = open(g[0], encoding='utf-8').readline().rstrip('\n')
    label = os.path.splitext(os.path.basename(src))[0] if not src.startswith('ydke://') else 'ydke link'
    txt = export_decks.fmt(head[2:], out['main'], out['extra'], out['side'], C).replace(
        '\n\n[main]', f'\n# imported from {label}\n\n[main]', 1)
    print(f'{os.path.basename(g[0])}: {len(out["main"])}/{len(out["extra"])}/{len(out["side"])} (main/extra/side)')
    for name, code in missing: print(f'  not in TF2: {name} passcode {code:08d}')
    if len(out['main']) < 40: print('  warning: main deck under 40 cards; the build will refuse it')
    if len(out['extra']) > 15 or len(out['side']) > 15: print('  warning: extra or side over 15 cards; the build will refuse it')
    if '--dry-run' in sys.argv: return
    open(g[0], 'w', encoding='utf-8').write(txt)
    print('written')

if __name__ == '__main__':
    main()
