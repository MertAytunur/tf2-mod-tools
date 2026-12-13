import struct, sys
SECT = 2048
def walk(f, lba, size, path, out):
    f.seek(lba * SECT)
    data = f.read(size)
    i = 0
    while i < len(data):
        n = data[i]
        if n == 0:
            i = (i // SECT + 1) * SECT
            continue
        rec = data[i:i+n]
        ext = struct.unpack_from('<I', rec, 2)[0]
        sz = struct.unpack_from('<I', rec, 10)[0]
        flags = rec[25]
        nl = rec[32]
        name = rec[33:33+nl]
        i += n
        if name in (b'\x00', b'\x01'):
            continue
        name = name.decode('ascii', 'replace').split(';')[0]
        p = path + '/' + name
        if flags & 2:
            walk(f, ext, sz, p, out)
        else:
            out.append((p, ext, sz))
with open(sys.argv[1], 'rb') as f:
    f.seek(16 * SECT)
    pvd = f.read(SECT)
    print('volume id:', pvd[40:72].decode().strip())
    root = pvd[156:190]
    out = []
    walk(f, struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '', out)
    sys.stdout.reconfigure(encoding='utf-8')
    for p, ext, sz in sorted(out, key=lambda x: x[1]):
        print(f'{ext:>8} {sz:>12} {p}')
    print(len(out), 'files')
