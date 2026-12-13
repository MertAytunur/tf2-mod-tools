"""Tag Force 2 downloadable Forbidden/Limited list files (YGTFnnn.YGL in the save folder).
  python ygl.py show <file.YGL>
  python ygl.py make <list.txt> <out.YGL> [--name "Custom"]
  python ygl.py install [list.txt]        -> writes the next free YGTFnnn.YGL into the PPSSPP save folder (or replaces our own)

Format (BOOT 0x494D8 parser, 0x496A8 verifier, 0x49850 scrambler):
  "YGTF", u16 key, u16 type (2 = limit list), u32 H = header size
  6 names (one per language): u16 n, then n UTF-16 chars including the terminating 0
  u16 at H-2: 18004 + sum of bytes [0, H-2)
  payload [H, size-2): u16 count, count x (u16 card id, u16 limit 0-2), u16 check = 22599 + sum(byte[i] >> (i & 3)) over the
      payload without the check; the whole payload is then scrambled: LCG seeded with key (x*0x41C64E6D+12345, output
      bits 16-30), first output & 0x1FF = number of swaps, each swap exchanges payload[r1 % n] and payload[r2 % n]
  u16 at size-2: t = 22320 (TF2; TF3 14160) for every byte before it: t = ~(t + byte) & 0xFFFF
Cards not in the list are at 3. At most 3600 entries."""
import sys, os, struct, glob, re
HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.expanduser('~/Documents/PPSSPP/PSP/SAVEDATA/ULES009250001')

def _swaps(key, n):
    st = key & 0xffff
    def rnd():
        nonlocal st
        st = (st * 0x41C64E6D + 12345) & 0xffffffff
        return st >> 16 & 0x7fff
    k = rnd() & 0x1ff
    return [(rnd() % n, rnd() % n) for _ in range(k)]
def _scramble(p, key, inverse=False):
    p = bytearray(p); sw = _swaps(key, len(p))
    for a, b in (reversed(sw) if inverse else sw): p[a], p[b] = p[b], p[a]
    return p
def _sum_a(d):
    t = 22320    # TF2 BOOT 0x5587C (TF3: 14160)
    for x in d: t = ~(t + x) & 0xffff
    return t
def _sum_c(d): return (22599 + sum(x >> (i & 3) for i, x in enumerate(d))) & 0xffff

def decode(b):
    assert b[:4] == b'YGTF'; key, typ, H = struct.unpack_from('<HHI', b, 4); assert typ == 2, typ
    assert _sum_a(b[:-2]) == struct.unpack_from('<H', b, len(b) - 2)[0], 'file checksum'
    assert (18004 + sum(b[:H - 2])) & 0xffff == struct.unpack_from('<H', b, H - 2)[0], 'header checksum'
    names = []; o = 12
    while o < H - 2:
        n = struct.unpack_from('<H', b, o)[0]; names.append(b[o + 2:o + 2 + 2 * n].decode('utf-16-le').rstrip('\0')); o += 2 + 2 * n
    p = _scramble(b[H:-2], key)                       # the game runs the same swap sequence to unscramble
    assert _sum_c(p[:-2]) == struct.unpack_from('<H', p, len(p) - 2)[0], 'payload checksum'
    cnt = struct.unpack_from('<H', p, 0)[0]
    return key, names, [struct.unpack_from('<HH', p, 2 + 4 * i) for i in range(cnt)], len(p) - 4 - 4 * cnt

