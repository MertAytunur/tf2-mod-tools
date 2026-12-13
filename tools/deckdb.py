"""Shared data for deck analysis: cards, props, text, mentions, banlist, deck loading."""
import sys, os, re, json, glob, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, build
ROOT = os.path.abspath(os.path.join(HERE, '..'))
C = cards.load(); BYNAME = {v.lower(): k for k, v in C.items()}
BAN = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'banlist_ids.json'))).items()}
TEXT = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'card_text.json'), encoding='utf-8')).items()}
P = {}
_prop = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
for _i in range(1, len(_prop) // 8):
    _a, _b = struct.unpack_from('<II', _prop, _i * 8)
    P.setdefault(_a & 0x1fff, dict(kind=_b & 0x3f, attr=_b >> 6 & 0xf, race=_b >> 17 & 0x1f, level=_b >> 10 & 0xf, atk=(_a >> 14 & 0x1ff) * 10, df=(_a >> 23) * 10, sub=_b >> 14 & 7))
SPELL, TRAP, TOKEN = 0x1b, 0x1d, 0x15
EXTRA = {0x05, 0x07, 0x23, 0x25}
def is_mon(c): return P[c]['kind'] not in (SPELL, TRAP)
def is_normal(c): return P[c]['kind'] in (0x01, 0x1f)
def is_tuner(c): return P[c]['kind'] in (0x1f, 0x21)
def lim(c): return BAN.get(c, 3)

# ---- card-to-card references ($mNNNN in raw text) and quoted archetypes ----
MENTIONS = {}; ARCH = {}
for _c, _t in list(TEXT.items()):
    if _c not in P: continue
    MENTIONS[_c] = {int(m) for m in re.findall(r'\$m(\d+)', _t) if int(m) in P} - {_c}
    TEXT[_c] = re.sub(r'\$m(\d+)', lambda m: C.get(int(m.group(1)), '?'), _t)
    ARCH[_c] = set(re.findall(r'"([A-Z][A-Za-z .\x27-]{2,30})"', TEXT[_c] if False else re.sub(r'"\$m\d+"', '', _t)))

def load_deck(i, sub='decks'):
    g = glob.glob(os.path.join(ROOT, sub, f'{i:03d} *.txt'))
    return build.parse_txt(g[0], C, BYNAME), g[0]
def all_decks(sub='decks'):
    for p in sorted(glob.glob(os.path.join(ROOT, sub, '*.txt'))):
        yield int(os.path.basename(p)[:3]), os.path.basename(p)[4:-4], build.parse_txt(p, C, BYNAME), p
