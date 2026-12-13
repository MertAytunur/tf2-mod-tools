"""Download decklists (.ydk) of the given Format Library formats into ../formatlibrary/ydk/<id>.ydk.
usage: python fetch_formatlibrary.py Zombie Trooper Demise
For each format: the deck index (/api/decks?filter=format:eq:<name>) is saved as formatlibrary/<name>_index.json, then every
deck is downloaded except OTK archetypes (owner, TF5 2026-12-12: "do not download otk decks as ai wont be able to play
them well") and untyped ones. formatlibrary/picked.json collects the metadata (with the format name).
Owner, 2026-12-13: Zombie first; "you can pull from demise and trooper format as well".
robots.txt of formatlibrary.com only disallows /ads. One request every 1.5 s. Already-downloaded files are kept."""
import json, os, time, urllib.request, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'formatlibrary')
SKIP_TYPES = {None, '', 'None', 'Other'}

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=30).read()

def index(fmt):
    out = []
    for page in range(1, 50):
        d = json.loads(get(f'https://formatlibrary.com/api/decks?page={page}&limit=100&sort=publishDate:desc&filter=format:eq:{fmt}'))
        out += d; time.sleep(1.5)
        if len(d) < 100: break
    json.dump(out, open(os.path.join(D, f'{fmt.lower()}_index.json'), 'w', encoding='utf-8'))
    return out

if __name__ == '__main__':
    os.makedirs(os.path.join(D, 'ydk'), exist_ok=True)
    pp = os.path.join(D, 'picked.json')
    meta = json.load(open(pp, encoding='utf-8')) if os.path.exists(pp) else {}
    for fmt in sys.argv[1:]:
        idx = index(fmt)
        todo = [x for x in idx if x['deckTypeName'] not in SKIP_TYPES and 'OTK' not in x['deckTypeName'].upper()]
        print(fmt, len(idx), 'decks,', len(todo), 'wanted', flush=True)
        for i, x in enumerate(todo):
            meta[str(x['id'])] = dict({k: x.get(k) for k in ('deckTypeName', 'placement', 'eventAbbreviation', 'builderName', 'publishDate', 'origin')}, format=fmt)
            p = os.path.join(D, 'ydk', f"{x['id']}.ydk")
            if os.path.exists(p): continue
            try: open(p, 'wb').write(get(f"https://formatlibrary.com/api/decks/download/{x['id']}"))
            except Exception as e: print('failed', x['id'], e)
            if i % 50 == 0: print(f'  {i}/{len(todo)}', flush=True)
            time.sleep(1.5)
        json.dump(meta, open(pp, 'w', encoding='utf-8'), indent=0)
    print('done:', len(meta), 'decks in picked.json')
