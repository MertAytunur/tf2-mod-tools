# Tag Force 2 (ULES00925, Europe v2.00) – binary notes

Reference for everything reverse-engineered so far. `CHANGELOG.md` says *when and why* something was found or changed;
this file says *what is where*. **Rule: every new finding goes in here in the same session it is made** (see `CLAUDE.md`).

Status words: **confirmed** = seen working in play by the owner or byte-verified; **read** = taken from disassembly,
not exercised; **guess** = inferred (often from TF3).

## 1. Conventions

| Thing | Value |
|---|---|
| Game | Yu-Gi-Oh! GX Tag Force 2, Europe v2.00 (En/Fr/De/Es/It), ULES00925 |
| Main executable | `PSP_GAME/SYSDIR/BOOT.BIN`: plain ELF, 1,195,428 bytes (LBA 54480). `EBOOT.BIN` (LBA 112, 1,195,776 bytes) is the encrypted copy the game boots |
| Build | writes the plain `BOOT.BIN` over `EBOOT.BIN` (zero padded, directory size = ELF size) and into `BOOT.BIN`, as TF3 (boot not yet tested) |
| Addresses | vaddr = file offset − 0x54 (one program header, as TF3) – guess, to confirm |
| Modules | `USRDIR/gmodule/rel_*.prx` (29), same set as TF3 plus the minigames |
| Archives | EHP (`tools/ehp.py`, same format; round trip byte-identical for the deck archive) |
| Save folder | `Documents/PPSSPP/PSP/SAVEDATA/ULES009250001/` |

## 2. Memory limits

- Not measured. Assume TF3's lesson: RAM-resident files (story script) must not grow untested.

## 3. Save data and player state

- Save base: BOOT 0x3EB54 (leaf, v0/v1 only). **DP** s32 at base + 0x11940, lifetime DP at + 0x11944 (read).
- 0x601FC `addDP(delta)`: clamps to 0..999,999,999, positive deltas also go to the lifetime total (read). Module callers
  (stub jal sites): `rel_duel_mgr` 0x8960 (duel reward), `rel_shop` 0x11778 (purchase), `rel_field` 0x1A4/0x16C88,
  minigames (blackjack, connection, dodge, quiz, reversi, underground), `rel_title`, `rel_umd_replace`, `rel_usb_connect`.
- **Unlock byte** at base + 0x20000 − 16783 (read; same bits as TF3): bit 0 = one forbidden card allowed (setter
  0x60F6C, getter 0x60FB0 – callers `rel_deck` 0x30F0/0x70A8/0x7418, `rel_decktutorial`, `rel_limitlist` 0x31A0,
  BOOT 0x677A0, `rel_story` 0xE0C), bit 1 setter 0x60FDC, bit 2 0x61050, bit 4 = a story finished (setter 0x61138,
  getter 0x6117C). The byte before it (−16784) has its own getters (0x60C14 bit 0, 0x60F3C bit 7).
- `rel_story` 0xD7C (story cleared): counts finished stories over 130 characters, s1 = 0x20B0's count; sets bit 4 when
  at least one; sets bit 0 only if `slti v0, s1, 6` at 0xE1C fails. Mod (test): 6 → 1, and the getter 0x60FB0
  returns `(byte & 0x11) != 0` (same patch as TF3).

## 4. NPC decks and characters

- **Deck archive** (confirmed by export + identical rebuild): EHP at BOOT file 0xC37E4, 144,528 bytes, 438 entries:
  `RCP000.ydc`–`RCP431.ydc` and `recipe_name_{e,f,g,i,j,s}.bin`. No spare bytes. `recipe_name_j.bin` is 9.6 KB and can
  be blanked (the European release has no Japanese); the build does so when the decks need the room (since 2026-12-13, test ISO; untested in play).
