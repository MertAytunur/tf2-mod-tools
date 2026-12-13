"""Story event bytecode viewer: EveB.bin = 10-byte records (u16 op, u16 a, u16 b, u16 c, u16 d); EveBI.bin = first record of each event."""
import sys, struct, json, os, bisect
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
U = os.path.join(HERE, '..', 'extracted', 'PSP_GAME', 'USRDIR')
def load():
    b = open(os.path.join(U, 'script', 'story_scr_b.ehp'), 'rb').read()
    fd = {n: b[d:d+s] for n, d, s in ehp.parse(b)}
    B = fd['EveB.bin']; idx = list(struct.unpack(f'<{len(fd["EveBI.bin"])//4}I', fd['EveBI.bin']))
    recs = [struct.unpack_from('<5H', B, i * 10) for i in range(len(B) // 10)]
    return recs, idx
def show(recs, idx, S, ev):
    a = idx[ev]; e = idx[ev + 1] if ev + 1 < len(idx) else len(recs)
    out = [f'== event {ev} records {a}..{e}']
    for r in range(a, e):
        op, x, y, z, w = recs[r]
        t = ''
        if op == 0xc351 and w < len(S): t = '  "' + S[w][:70].replace('\n', ' / ') + '"'
        out.append(f'{r - a:3} op={op:04x} {x:5} {y:5} {z:5} {w:5}{t}')
    return '\n'.join(out)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    recs, idx = load(); S = json.load(open(os.path.join(HERE, 'story_lines_e.json'), encoding='utf-8'))
    for a in sys.argv[1:]:
        if a.startswith('r'): ev = bisect.bisect_right(idx, int(a[1:])) - 1
        else: ev = int(a)
        print(show(recs, idx, S, ev))