def encode(name, pairs, key=0x5446, pad=0):
    hdr = bytearray(b'YGTF' + struct.pack('<HHI', key, 2, 0))
    for _ in range(6): s = (name + '\0').encode('utf-16-le'); hdr += struct.pack('<H', len(s) // 2) + s
    struct.pack_into('<I', hdr, 8, len(hdr) + 2)
    hdr += struct.pack('<H', (18004 + sum(hdr)) & 0xffff)
    p = bytearray(struct.pack('<H', len(pairs)) + b''.join(struct.pack('<HH', c, l) for c, l in pairs) + b'\0' * pad)
    p += struct.pack('<H', _sum_c(p))
    out = hdr + _scramble(p, key, inverse=True)
    return bytes(out + struct.pack('<H', _sum_a(out)))

def read_txt(path):
    sys.path.insert(0, HERE); import cards
    C = cards.load(); BY = {re.sub(r'[^a-z0-9]', '', v.lower()): k for k, v in C.items()}
    pairs = {}; lim = None; name = 'Custom'
    for raw in open(path, encoding='utf-8'):
        s = raw.strip()
        if not s or s.startswith('//'): continue
        m = re.match(r'name\s*[:=]\s*(.+)', s, re.I)
        if m: name = m.group(1).strip(); continue
        h = re.sub(r'[^a-z]', '', s.lower())
        if s.startswith('[') or s.startswith('#'):
            lim = {'forbidden': 0, 'limited': 1, 'semilimited': 2, 'unlimited': 3}.get(h, lim)
            if h not in ('forbidden', 'limited', 'semilimited', 'unlimited'): raise SystemExit(f'unknown section: {s}')
            continue
        c = BY.get(re.sub(r'[^a-z0-9]', '', s.lower()))
        if c is None: raise SystemExit(f'unknown card: {s}')
        if lim is None: raise SystemExit('card before the first [Forbidden]/[Limited]/[Semi-Limited] section')
        pairs[c] = lim
    return name, [(c, l) for c, l in pairs.items() if l < 3]

TXT = os.path.join(HERE, '..', 'custom_banlist.txt')
def write_txt(name, limits, path=TXT):
    """limits: {card id: 0|1|2}"""
    sys.path.insert(0, HERE); import cards
    C = cards.load()
    out = ['// Custom Forbidden/Limited list for Tag Force 2. Edit here or in the banlist editor, then run:  python tools/ygl.py install',
           '// One card name per line under a section. Cards not listed are at 3. Lines starting with // are comments.', f'name: {name}', '']
    for l, t in ((0, 'Forbidden'), (1, 'Limited'), (2, 'Semi-Limited')):
        out.append(f'[{t}]'); out += sorted(C[c] for c, x in limits.items() if x == l); out.append('')
    open(path, 'w', encoding='utf-8').write('\n'.join(out))
def install(src=TXT):
    name, pairs = read_txt(src); data = encode(name, pairs)
    mine = [p for p in glob.glob(os.path.join(SAVE, 'YGTF*.YGL')) if decode(open(p, 'rb').read())[0] == 0x5446]   # our key marks our file
    if mine: out = mine[0]
    else:
        n = 0
        while os.path.exists(os.path.join(SAVE, f'YGTF{n:03d}.YGL')): n += 1
        out = os.path.join(SAVE, f'YGTF{n:03d}.YGL')
    open(out, 'wb').write(data); assert decode(data)[2] == pairs
    return out, name, pairs

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); a = sys.argv[1:]
    if a[:1] == ['show']:
        sys.path.insert(0, HERE); import cards; C = cards.load()
        key, names, pairs, pad = decode(open(a[1], 'rb').read()); print('key', hex(key), 'names', names, 'entries', len(pairs), 'padding', pad)
        for l, t in ((0, 'Forbidden'), (1, 'Limited'), (2, 'Semi-Limited')):
            print(f'[{t}]'); [print(C.get(c, f'?{c}')) for c, x in pairs if x == l]
    elif a[:1] == ['make']:
        name, pairs = read_txt(a[1]); name = a[a.index('--name') + 1] if '--name' in a else name
        open(a[2], 'wb').write(encode(name, pairs)); print('wrote', a[2], name, len(pairs), 'entries')
    elif a[:1] == ['install']:
        out, name, pairs = install(a[1] if len(a) > 1 else TXT); print('installed', out, '-', name, len(pairs), 'entries')
    else: print(__doc__)
