"""TF2 pack table: read it and patch all three copies the same way.
48 packs x 12 bytes: u32 a (cards-per-pack<<2 | saved state, filled at run time), u16 price, u16 type, u32 ptr ->
4 rarity tiers of (u32 list vaddr, u32 count) -> u16 card ids. The game keeps three identical copies (binary notes
section 7): BOOT vaddr 0x95628, rel_shop 0x1DDF8, rel_story 0x1CDE0. They must stay identical.
Patches: half price; every playable card obtainable (each missing card replaces a spare copy - an entry whose card also
sits in another list - in TARGET_PACKS, rarity tier 1 first, so no list changes size).
  python packs2.py      report: packs, missing cards and the planned swaps"""
import sys, os, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, prxlink
COPIES = [('BOOT', 0x95628), ('rel_shop', 0x1DDF8), ('rel_story', 0x1CDE0)]
NPACKS = 48
TARGET_PACKS = [15]          # pack 15: 354 entries, every one of them also in packs 9-14
NOT_PLAYABLE = {10, 11}      # TF2 kind: token, god card

def lists(buf, base, va):
    out = {}
    for i in range(NPACKS):
        ptr = struct.unpack_from('<I', buf, va + base + 12 * i + 8)[0]
        for k in range(4):
            out[(i, k)] = struct.unpack_from('<II', buf, ptr + base + 8 * k)
    return out

def contents(buf, base, va):
    L = lists(buf, base, va)
    return {key: list(struct.unpack_from(f'<{n}H', buf, lp + base)) if n else [] for key, (lp, n) in L.items()}, L

def plan_swaps(buf, base, va):
    """[(pack, tier, index, old card, new card)] computed on one copy (the same in every copy)."""
    C = cards.load()
    prop = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
    kind = {struct.unpack_from('<H', prop, i * 8)[0] & 0x1fff: struct.unpack_from('<I', prop, i * 8 + 4)[0] & 0xf
            for i in range(1, len(prop) // 8)}
    cont, L = contents(buf, base, va)
    phys = {}
    for key, (lp, n) in sorted(L.items()):
        if n: phys.setdefault(lp, key)
    where = collections.defaultdict(list)
    for lp, key in phys.items():
        for j, c in enumerate(cont[key]): where[c].append((key[0], key[1], j))
    missing = [c for c in sorted(C) if c not in where and kind.get(c) not in NOT_PLAYABLE]
    count = {c: len(v) for c, v in where.items()}
    spare = sorted((k, p, j, c) for c, locs in where.items() for (p, k, j) in locs if p in TARGET_PACKS and k >= 1)
    swaps, used = [], set()
    for m in missing:
        pick = next(((k, p, j, c) for (k, p, j, c) in spare if (p, k, j) not in used and count[c] > 1), None)
        if not pick: raise SystemExit(f'no spare entry left for {C[m]}')
        k, p, j, c = pick; used.add((p, k, j)); count[c] -= 1
        swaps.append((p, k, j, c, m))
    return swaps, missing

def apply(buf, name, swaps, half_price):
    """Patch the copy of the table in this file (bytes in, bytes out)."""
    b = bytearray(buf); base = prxlink.seg_off(buf)
    for f, va in COPIES:
        if f != name: continue
        _, L = contents(b, base, va)
        for (p, k, j, old, new) in swaps:
            lp, n = L[(p, k)]
            o = lp + base + 2 * j
            assert struct.unpack_from('<H', b, o)[0] == old, f'{name}: pack {p} tier {k} entry {j} is not card {old}'
            struct.pack_into('<H', b, o, new)
        if half_price:
            for i in range(NPACKS):
                if struct.unpack_from('<H', b, va + base + 12 * i + 6)[0] == 4: continue   # type 4 (25, 44, 45: special packs; 45 reads 573) left alone
                o = va + base + 12 * i + 4
                struct.pack_into('<H', b, o, struct.unpack_from('<H', b, o)[0] // 2)
    return bytes(b)

if __name__ == '__main__':
    import re2
    sys.stdout.reconfigure(encoding='utf-8')
    C = cards.load()
    d, base = re2.load('BOOT')
    cont, L = contents(d, base, 0x95628)
    for i in range(NPACKS):
        a, price, typ, ptr = struct.unpack_from('<IHHI', d, 0x95628 + base + 12 * i)
        print(f'pack {i:2d} price {price:4d} type {typ} tiers {[L[(i, k)][1] for k in range(4)]}')
    # all copies identical?
    for f, va in COPIES[1:]:
        m, mb = re2.load(f)
        c2, _ = contents(m, mb, va)
        print(f, 'same contents' if c2 == cont else 'DIFFERENT')
    swaps, missing = plan_swaps(d, base, 0x95628)
    for p, k, j, old, new in swaps: print(f'pack {p:2d} tier {k} #{j:3d}: {C[old]}  ->  {C[new]}')
    print(len(missing), 'cards added')
