"""Tag Force 3 deck (.ydc) + string table helpers."""
import struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def strtbl(buf):
    """count, hdr(0xc), tblsize, then u32 offsets (relative to string area), UTF-16LE strings."""
    cnt, hdr, tsz = struct.unpack_from('<III', buf, 0)
    base = tsz
    out = []
    for i in range(cnt):
        o = struct.unpack_from('<I', buf, hdr + i * 4)[0] + base
        e = o
        while buf[e:e+2] != b'\0\0' and e < len(buf): e += 2
        out.append(buf[o:e].decode('utf-16le'))
    return out

def parse_ydc(buf):
    hdr = buf[:8]
    p = 8; secs = []
    for _ in range(3):
        n = struct.unpack_from('<H', buf, p)[0]; p += 2
        secs.append(list(struct.unpack_from(f'<{n}H', buf, p))); p += 2 * n
    return hdr, secs[0], secs[1], secs[2], buf[p:]

def build_ydc(hdr, main, extra, side):
    out = bytearray(hdr)
    for s in (main, extra, side):
        out += struct.pack(f'<H{len(s)}H', len(s), *s)
    return bytes(out)