- `.ydc` as TF3: 8-byte header, then u16 count + u16 ids for main, extra, side.
- Deck 000 "Starting Deck" (40/4/15); 001 Elemental Hero (Jaden) has **19** extra-deck cards: TF2 has no 15-card limit
  on the Fusion deck (read: from the game's own data).
- Other EHPs in BOOT: 0xA04D4 icons, 0xB99C4 loading, 0xE6C74 `sysmsg_*`, 0xEA3F4 `chr_name_*`, 0xF8824 `pack_name_str_*`.

## 5. Cards

- `duelsys/cardinfo_eng.ehp`: `CARD_Prop.bin` (2,925 × 8 bytes), `CARD_Indx_E`, `CARD_Name_E`, `CARD_Desc_E` +
  `CARD_Huff_E` + `DICT_E` (effect text, same coding as TF3), `CARD_Pass.bin` (u32 passcode per card), `CARD_IntID`.
- **CARD_Prop layout differs from TF3/TF5** (confirmed on known cards): first u32: id bits 0–12, ATK/10 bits 13–21,
  DEF/10 bits 22–30. Second u32: kind bits 0–3, attribute 4–7, level 8–11, spell/trap subtype 12–14, race 15–19.
  - kind: 0 Normal, 1 Effect, 2 Fusion, 3 Fusion (effect), 4 Ritual, 5 Ritual (effect), 6 Toon, 7 Spirit, 8 Union,
    9 Gemini, 10 Token, 11 God, 13 Spell, 14 Trap.
  - attribute: 1 LIGHT, 2 DARK, 3 WATER, 4 FIRE, 5 EARTH, 6 WIND, 8 Spell, 9 Trap.
  - race: TF3/TF5 numbering (1 Dragon, 2 Zombie, 7 Machine, 15 Warrior, 17 Fairy, 18 Spellcaster, …).
  - subtype: spells 0 Normal, 2 Field, 3 Equip, 4 Continuous, 5 Quick-Play, 6 Ritual; traps 0 Normal, 1 Counter,
    4 Continuous (bit 15 is set for traps, so the stored nibble is 8/9/12).
- Card ids 3720–7351 (2,924 cards). Artwork: `card/card8_a.cip` (`tools/extract_art.py`, all 2,924 found).

## 6. Forbidden / Limited lists

- **Built-in list**: BOOT file 0x70BE0, 104 × (u16 card id, u16 limit): 38 forbidden, 55 limited, 11 semi
  (`tools/banlist_ids.json`). Its in-game name and date: not checked.
- **Download lists** `YGTFnnn.YGL`: file-name strings at BOOT file 0x92028 (`YuGiTF2`, `YGTF`, `.YGL`, `.YGR`, `.YGC`).
  Same format as TF3 (header check 18004 at 0x558D8, payload check 22599 at 0x55948, LCG 0x41C64E6D/12345 at 0x55A80);
  the final file checksum is seeded with **22320** (0x5587C; TF3 14160, TF5 885). `tools/ygl.py`; the September 2007
  list is installed as `YGTF000.YGL` (2026-12-13) – not yet seen in game.

## 7. Packs and shop

- **Pack table** (read; same layout as TF3): 48 packs × 12 bytes (`u32 a` = cards per pack << 2 | state, u16 price,
  u16 type, u32 ptr → 4 rarity tiers of (u32 list vaddr, u32 count) → u16 card ids). Three identical copies: BOOT
  vaddr 0x95628 (file 0x9567C), `rel_shop` vaddr 0x1DDF8, `rel_story` vaddr 0x1CDE0. `tools/packs2.py`.
  - Pack 15 (195/70/53/36) holds only cards that are also in packs 9–14; pack 47 (1750/476/379/263, 300 DP) is a
    near-complete pool; type-4 packs 25 (one tier of 362), 44, 45 (price field reads 573) are special.
  - 18 playable cards are in no pack (Raigeki, Pot of Greed, Monster Reborn, Il Blud, …). Mod (test): they replace
    entries of pack 15 tier 1.
- `rel_shop` 0xA4D0: copies each pack's saved 2-bit state into the table (getter stub 0x18544, setter 0x1853C), loop of
  48; identical to TF3 0xA564. Mod (test): 0xA508–0xA51C → state != 0 means on sale.
- `rel_shop` 0xB14C: the unlock rules (many `setState(pack, 2)` calls, several gated on counts < 500); packs 41/42
  alternate on save bit 0 of byte 0x679B80 (0xBF0C–0xBF6C). Purchase `addDP(-price)` at 0x11778.
- Pack names: BOOT 0xF8824 `pack_name_str_*` (format differs from the deck-name tables; not decoded).

## 8. Story script

- `script/story_scr_b.ehp` (208 KB) + text `story_scr_{e,f,g,i,s}.ehp` – format presumably TF3's (not checked).

## 9. Duel result and DP reward

- `rel_duel_mgr` 0x87FC–0x8960 builds the reward in s4 (sum of four categories s5, minus percentages, as TF3) and calls
  addDP once (`jal` stub 0x17CB8 at 0x8960) with a0 set in two places: `move a0, s4` at 0x895C and in the delay slot
  0x88CC of `beql at, zero, 0x8960` at 0x88C8 – the usual path (confirmed: patching only 0x895C did nothing in play).
  Mod: both → `sll a0, s4, 1`. The result screen shows the undoubled figure.

## 9b. Tag duels: who is human (found at run time, 2026-12-13)

- Found with PPSSPP's remote debugger (`tools/ppdbg.py`) in a tag duel: memory snapshots on the partner's turn and the
  owner's turn (`research/runtime/`, not committed). Module bases in that duel: `modduel_eng` 0x09DE8F00,
  `modduel_draw` 0x0997F000, `modduel_mgr` 0x08E62A00, `modfield` 0x09090200, BOOT 0x08804000.
- **`rel_duel_eng` vaddr 0x161DC0 = u32 controller type per side** `[side & 1]` (238 references; read as
  `array[side & 1] == 1` → CPU): 0 human, 1 CPU, 2 another mode (set from `rel_duel_mgr` 0x10B8–0x1134 and
  0x10434–0x1048C through the exported setter 0x133080 `(side, value)`). Seen: partner's turn [1, 1], owner's turn
  [0, 1] (read; same idea as TF5's 0x326848).
- 0x15F7A8 / 0x15F7AC hold the current player number (0 owner, 1 partner in that duel), not a CPU flag.
- The existing TF2 code "Win run out of deck cards" (0x09F46E1C = duel_eng vaddr 0x15DF1C) assumes the same base.
- **Cheat "Control Tag Partner (TF2 mod)"** (`cheats/ULES00925_tf2mod.ini`, appended off to PPSSPP's
  `PSP/Cheats/ULES00925.ini`): guard `0xC171BF94 0xAC650000` (duel_eng 0x133094 `sw a1, 0(v1)`, not relocated) then a
  32-bit write of 0 to 0x09F4ACC0 (side 0). **Confirmed in play** (owner, 2026-12-13: "it works i can control my partner").
- TF3's code "Control NPC Partner in Duel" is an 8-bit write of 0 to 0x09E02998; TF3's engine base was not worked out.

## 10. Open questions

- Does the plain BOOT.BIN written over EBOOT.BIN boot? (first ISO test)
- Is the YGL download list accepted (seed 22320)?
- What the starting collection is (deck 000 only?).
- Five QoL patches: owner approved them for stable on 2026-12-13 ("look good"); keep an eye on each in play.
- Which packs are UMD-recognition / special (25, 43-45)?
