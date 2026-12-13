"""EHP archive tool (Konami Tag Force). list / unpack / pack.
Layout: 'EHP\x03', u32 total size, 'NOT ', u32 count, count*(u32 name_ptr, u32 data_ptr), u32 0 x2?,
name table: each entry = name\0 + u32 size (unaligned); data aligned to 16."""
import struct, sys, os

def parse(buf):
    assert buf[:4] == b'EHP\x03', buf[:4]
    total, tag, count = struct.unpack_from('<I4sI', buf, 4)
    ents = []
    for i in range(count):
        np, dp = struct.unpack_from('<II', buf, 16 + i * 8)
        e = buf.index(b'\0', np)
        name = buf[np:e].decode('shift_jis')
        size = struct.unpack_from('<I', buf, e + 1)[0]
        ents.append((name, dp, size))
    return ents

def pack(files):
    """files: list of (name, bytes) in original order."""
    count = len(files)
    hdr = 16 + count * 8 + 8
    names = b''
    nptrs = []
    for name, data in files:
        nptrs.append(hdr + len(names))
        names += name.encode('shift_jis') + b'\0' + struct.pack('<I', len(data))
    pos = hdr + len(names)
    pos = (pos + 15) & ~15
    dptrs = []
    body = b''
    start = pos
    for name, data in files:
        dptrs.append(start + len(body))
        body += data
        body += b'\0' * (-len(body) % 16)
    out = bytearray(b'EHP\x03' + struct.pack('<I4sI', start + len(body), b'NOT ', count))
    for n, d in zip(nptrs, dptrs):
        out += struct.pack('<II', n, d)
    out += b'\0' * 8 + names
    out += b'\0' * (start - len(out)) + body
    return bytes(out)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'list':
        buf = open(sys.argv[2], 'rb').read()
        for n, d, s in parse(buf): print(f'{d:08x} {s:8} {n}')
    elif cmd == 'unpack':
        buf = open(sys.argv[2], 'rb').read()
        os.makedirs(sys.argv[3], exist_ok=True)
        ents = parse(buf)
        with open(os.path.join(sys.argv[3], '_order.txt'), 'w', encoding='utf-8') as o:
            for n, d, s in ents:
                open(os.path.join(sys.argv[3], n), 'wb').write(buf[d:d+s])
                o.write(n + '\n')
        print('unpacked', len(ents))
    elif cmd == 'pack':
        d = sys.argv[2]
        names = open(os.path.join(d, '_order.txt'), encoding='utf-8').read().split('\n')
        files = [(n, open(os.path.join(d, n), 'rb').read()) for n in names if n]
        open(sys.argv[3], 'wb').write(pack(files))
        print('packed', len(files))
    elif cmd == 'roundtrip':
        buf = open(sys.argv[2], 'rb').read()
        ents = parse(buf)
        new = pack([(n, buf[d:d+s]) for n, d, s in ents])
        print('identical' if new == buf else f'DIFF len {len(new)} vs {len(buf)}')
