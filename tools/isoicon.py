"""Recolour the game's ICON0.PNG / PIC1.PNG so the stable and test ISOs are easy to tell apart in PPSSPP.
Pure-Python PNG codec for 8-bit RGB / RGBA, non-interlaced (which is what the game ships)."""
import struct, zlib

def decode(png):
    assert png[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8; idat = b''
    while pos < len(png):
        n, t = struct.unpack_from('>I4s', png, pos); data = png[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR': w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', data)
        elif t == b'IDAT': idat += data
        elif t == b'IEND': break
    assert bd == 8 and ct in (2, 6) and il == 0, (bd, ct, il)
    bpp = 3 if ct == 2 else 4; stride = w * bpp
    raw = zlib.decompress(idat); out = bytearray(h * stride); prev = bytearray(stride); p = 0
    for y in range(h):
        ft = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        if ft == 1:
            for i in range(bpp, stride): line[i] = (line[i] + line[i - bpp]) & 255
        elif ft == 2:
            for i in range(stride): line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride): line[i] = (line[i] + (((line[i - bpp] if i >= bpp else 0) + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line; prev = line
    return w, h, bpp, bytes(out)

def encode(w, h, channels, pix):
    """channels: 1 (grey) or 3 (RGB). Sub filter on every row, maximum compression."""
    stride = w * channels; raw = bytearray()
    for y in range(h):
        row = pix[y * stride:(y + 1) * stride]
        raw.append(1); raw += bytes((row[i] - (row[i - channels] if i >= channels else 0)) & 255 for i in range(stride))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0 if channels == 1 else 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))

def luma(w, h, bpp, pix):
    return bytes((pix[i] * 299 + pix[i + 1] * 587 + pix[i + 2] * 114) // 1000 for i in range(0, w * h * bpp, bpp))

def black_and_white(png):
    w, h, bpp, pix = decode(png)
    return encode(w, h, 1, luma(w, h, bpp, pix))

def duotone(png, dark=(40, 0, 70), light=(255, 190, 40), levels=64):
    """grey ramp mapped from `dark` to `light` (default: deep purple -> amber), quantised so it compresses well."""
    w, h, bpp, pix = decode(png); g = luma(w, h, bpp, pix)
    step = 256 // levels
    lut = []
    for v in range(256):
        q = min(255, (v // step) * step + step // 2) / 255
        lut.append(bytes(int(dark[k] + (light[k] - dark[k]) * q) for k in range(3)))
    return encode(w, h, 3, b''.join(lut[v] for v in g))
