"""Rebuild decks from ../decks/*.txt into BOOT.BIN and write a patched ISO copy.
usage: python build.py [--test] [--no-iso]
  (default)  -> ../TF2_mod_stable.iso   black-and-white game icon; only changes confirmed working in play
  --test     -> ../TF2_mod_test.iso     purple/amber game icon; stable changes + the experiments in TEST_FEATURES
The original ISO is never modified. Both builds have the same game ID, so PPSSPP shares save data between them."""
import sys, os, re, struct, shutil, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ehp, tfdeck, export_decks, isopatch, isoicon, packs2, prxlink
ROOT = os.path.abspath(os.path.join(HERE, '..'))
ORIG_ISO = r'D:\PSP\Yu-Gi-Oh! GX - Tag Force 2 (Europe) (En,Fr,De,Es,It) (v2.00).iso'
TEST = '--test' in sys.argv
OUT_ISO = os.path.join(ROOT, 'TF2_mod_test.iso' if TEST else 'TF2_mod_stable.iso')
STABLE_FEATURES = {'dp_x2', 'packs_on_sale', 'half_price', 'all_cards', 'forbidden_one'}   # confirmed by the owner (2026-12-13)
TEST_FEATURES = set()          # experiments built into the test ISO only
# The TF3 quality-of-life set (owner, 2026-12-13: "same as tf3"), ported to TF2 addresses (binary notes 3, 7, 9):
# 'dp_x2' duel DP reward doubled; 'packs_on_sale' a pack once unlocked stays on sale; 'half_price' pack prices halved;
# 'all_cards' the 18 playable cards no pack had go into pack 15; 'forbidden_one' one forbidden card allowed in the
# player's deck after one finished story (TF2's own threshold: 6).
FEATURE = lambda name: name in STABLE_FEATURES or (TEST and name in TEST_FEATURES)
EBOOT_PATH, BOOT_PATH = '/PSP_GAME/SYSDIR/EBOOT.BIN', '/PSP_GAME/SYSDIR/BOOT.BIN'
BOOT_SIZE = 1195428            # plain ELF; EBOOT.BIN (encrypted, 1,195,776 bytes) is what the game boots
EHP_OFF = export_decks.EHP_OFF

def parse_txt(path, C, byname):
    secs = {'main': [], 'extra': [], 'side': []}
    cur = None
    for ln, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = re.sub(r'(^|\s)#(?!\d).*$', '', raw).strip()
        if not line: continue
        m = re.match(r'\[(main|extra|side)\]', line)
        if m: cur = secs[m.group(1)]; continue
        if cur is None: raise SystemExit(f'{path}:{ln}: card before any [section]')
        cnt = 1
        m = re.match(r'(\d)\s*x\s+(.*)', line, re.I)
        if m: cnt, line = int(m.group(1)), m.group(2).strip()
        m = re.match(r'(\d{4,5})(\s|$)', line)
        if m:
            cid = int(m.group(1))
            if cid not in C: raise SystemExit(f'{path}:{ln}: unknown card id {cid}')
        else:
            cid = byname.get(line.lower())
            if cid is None: raise SystemExit(f'{path}:{ln}: unknown card name "{line}" (see card_list.tsv)')
        cur += [cid] * cnt
    return secs

def blank(tbl):
    cnt = struct.unpack_from('<I', tbl, 0)[0]
    return struct.pack('<III', cnt, 12, 12 + cnt * 4) + bytes(cnt * 4 + 2)

