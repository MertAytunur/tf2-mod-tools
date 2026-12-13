"""Minimal PSP GIM decoder -> RGBA bytes, plus a tiny PNG writer (no dependencies)."""
import struct, zlib

def _unswizzle(data, w, h, bpp_bytes_x):
    """PSP swizzle: 16-byte x 8-row blocks. bpp_bytes_x = bytes per row."""
    out = bytearray(len(data)); rowbytes = bpp_bytes_x
    bw = rowbytes // 16; bh = h // 8; src = 0
    for by in range(bh):
        for bx in range(bw):
            for y in range(8):
                d = (by * 8 + y) * rowbytes + bx * 16
                out[d:d+16] = data[src:src+16]; src += 16
    return bytes(out)

def _colors(raw, fmt, n):
    out = []
    if fmt == 3:
        for i in range(n): out.append(tuple(raw[i*4:i*4+4]))
    else:
        for i in range(n):
            v = struct.unpack_from('<H', raw, i * 2)[0]
            if fmt == 0: r, g, b, a = (v & 31) << 3, (v >> 5 & 63) << 2, (v >> 11) << 3, 255
            elif fmt == 1: r, g, b, a = (v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, 255 if v >> 15 else 0
            else: r, g, b, a = (v & 15) * 17, (v >> 4 & 15) * 17, (v >> 8 & 15) * 17, (v >> 12) * 17
            out.append((r, g, b, a))
    return out

def decode(buf):
    assert buf[:11] == b'MIG.00.1PSP', buf[:11]
    img = pal = None
    def walk(p, end):
        nonlocal img, pal
        while p + 16 <= end:
            bid, _, size, nxt, dat = struct.unpack_from('<HHIII', buf, p)
            if size == 0: break
            if bid in (2, 3): walk(p + dat, min(p + size, end))
            elif bid in (4, 5):
                q = p + dat
                fmt, order, w, h = struct.unpack_from('<HHHH', buf, q + 4)
                bpp, pitch_align, h_align = struct.unpack_from('<HHH', buf, q + 0xC)
                first = struct.unpack_from('<I', buf, q + 0x1C)[0]
                rec = (fmt, order, w, h, bpp, pitch_align, h_align, q + first, p + size)
                if bid == 4: img = rec
                else: pal = rec
            p += size if bid not in (2, 3) else nxt if nxt else size
    walk(16, len(buf))
    fmt, order, w, h, bpp, pa, ha, off, end = img
    aw = -(-w // pa) * pa if pa else w; ah = -(-h // ha) * ha if ha else h
    data = buf[off:off + aw * ah * bpp // 8]
    data = data + bytes(aw * ah * bpp // 8 - len(data))
    if order == 1: data = _unswizzle(data, aw, ah, aw * bpp // 8)
    out = bytearray(w * h * 4)
    if fmt in (4, 5):
        pf, _, pw, ph, pb, _, _, poff, _ = pal
        cols = _colors(buf[poff:poff + pw * ph * pb // 8], pf, pw * ph)
        for y in range(h):
            for x in range(w):
                if fmt == 5: i = data[y * aw + x]
                else:
                    b = data[(y * aw + x) // 2]; i = b >> 4 if x & 1 else b & 15
                out[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes(cols[i] if i < len(cols) else (0, 0, 0, 255))
    else:
        cols = _colors(data, fmt, aw * ah)
        for y in range(h):
            for x in range(w): out[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes(cols[y * aw + x])
    return w, h, bytes(out)

def png(w, h, rgba):
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    raw = b''.join(b'\0' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')

if __name__ == '__main__':
    import sys
    b = open(sys.argv[1], 'rb').read(); w, h, px = decode(b); print(w, h)
    open(sys.argv[2], 'wb').write(png(w, h, px))
