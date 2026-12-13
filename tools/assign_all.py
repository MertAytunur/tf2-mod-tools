"""Give every NPC deck (all but the owner's 000) a tournament list from Format Library: Zombie (September 2007) lists
first, Trooper (June 2007) and Demise (March 2007) lists as well, all made legal under the September 2007 list.
Owner, 2026-12-13: "the format we are gonna do for tag force 2 is called zombie september 2007"; "you can pull from
demise and trooper format as well".
  python assign_all.py            dry run: archetype per deck + counts
  python assign_all.py --apply    write decks/ and changes/<date>_zombie_all.md
Choice per deck:
 1. its own theme: the archetype whose lists share the most rare cards with the deck's original cards (idf score,
    as TF5's theme_match), if the score is >= DECK_T;
 2. else the least-used archetype so far (variety; only archetypes with at least MIN_LISTS lists).
Within an archetype lists are ranked by format (Zombie, Trooper, Demise), then placing, newest first; each list is used
once while unused ones remain. Side decks are dropped. Lists are used as played: Trooper/Demise lists are NOT made
legal under the September 2007 list (owner, 2026-12-13: "dont make them legal its ok"); legalize() is kept, unused.
OTK archetypes were never downloaded."""
import sys, os, re, glob, json, math, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, ydk_import, export_decks, build, deck_editor
ROOT = os.path.join(HERE, '..'); FL = os.path.join(ROOT, 'formatlibrary')
OWNER = ydk_import.OWNER_DECKS
DECK_T, MIN_LISTS = 0.25, 3
FORMAT_RANK = {'Zombie': 0, 'Trooper': 1, 'Demise': 2}

def load_lists(P):
    meta = json.load(open(os.path.join(FL, 'picked.json'), encoding='utf-8'))
    out = {}
    for p in glob.glob(os.path.join(FL, 'ydk', '*.ydk')):
        i = os.path.splitext(os.path.basename(p))[0]
        if i not in meta: continue
        s = ydk_import.read_list(p)
        out[i] = dict(meta[i], main=[P[c] for c in s['main'] if c in P], extra=[P[c] for c in s['extra'] if c in P],
                      missing=[c for c in s['main'] + s['extra'] if c not in P])
    return out

def legalize(main, extra, ban):
    """-> (main, extra, notes): copies above the September 2007 limits removed; main refilled to its old size."""
    notes, n0 = [], len(main)
    def clamp(lst):
        cnt, out = collections.Counter(), []
        for c in lst:
            if cnt[c] < ban.get(c, 3): out.append(c); cnt[c] += 1
        return out
    m2, e2 = clamp(main), clamp(extra)
    cut = collections.Counter(main) - collections.Counter(m2)
    if cut: notes.append('removed ' + ', '.join(f'{k}x {c}' for c, k in cut.items()))
    cnt = collections.Counter(m2); added = collections.Counter()
    while len(m2) < max(40, min(n0, 40)) or len(m2) < n0:
        cands = [c for c in cnt if ban.get(c, 3) == 3 and cnt[c] < 3]
        if not cands: break
        c = max(cands, key=lambda c: (cnt[c], -m2.index(c)))
        m2.insert(m2.index(c), c); cnt[c] += 1; added[c] += 1
    if added: notes.append('added ' + ', '.join(f'{k}x {c}' for c, k in added.items()))
    return m2, e2, notes

def main():
    apply = '--apply' in sys.argv; sys.stdout.reconfigure(encoding='utf-8')
    C = cards.load(); BY = {v.lower(): k for k, v in C.items()}; P = ydk_import.passcode_map(); BAN = deck_editor.BAN
    L = {i: x for i, x in load_lists(P).items() if len(x['main']) >= 40}
    df = collections.Counter(c for x in L.values() for c in set(x['main'])); NL = len(L)
    idf = lambda c: math.log(NL / df[c]) if df[c] else math.log(NL)
    by_arch = collections.defaultdict(list)
    for i, x in L.items(): by_arch[x['deckTypeName']].append(i)
    for t in by_arch:
        by_arch[t].sort(key=lambda i: (FORMAT_RANK.get(L[i]['format'], 9), L[i]['placement'] or 999, -int(L[i]['publishDate'][:10].replace('-', ''))))
    npc = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks_original', '*.txt'))):
        n = int(os.path.basename(p)[:3])
        if n not in OWNER: npc[n] = (os.path.basename(p)[4:-4], build.parse_txt(p, C, BY)['main'])
    choice, why, use = {}, {}, collections.Counter()
    for n, (name, main) in npc.items():
        own = set(main); tot = sum(idf(c) for c in own) or 1
        best = collections.defaultdict(float)
        for i, x in L.items():
            s = sum(idf(c) for c in own & set(x['main'])) / tot
            best[x['deckTypeName']] = max(best[x['deckTypeName']], s)
        t, s = max(best.items(), key=lambda kv: kv[1])
        if s >= DECK_T: choice[n], why[n] = t, f'theme {s:.2f}'; use[t] += 1
    pool = [t for t in by_arch if len(by_arch[t]) >= MIN_LISTS]
    for n in npc:
        if n in choice: continue
        t = min(pool, key=lambda t: (use[t] / len(by_arch[t]), t))
        choice[n], why[n] = t, 'variety'; use[t] += 1
    per = collections.defaultdict(list)
    for n, t in choice.items(): per[t].append(n)
    lines, rows, fixed = [], [], 0
    for t, ns in per.items():
        for k, n in enumerate(sorted(ns)):
            i = by_arch[t][k % len(by_arch[t])]; x = L[i]
            main, extra, notes = x['main'], x['extra'], []    # as played (owner: "dont make them legal")
            fixed += bool(notes)
            g = glob.glob(os.path.join(ROOT, 'decks', f'{n:03d} *.txt'))[0]
            head = open(g, encoding='utf-8').readline().rstrip('\n')[2:]
            src = (f"# {x['format']} list: {t}, place {x['placement']} at {x['eventAbbreviation']} by {x['builderName']} "
                   f"(https://formatlibrary.com/decks/{i}, Format Library)")
            if notes: src += '\n# September 2007 list: ' + '; '.join(re.sub(r'(\d+)x (\d+)', lambda m: f'{m.group(1)}x {C[int(m.group(2))]}', s) for s in notes)
            txt = export_decks.fmt(head, main, extra, [], C).replace('\n\n[main]', f'\n{src}\n\n[main]', 1)
            rows.append((n, npc[n][0], t, why[n], i, x['format']))
            lines.append(f'- {n:03d} {npc[n][0]}: {t} ({why[n]}), {x["format"]} list {i}' + (f' - {"; ".join(notes)}' if notes else ''))
            if apply: open(g, 'w', encoding='utf-8').write(txt)
    rows.sort()
    for n, name, t, w, i, f in rows: print(f'{n:03d} {name[:22]:22} {t[:26]:26} {w:12} {f}')
    c = collections.Counter(r[2] for r in rows)
    print(f'\n{len(rows)} decks, {len(c)} archetypes, {len({r[4] for r in rows})} different lists;',
          collections.Counter(r[3].split()[0] for r in rows), collections.Counter(r[5] for r in rows))
    print('archetypes:', ', '.join(f'{t} {k}' for t, k in c.most_common()))
    if apply:
        os.makedirs(os.path.join(ROOT, 'changes'), exist_ok=True)
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_zombie_all.md')
        open(p, 'w', encoding='utf-8').write('# Every NPC deck a Zombie / Trooper / Demise list (September 2007 legal)\n\n' + '\n'.join(sorted(lines)) + '\n')
        print('wrote', p)

if __name__ == '__main__':
    main()