def build_decks(boot, C, byname):
    files, total = export_decks.load_archive(bytes(boot))
    changed, new_files = [], []
    for name, data in files:
        m = re.match(r'RCP(\d+)\.ydc', name)
        if m:
            g = glob.glob(os.path.join(ROOT, 'decks', m.group(1) + ' *.txt'))
            if len(g) == 1:
                s = parse_txt(g[0], C, byname)
                hdr = tfdeck.parse_ydc(data)[0]
                nd = tfdeck.build_ydc(hdr, s['main'], s['extra'], s['side'])
                if nd != data:
                    label = os.path.basename(g[0])
                    if not 40 <= len(s['main']) <= 80: raise SystemExit(f'{label}: main deck has {len(s["main"])} cards (must be 40-80)')
                    if len(s['side']) > 15: raise SystemExit(f'{label}: side deck has {len(s["side"])} cards (max 15)')
                    for cid, k in collections.Counter(s['main'] + s['extra'] + s['side']).items():
                        if k > 3: print(f'  warning: {label}: {k} copies of {C[cid]}')
                    changed.append(f'{label}  ({len(s["main"])}/{len(s["extra"])}/{len(s["side"])})')
                    data = nd
        new_files.append((name, data))
    arc = ehp.pack(new_files)
    if len(arc) > total:
        # Free ~9.6 KB by blanking the Japanese deck-name table (the European release has no Japanese).
        new_files = [(n, blank(d) if n == 'recipe_name_j.bin' else d) for n, d in new_files]
        arc = ehp.pack(new_files)
        print('note: blanked recipe_name_j.bin (Japanese deck names) to make room for bigger decks')
    used = len(arc)
    if len(arc) > total:
        raise SystemExit(f'deck archive is {len(arc) - total} bytes too big for its slot in BOOT.BIN - trim some decks (each card = 2 bytes)')
    arc = bytearray(arc + b'\0' * (total - len(arc)))
    struct.pack_into('<I', arc, 4, total)
    boot[EHP_OFF:EHP_OFF + total] = arc
    print(f'{len(changed)} deck(s) changed; archive uses {used}/{total} bytes')
    for c in changed: print('  ', c)
    return changed

MODDIR = os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule')

def patch_words(buf, name, va, old, new, what):
    """Replace instruction words at vaddr va, after checking the original ones."""
    o = va + prxlink.seg_off(buf)
    cur = struct.unpack_from(f'<{len(old)}I', buf, o)
    assert cur == tuple(old), f'{what}: unexpected code at {name} 0x{va:X}: {[hex(x) for x in cur]}'
    struct.pack_into(f'<{len(new)}I', buf, o, *new)

def patch_modules(boot):
    """Game-code patches: BOOT.BIN in place; returns {module name: bytes} for the modules that changed."""
    mods = {}
    def mod(name):
        if name not in mods: mods[name] = bytearray(open(os.path.join(MODDIR, name + '.prx'), 'rb').read())
        return mods[name]
    if FEATURE('dp_x2'):
        # rel_duel_mgr: the duel reward s4 goes to addDP (BOOT 0x601FC, jal at 0x8960) through 'move a0, s4' at 0x895C
        # and, on the usual path, in the delay slot of 'beql at, zero, 0x8960' at 0x88CC (which skips 0x895C - the first
        # build patched only 0x895C; owner: "double dp is not working"). Both become 'sll a0, s4, 1'. As in TF3 the
        # result screen still shows the undoubled figure.
        for va in (0x88CC, 0x895C): patch_words(mod('rel_duel_mgr'), 'rel_duel_mgr', va, [0x02802021], [0x00142040], 'dp_x2')
        print('DP: duel reward x2')
    if FEATURE('packs_on_sale'):
        # rel_shop 0xA4D0 copies every pack's saved 2-bit state (0 hidden, 1 not on sale, 2 on sale) into the pack table
        # the shop reads (same code as TF3 0xA564). 0xA508-0xA51C: state & 3 -> (state != 0) * 2.
        patch_words(mod('rel_shop'), 'rel_shop', 0xA508,
                    [0x92040000, 0x30430003, 0x2402FFFC, 0x00821024, 0x00431025, 0xA2020000],
                    [0x92040000,    # lbu  a0, 0(s0)
                     0x0002182B,    # sltu v1, zero, v0
                     0x00031840,    # sll  v1, v1, 1
                     0x308400FC,    # andi a0, a0, 0xFC
                     0x00831025,    # or   v0, a0, v1
                     0xA2020000],   # sb   v0, 0(s0)
                    'packs_on_sale')
        print('packs: unlocked packs stay on sale')
    if FEATURE('half_price') or FEATURE('all_cards'):
        d, base = bytes(boot), prxlink.seg_off(bytes(boot))
        swaps = packs2.plan_swaps(d, base, packs2.COPIES[0][1])[0] if FEATURE('all_cards') else []
        half = FEATURE('half_price')
        boot[:] = packs2.apply(bytes(boot), 'BOOT', swaps, half)
        for name in ('rel_shop', 'rel_story'):
            mods[name] = bytearray(packs2.apply(bytes(mod(name)), name, swaps, half))
        print(f'packs: {len(swaps)} missing cards added' + (', prices halved' if half else ''))
    if FEATURE('forbidden_one'):
        # Unlock byte at save base (BOOT 0x3EB54) + 0x20000 - 16783: bit 0 = one forbidden card allowed (getter 0x60FB0,
        # used by every deck check; setter 0x60F6C), bit 4 = a story was finished (setter 0x61138). rel_story 0xD7C
        # counts finished stories in s1 and sets bit 0 only from 6 ('slti v0, s1, 6' at 0xE1C) -> 1. That runs only
        # when a story is cleared, so the getter is also rewritten to accept bit 4 (as in TF3). The jal stays in its slot
        # (relocated word); ra is kept in t9 (0x3EB54 is a leaf using only v0/v1).
        patch_words(mod('rel_story'), 'rel_story', 0xE1C, [0x2A220006], [0x2A220001], 'forbidden_one')
        patch_words(boot, 'BOOT', 0x60FB0,
                    [0x27BDFFF0, 0xAFBF000C, 0x0C00FAD5, 0, 0x3C030002, 0x00431821, 0x9062BE71, 0x8FBF000C, 0x30420001, 0x03E00008, 0x27BD0010],
                    [0x03E0C821,    # move t9, ra
                     0,
                     0x0C00FAD5,    # jal  0x3EB54 (save base)
                     0,
                     0x3C030002, 0x00431821, 0x9062BE71,   # v0 = unlock byte
                     0x30420011,    # andi v0, v0, 0x11
                     0x03200008,    # jr   t9
                     0x0002102B,    # sltu v0, zero, v0
                     0], 'forbidden_one')
        print('forbidden-card allowance: after one finished story')
    return {k: bytes(v) for k, v in mods.items()}

