"""Decode card effect text (Huffman + dictionary) from cardinfo_eng."""
import struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards, tfdeck
def load(d=cards.D):
    huff = open(os.path.join(d, 'CARD_Huff_E.bin'), 'rb').read()
    desc = open(os.path.join(d, 'CARD_Desc_E.bin'), 'rb').read()
    indx = open(os.path.join(d, 'CARD_Indx_E.bin'), 'rb').read()
    prop = open(os.path.join(d, 'CARD_Prop.bin'), 'rb').read()
    dic = tfdeck.strtbl(open(os.path.join(d, 'DICT_E.bin'), 'rb').read())
    n = len(prop) // 8; out = {}; raw_syms = set()
    for i in range(1, n):
        cid = struct.unpack_from('<H', prop, i * 8)[0] & 0x1fff
        bit = struct.unpack_from('<I', indx, i * 8 + 4)[0]
        s = []
        while True:
            node = 0
            while True:
                l, r = struct.unpack_from('<HH', huff, node)
                if l == 0 and r == 0: break
                b = desc[bit >> 3] >> (7 - (bit & 7)) & 1; bit += 1
                node = r if b else l
            sym = struct.unpack_from('<H', huff, node + 4)[0]
            if sym == 0: break
            s.append(sym)
            if len(s) > 2000: break
        out[cid] = s
    return out, dic
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    out, dic = load()
    C = cards.load()
    print(len(dic), dic[:12])
    for cid in (6653, 4007, 4837, 7421):
        print(C[cid], [hex(x) for x in out[cid][:40]])
        print(''.join(chr(x) if x < 0xE000 else f'<{x:x}>' for x in out[cid])[:300])
