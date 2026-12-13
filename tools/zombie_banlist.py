"""Write custom_banlist.txt from Format Library's Zombie-format list (formatlibrary/banlist_sep2007.json =
https://formatlibrary.com/api/banlists/September%202007?category=TCG) and install it as a TF2 download list (tools/ygl.py).
Cards map by passcode (card.artworkId), else by exact name (Format Library uses alternate-art passcodes for a few cards,
e.g. Monster Reborn 83764719; TF2 stores 83764718)."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ygl, ydk_import, cards
d = json.load(open(os.path.join(HERE, '..', 'formatlibrary', 'banlist_sep2007.json'), encoding='utf-8'))
P = ydk_import.passcode_map(); C = cards.load(); by = {v.lower(): k for k, v in C.items()}
lim, miss = {}, []
for key, l in (('forbidden', 0), ('limited', 1), ('semiLimited', 2)):
    for x in d[key]:
        c = P.get(int(x['card']['artworkId'])) or by.get(x['cardName'].lower())
        if c is None: miss.append(x['cardName'])
        else: lim[c] = l
ygl.write_txt('Zombie (September 2007)', lim)
if '--no-install' not in sys.argv:
    out, name, pairs = ygl.install()
    print('installed', out, '-', name, len(pairs), 'cards')
print('not in TF2:', miss or 'none')