def main():
    C = cards.load()
    byname = {v.lower(): k for k, v in C.items()}
    boot = bytearray(open(export_decks.BOOT, 'rb').read())
    assert len(boot) == BOOT_SIZE
    build_decks(boot, C, byname)
    mods = patch_modules(boot)
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'build', 'BOOT.BIN'), 'wb').write(boot)
    if '--no-iso' in sys.argv: return
    if not os.path.exists(OUT_ISO):
        print(f'copying original ISO to {os.path.basename(OUT_ISO)} (one time, ~1.8 GB)...')
        shutil.copyfile(ORIG_ISO, OUT_ISO)
    with open(OUT_ISO, 'r+b') as f:
        # The game boots EBOOT.BIN (encrypted). As in TF3, the plain BOOT.BIN ELF is written over its sectors (zero padded;
        # the directory record gets the ELF size) and into BOOT.BIN itself.
        for path in (EBOOT_PATH, BOOT_PATH):
            isopatch.replace_in_place(f, path, bytes(boot))
        # modules: the patched ones, and the originals for the rest (the ISO copy may hold older patches)
        for p in glob.glob(os.path.join(MODDIR, '*.prx')):
            name = os.path.basename(p)[:-4]
            isopatch.replace_in_place(f, f'/PSP_GAME/USRDIR/gmodule/{name}.prx', mods.get(name) or open(p, 'rb').read())
        if mods: print('modules patched:', ', '.join(sorted(mods)))
        with open(ORIG_ISO, 'rb') as o:
            for path in ('/PSP_GAME/ICON0.PNG', '/PSP_GAME/PIC1.PNG'):
                _, lba, size = isopatch.find_record(o, path); o.seek(lba * 2048); png = o.read(size)
                isopatch.replace_in_place(f, path, isoicon.duotone(png) if TEST else isoicon.black_and_white(png))
        print('icon:', 'purple/amber (test build)' if TEST else 'black and white (stable build)')
    print('wrote', OUT_ISO)

if __name__ == '__main__':
    main()
