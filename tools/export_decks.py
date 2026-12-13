"""Export every NPC deck from BOOT.BIN into editable text files in ../decks/ (and pristine copies in ../decks_original/)."""
import sys, os, re, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ehp, tfdeck
ROOT = os.path.join(HERE, '..')
BOOT = os.path.join(ROOT, 'extracted', 'PSP_GAME', 'SYSDIR', 'BOOT.BIN')
EHP_OFF = 0xc37e4

def load_archive(boot):
    total = struct.unpack_from('<I', boot, EHP_OFF + 4)[0]
    arc = boot[EHP_OFF:EHP_OFF + total]
    return [(n, arc[d:d+s]) for n, d, s in ehp.parse(arc)], total

def fmt(hdr_name, main, extra, side, C):
    out = [f'# {hdr_name}', '# Line format:  <card id> <name>   (name is just a comment; you can also write "3x <exact card name>")', '']
    for title, sec in (('main', main), ('extra', extra), ('side', side)):
        out.append(f'[{title}]  # {len(sec)} cards')
        out += [f'{c} {C.get(c, "???")}' for c in sec]
        out.append('')
    return '\n'.join(out)

if __name__ == '__main__':
    C = cards.load()
    files, total = load_archive(open(BOOT, 'rb').read())
    fd = dict(files)
    names = tfdeck.strtbl(fd['recipe_name_e.bin'])
    for sub in ('decks', 'decks_original'):
        os.makedirs(os.path.join(ROOT, sub), exist_ok=True)
    idx = []
    for n, data in files:
        m = re.match(r'RCP(\d+)\.ydc', n)
        if not m: continue
        i = int(m.group(1))
        nm = names[i] if i < len(names) and names[i] else 'unnamed'
        h, main, extra, side, _ = tfdeck.parse_ydc(data)
        fn = f'{i:03d} {re.sub(r"[^A-Za-z0-9 .-]", "", nm).strip()}.txt'
        txt = fmt(f'RCP{i:03d} - {nm}', main, extra, side, C)
        open(os.path.join(ROOT, 'decks_original', fn), 'w', encoding='utf-8').write(txt)
        p = os.path.join(ROOT, 'decks', fn)
        if not os.path.exists(p): open(p, 'w', encoding='utf-8').write(txt)
        idx.append(f'{i:03d}\t{nm}\t{len(main)}/{len(extra)}/{len(side)}\t' + ', '.join(dict.fromkeys(C.get(c, '?') for c in main[:6])))
    open(os.path.join(ROOT, 'deck_index.tsv'), 'w', encoding='utf-8').write('id\tname\tmain/extra/side\tfirst cards\n' + '\n'.join(idx))
    c2 = sorted(C.items())
    open(os.path.join(ROOT, 'card_list.tsv'), 'w', encoding='utf-8').write('id\tname\n' + '\n'.join(f'{k}\t{v}' for k, v in c2))
    print('exported', len(idx), 'decks')
