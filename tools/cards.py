"""Card table loader: id <-> name from cardinfo_eng."""
import struct, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'extracted', 'unpacked', 'cardinfo_eng')
def load(d=D):
    prop = open(os.path.join(d, 'CARD_Prop.bin'), 'rb').read()
    indx = open(os.path.join(d, 'CARD_Indx_E.bin'), 'rb').read()
    name = open(os.path.join(d, 'CARD_Name_E.bin'), 'rb').read()
    cards = {}
    n = len(prop) // 8
    for i in range(1, n):
        cid = struct.unpack_from("<H", prop, i * 8)[0] & 0x1fff
        off = struct.unpack_from('<I', indx, i * 8)[0]
        end = off
        while name[end:end+2] != b'\0\0': end += 2
        cards[cid] = name[off:end].decode('utf-16le')
    return cards
if __name__ == '__main__':
    c = load()
    print(len(c), min(c), max(c))
    for k in list(c)[:5] + [4007, 4041, 6000]: print(k, c.get(k))
    import sys
    for q in sys.argv[1:]:
        for k, v in c.items():
            if q.lower() in v.lower(): print(k, hex(k), v)
