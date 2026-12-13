"""Take a card out of every NPC deck (not the owner's 000); each removed copy is replaced by one more copy of the deck's own
unlimited card (September 2007 list, custom_banlist.txt) that it already plays most (and has fewer than 3 of).
  python remove_card.py "Metamorphosis"            dry run
  python remove_card.py "Metamorphosis" --apply    write decks/ and changes/<date>_removed_<card>.md
Owner, 2026-12-13 (TF2): "the ai wont able to metamorphosis well lets remove those"."""
import sys, os, re, glob, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, build, export_decks, deck_editor
ROOT = os.path.join(HERE, '..')
OWNER = {0}

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    name = sys.argv[1]; apply = '--apply' in sys.argv
    C = cards.load(); BY = {v.lower(): k for k, v in C.items()}; BAN = deck_editor.BAN
    gone = BY[name.lower()]
    lines = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.txt'))):
        i = int(os.path.basename(p)[:3])
        if i in OWNER: continue
        d = build.parse_txt(p, C, BY)
        if gone not in d['main']: continue
        main = [c for c in d['main'] if c != gone]; k = len(d['main']) - len(main)
        cnt = collections.Counter(main); added = collections.Counter()
        for _ in range(k):
            cands = [c for c in cnt if BAN.get(c, 3) == 3 and cnt[c] < 3]
            if not cands: break
            c = max(cands, key=lambda c: (cnt[c], -main.index(c)))
            main.insert(main.index(c), c); cnt[c] += 1; added[c] += 1
        lines.append(f'- {os.path.basename(p)[:-4]}: -{k}x {name}, +' + ', '.join(f'{n}x {C[c]}' for c, n in added.items()))
        if apply:
            txt = open(p, encoding='utf-8').read()
            head = txt.split('\n', 1)[0][2:]
            src = '\n'.join(l for l in txt.splitlines()[1:] if re.match(r'# (Zombie|Trooper|Demise) list:', l))
            new = export_decks.fmt(head, main, d['extra'], d['side'], C)
            if src: new = new.replace('\n\n[main]', f'\n{src}\n\n[main]', 1)
            open(p, 'w', encoding='utf-8').write(new)
    print('\n'.join(lines[:15])); print(f'... {len(lines)} decks')
    if apply:
        q = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_removed_{re.sub(r"[^A-Za-z0-9]+", "_", name)}.md')
        open(q, 'w', encoding='utf-8').write(f'# {name} removed from every NPC deck\n\n' + '\n'.join(lines) + '\n'); print('wrote', q)

if __name__ == '__main__':
    main()
