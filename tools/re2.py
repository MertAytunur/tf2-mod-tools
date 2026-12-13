"""Reverse-engineering helpers for TF2 (BOOT.BIN = 'BOOT' or 'EBOOT' + gmodule/rel_*.prx). Addresses are vaddr (file - seg offset).
  python re5.py dis <file> <vaddr hex> [count]      disassemble
  python re5.py callers <file> <vaddr hex>          jal sites calling vaddr inside that file
  python re5.py stubcalls <EBOOT vaddr hex>         in every module: jal sites calling the import stub of that EBOOT function
  python re5.py lui <hi hex> [lo hex]                lui (and optional ori/addiu lo) in every file
file = 'EBOOT' or a module name such as rel_shop"""
import sys, os, struct, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mips, prxlink
ROOT = os.path.join(HERE, '..')
MODDIR = os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule')

def load(name):
    p = os.path.join(ROOT, 'extracted', 'PSP_GAME', 'SYSDIR', 'BOOT.BIN') if name in ('EBOOT', 'BOOT') else os.path.join(MODDIR, name + '.prx')
    d = open(p, 'rb').read()
    return d, prxlink.seg_off(d)

def files():
    yield 'EBOOT'
    for p in sorted(glob.glob(os.path.join(MODDIR, '*.prx'))): yield os.path.basename(p)[:-4]

def word(d, base, va): return struct.unpack_from('<I', d, va + base)[0]

def dis(name, va, n=40):
    d, b = load(name)
    out = []
    for i in range(n):
        a = va + 4 * i
        out.append(f'{a:06X}: {word(d, b, a):08X}  {mips.dis(word(d, b, a), a)}')
    return '\n'.join(out)

def jal_sites(d, b, target):
    w = 0x0C000000 | (target >> 2)
    return [i - b for i in range(b, len(d) - 3, 4) if struct.unpack_from('<I', d, i)[0] == w]

_EX = None
def stub_for(mod, eboot_va):
    """Import stub address in module `mod` that resolves to EBOOT function eboot_va (None if not imported)."""
    global _EX
    if _EX is None: _EX = prxlink.exports(load('EBOOT')[0])
    for stub, key in prxlink.imports(load(mod)[0]).items():
        if _EX.get(key) == eboot_va: return stub
    return None

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'dis':
        print(dis(sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4]) if len(sys.argv) > 4 else 40))
    elif cmd == 'stubcalls':
        t = int(sys.argv[2], 16)
        d, b = load('EBOOT'); print('EBOOT', [hex(x) for x in jal_sites(d, b, t)])
        for f in files():
            if f == 'EBOOT': continue
            s_ = stub_for(f, t)
            if s_ is not None:
                d, b = load(f); print(f, 'stub', hex(s_), [hex(x) for x in jal_sites(d, b, s_)])
    elif cmd == 'callers':
        d, b = load(sys.argv[2]); print([hex(x) for x in jal_sites(d, b, int(sys.argv[3], 16))])
    elif cmd == 'lui':
        hi = int(sys.argv[2], 16); lo = int(sys.argv[3], 16) if len(sys.argv) > 3 else None
        for f in files():
            d, b = load(f)
            for i in range(b, len(d) - 3, 4):
                w = struct.unpack_from('<I', d, i)[0]
                if w >> 26 == 0x0F and w & 0xFFFF == hi:
                    rt = w >> 16 & 31
                    near = [struct.unpack_from('<I', d, i + 4 * k)[0] for k in range(1, 6) if i + 4 * k + 4 <= len(d)]
                    if lo is None or any(x & 0xFFFF == lo and (x >> 21 & 31) == rt for x in near):
                        print(f, hex(i - b))
