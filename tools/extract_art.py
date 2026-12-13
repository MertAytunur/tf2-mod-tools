"""Extract every card's 128x128 artwork from card8_a.cip in the original ISO to ../card_art/<card id>.png (indexed PNG)."""
import struct, zlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, gim
ISO = r'D:\PSP\Yu-Gi-Oh! GX - Tag Force 2 (Europe) (En,Fr,De,Es,It) (v2.00).iso'
OUT = os.path.join(HERE, '..', 'card_art')

def png8(w, h, pal_rgbx, idx):
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    plte = b''.join(pal_rgbx[i*4:i*4+3] for i in range(256))
    raw = b''.join(b'\0' + idx[y*w:(y+1)*w] for y in range(h))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0)) + chunk(b'PLTE', plte) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')

def main():
    lba = None
    for line in open(os.path.join(HERE, 'filelist.txt'), encoding='utf-8'):
        p = line.split(None, 2)
        if len(p) == 3 and p[2].strip().endswith('/card/card8_a.cip'): lba = int(p[0])
    os.makedirs(OUT, exist_ok=True)
    C = cards.load(); n = bad = 0
    with open(ISO, 'rb') as f:
        base = lba * 2048
        f.seek(base); hdr = f.read(0x9000)
        first, last, hs, unit = struct.unpack_from('<IIII', hdr, 0x14)
        for cid in sorted(C):
            if not first <= cid <= last: bad += 1; continue
            v = struct.unpack_from('<I', hdr, hs + (cid - first) * 8)[0]
            if v & 0x80000000: v = struct.unpack_from('<I', hdr, v & 0x7fffffff)[0] & 0x7fffffff   # alternate-art list: take the first
            if v == 0: bad += 1; continue
            f.seek(base + v * 2048); d = f.read(unit * 2048)
            try:
                assert d[:11] == b'MIG.00.1PSP'
                pal = d[0x30 + 0x50:0x30 + 0x50 + 1024]            # palette block: 256 x RGBA8888
                q = 0x480 + 0x10; fmt, order, w, h = struct.unpack_from('<HHHH', d, q + 4)
                assert (fmt, w, h) == (5, 128, 128)
                px = d[q + 0x40:q + 0x40 + w * h]
                if order == 1: px = gim._unswizzle(px, w, h, w)
                open(os.path.join(OUT, f'{cid}.png'), 'wb').write(png8(w, h, pal, px)); n += 1
            except Exception as e:
                bad += 1; print('skip', cid, C[cid], e)
    print('extracted', n, 'artworks; missing', bad)
main()
