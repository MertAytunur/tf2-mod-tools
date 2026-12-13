"""Decode every card's effect text (cardtext.py) and expand the $dNNN dictionary references -> tools/card_text.json.
$mNNNN (a reference to another card by id) is kept; the deck editor turns it into the card's name."""
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cardtext

def main():
    out, dic = cardtext.load()
    def expand(s, depth=0):
        if depth > 5: return s
        return re.sub(r'\$d(\d{3})', lambda m: expand(dic[int(m.group(1))], depth + 1), s)
    res = {}
    for cid, syms in out.items():
        res[str(cid)] = expand(''.join(chr(x) for x in syms if x < 0xE000))
    json.dump(res, open(os.path.join(HERE, 'card_text.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('wrote', len(res), 'card texts')
    return res

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    r = main()
    for k in ('4007', '6000', '9839'): print(k, r.get(k, '')[:300])
