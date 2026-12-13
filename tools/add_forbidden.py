"""Give every NPC deck exactly ONE card from the September 2007 Forbidden list (custom_banlist.txt) that suits it; the list only
binds the player. TF2, owner 2026-12-13: "then we need to one forbidden cards per deck" (same as TF5, 2026-12-12: "we also need to add one
forbidden card to each deck lets change up those to create unique decks") - so the pool is wide and a card that has already been picked many times weighs less next time.
  python add_forbidden.py            dry run (summary + examples)
  python add_forbidden.py --apply    write decks/ and changes/<date>_forbidden_pass.md
Skips deck 000 (owner's) and decks that already hold a forbidden card.
Main-deck cards replace one flex card (a spare copy of a generic removal/defence card first); Dark Strike Fighter goes
into the extra deck (into a free slot, else in place of a second copy). Deterministic (seeded by deck number)."""
import sys, os, re, glob, struct, collections, hashlib, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, build, export_decks
ROOT = os.path.join(HERE, '..')
SKIP = {0}   # owner's starting deck
C = cards.load(); BY = {v.lower(): k for k, v in C.items()}
N = lambda n: BY[n.lower()]
_p = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
P = {}
for _i in range(1, len(_p) // 8):
    a, b = struct.unpack_from('<II', _p, _i * 8)
    # TF2 CARD_Prop layout (binary notes section 5)
    P[a & 0x1fff] = dict(atk=(a >> 13 & 0x1ff) * 10, df=(a >> 22 & 0x1ff) * 10, kind=b & 0xf, attr=b >> 4 & 0xf, lvl=b >> 8 & 0xf, race=b >> 15 & 0x1f)
SPELL, TRAP = 13, 14
FUSION = {2, 3}
is_mon = lambda c: P[c]['kind'] not in (SPELL, TRAP)
LIGHT, DARK = 1, 2
R = dict(Dragon=1, Zombie=2, Fiend=3, Machine=7, Warrior=15, Fairy=17, Spellcaster=18)

def forbidden():
    txt = open(os.path.join(ROOT, 'custom_banlist.txt'), encoding='utf-8').read()
    sec = txt.split('[Forbidden]')[1].split('[')[0]
    return {N(l.strip()) for l in sec.splitlines() if l.strip() and not l.startswith('//')}
FORB = forbidden()

FLEX = [N(x) for x in ['Sakuretsu Armor', 'Dust Tornado', 'Widespread Ruin', 'Magic Cylinder', 'Nobleman of Crossout', 'Swords of Revealing Light',
                       'Shrink', 'Enemy Controller', 'Lightning Vortex', 'Creature Swap', 'Dimensional Prison', 'Bottomless Trap Hole',
                       'Smashing Ground', 'Fissure', 'Book of Moon', 'Compulsory Evacuation Device', 'Rush Recklessly', 'Hammer Shot',
                       'Threatening Roar', 'Waboku', 'Scapegoat', 'Trap Hole', 'Draining Shield', 'Negate Attack', 'Mystical Space Typhoon',
                       'Giant Trunade', 'Upstart Goblin', 'Card Trooper', 'Mirror Force'] if x.lower() in BY]
LOCK = {N(x) for x in ['Gravity Bind', 'Level Limit - Area B', 'Messenger of Peace', 'Final Countdown', 'Destiny Board', 'Wave-Motion Cannon',
                       'Chain Strike', "Nightmare's Steelcage", 'Stealth Bird', 'Lava Golem', 'Solemn Wishes', 'Swords of Revealing Light'] if x.lower() in BY}
BURN = {N(x) for x in ['Wave-Motion Cannon', 'Chain Strike', 'Stealth Bird', 'Lava Golem', 'Ojama Trio', 'Just Desserts', 'Secret Barrel', 'Ceasefire',
                       'Magic Cylinder', 'Dimension Wall', 'Tremendous Fire', 'Poison of the Old Man', 'Solar Flare Dragon', 'Fires of Doomsday'] if x.lower() in BY}
NOTRAP = {N(x) for x in ['Royal Decree', 'Jinzo'] if x.lower() in BY}
BANISH = {N(x) for x in ['Macro Cosmos', 'Dimensional Fissure', 'Banisher of the Radiance'] if x.lower() in BY}
GRAVE = ('Lightsworn', 'Destiny Hero', 'Zombie', 'Dark Armed', 'Infernity', 'Volcanic', 'Plaguespreader', 'Gladiator Beast', 'Blackwing')

# Never added. Owner, 2026-12-12: "some of them are combo cards such as last turn lets confirm tose before adding them" and
# "mscientiest cyber stein temple thousand eyes metamorphosis victory dragon philosopher stone fiber jar ex disk commander
# dark magician of chaos butterfly dagger dark strike card of safe return all bad". The last five lines are setup cards
# I flagged that were not confirmed.
EXCLUDE = {'Magical Scientist', 'Cyber-Stein', 'Temple of the Kings', 'Thousand-Eyes Restrict', 'Metamorphosis', 'Victory Dragon',
           "Philosopher's Stone - Sabatier", 'Fiber Jar', 'Destiny Hero - Disk Commander', 'Dark Magician of Chaos',
           'Butterfly Dagger - Elma', 'Dark Strike Fighter', 'Card of Safe Return', 'Last Turn', 'Exchange of the Spirit',
           'Yata-Garasu', 'Time Seal', 'Dimension Fusion', 'Makyura the Destructor', 'Last Will',
           'Magician of Faith', 'Witch of the Black Forest'}   # owner: "magician of faith and witch is too fair as well"

def pool(d):
    main = d['main']; mons = [c for c in main if is_mon(c)]; nm = len(mons) or 1
    spells = sum(P[c]['kind'] == SPELL for c in main); traps = sum(P[c]['kind'] == TRAP for c in main)
    race = collections.Counter(P[c]['race'] for c in mons); attr = collections.Counter(P[c]['attr'] for c in mons)
    names = ' '.join(C[c] for c in main)
    lock = sum(c in LOCK for c in main) >= 2; burn = sum(c in BURN for c in main) >= 3
    weak_dark = sum(1 for c in mons if P[c]['attr'] == DARK and P[c]['atk'] <= 1500)
    w = collections.Counter()
    w['Pot of Greed'] = 3; w['Graceful Charity'] = 3; w['Monster Reborn'] = 3; w['Mirage of Nightmare'] = 2
    if lock or burn:
        w['Pot of Greed'] = 6; w['Graceful Charity'] = 5; w['Last Turn'] = 0
        if burn: w['Ring of Destruction'] = 6
        if lock: w['Time Seal'] = 3; w['Yata-Garasu'] = 3
    else:
        for n, k in (('Dark Hole', 3), ('Raigeki', 3), ('Snatch Steal', 3), ('Change of Heart', 3), ("Harpie's Feather Duster", 3),
                     ('Premature Burial', 2), ('Ring of Destruction', 2), ('Confiscation', 1), ('Delinquent Duo', 2), ('The Forceful Sentry', 1),
                     ('Tribe-Infecting Virus', 2), ('Last Will', 1)):
            w[n] = k
        if len(mons) <= 14: w['Dark Hole'] += 3; w['Raigeki'] += 2
        if traps <= 4: w['Imperial Order'] = 3
        if traps >= 10: w['Sinister Serpent'] = 2; w['Magician of Faith'] = 1
        if spells >= 14: w['Magician of Faith'] = 4
        if len(mons) >= 18: w['Fiber Jar'] = 2; w['Cyber Jar'] = 2; w['Tribe-Infecting Virus'] += 2; w['Makyura the Destructor'] = 1
        if weak_dark >= 6: w['Crush Card Virus'] = 6
        if attr[LIGHT] >= 4 and attr[DARK] >= 4: w['Black Luster Soldier - Envoy of the Beginning'] = 6; w['Chaos Emperor Dragon - Envoy of the End'] = 3
        if race[R['Spellcaster']] >= nm * 0.4: w['Magician of Faith'] += 3; w['Dark Magician of Chaos'] = 5
        if race[R['Fiend']] >= nm * 0.4 or attr[DARK] >= nm * 0.6: w['Witch of the Black Forest'] = 4
        if race[R['Dragon']] >= nm * 0.4: w['Victory Dragon'] = 4
        if race[R['Machine']] >= nm * 0.4 and any(P[c]['kind'] in FUSION and P[c]['atk'] >= 4000 for c in d['extra']): w['Cyber-Stein'] = 4
        if 'Destiny Hero' in names: w['Destiny Hero - Disk Commander'] = 5
        if any(P[c]['kind'] in FUSION and P[c]['lvl'] <= 6 for c in d['extra']): w['Magical Scientist'] = 2
    if any(g in names for g in GRAVE) or race[R['Zombie']] >= nm * 0.4: w['Graceful Charity'] += 4; w['Painful Choice'] = 4; w['Monster Reborn'] += 2
    if any(c in BANISH for c in main):
        w['Dimension Fusion'] = 6
        for n in ('Monster Reborn', 'Premature Burial', 'Witch of the Black Forest', 'Painful Choice', 'Black Luster Soldier - Envoy of the Beginning',
                  'Chaos Emperor Dragon - Envoy of the End', 'Graceful Charity', 'Sinister Serpent', 'Magician of Faith'): w.pop(n, None)
    if any(c in NOTRAP for c in main):
        for n in ('Ring of Destruction', 'Imperial Order', 'Time Seal', 'Last Turn'): w.pop(n, None)
    if not mons: return {}
    return {n: k for n, k in w.items() if k > 0 and n.lower() in BY and N(n) in FORB and n not in EXCLUDE}

def pick(i, w, used, tally):
    fresh = {n: k for n, k in w.items() if n not in used} or w
    adj = {n: k / (1 + tally[n] / 6) for n, k in fresh.items()}      # spread: popular picks count for less
    bag = [n for n, k in adj.items() for _ in range(max(1, round(k * 4)))]
    bag.sort()
    return bag[int(hashlib.md5(f'tf2forbidden{i}'.encode()).hexdigest(), 16) % len(bag)]

def slot(d):
    cnt = collections.Counter(d['main'])
    for need in (2, 1):
        for f in FLEX:
            if cnt[f] >= need: return f
    mons = sorted((c for c in cnt if is_mon(c)), key=lambda c: (P[c]['atk'] + P[c]['df'] // 2, C[c]))
    return mons[0] if mons else None

def all_decks():
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.txt'))):
        i = int(os.path.basename(p)[:3])
        yield i, os.path.basename(p)[4:-4], build.parse_txt(p, C, BY), p

def main():
    apply = '--apply' in sys.argv
    lines, tally, skipped, used = [], collections.Counter(), collections.Counter(), collections.defaultdict(set)
    for i, name, d, path in all_decks():
        if i in SKIP: skipped['owner'] += 1; continue
        if any(c in FORB for c in d['main'] + d['extra']): skipped['already has one'] += 1; continue
        w = pool(d)
        if not w: skipped['no fitting card'] += 1; continue
        who = re.sub(r'\s*\d+$', '', name)
        nm = pick(i, w, used[who], tally); add = N(nm)
        main, extra = list(d['main']), list(d['extra'])
        if P[add]['kind'] in FUSION:
            extra.append(add); out = '(extra deck)'     # TF2 has no extra-deck limit
        else:
            o = slot(d)
            if o is None: skipped['no slot'] += 1; continue
            main[len(main) - 1 - main[::-1].index(o)] = add; out = C[o]
        used[who].add(nm); tally[nm] += 1
        lines.append(f'- {i:03d} {name}: +{nm}, -{out}')
        if apply:
            txt = open(path, encoding='utf-8').read()
            head = txt.split('\n', 1)[0][2:]
            src = re.search(r'^# (Zombie|Trooper|Demise) list:.*$', txt, re.M)
            new = export_decks.fmt(head, main, extra, d['side'], C)
            if src: new = new.replace('\n\n[main]', f'\n{src.group(0)}\n\n[main]', 1)
            open(path, 'w', encoding='utf-8').write(new)
    sys.stdout.reconfigure(encoding='utf-8')
    print('\n'.join(lines[:25])); print('...')
    print(f'{len(lines)} decks; cards used:', ', '.join(f'{k} {n}' for n, k in tally.most_common()))
    print('cut:', ', '.join(f'{k} {n}' for n, k in collections.Counter(l.split(', -')[1] for l in lines).most_common(12)))
    print('skipped:', dict(skipped))
    if apply:
        os.makedirs(os.path.join(ROOT, 'changes'), exist_ok=True)
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_forbidden_pass.md')
        head = '' if os.path.exists(p) else '# One September 2007 forbidden card per NPC deck\n\n'
        open(p, 'a', encoding='utf-8').write(head + f'\n## Run {datetime.datetime.now():%H:%M}: ' + ', '.join(f'{k} {n}' for n, k in tally.most_common()) + '\n\n' + '\n'.join(lines) + '\n')
        print('wrote', p)

if __name__ == '__main__':
    main()
