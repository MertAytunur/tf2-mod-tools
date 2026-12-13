# Tag Force 2 mod – changelog

All changes to the mod (tools, decks, game files) are recorded here, newest first.
The original ISO is never modified.

## 2026-12-13

### Cheat: control the tag partner
- Owner: "can you create the control partner npc cheat as well" (TF5 has one); "i have the cheat for tf3" (its address
  does not carry over). No published TF2 code found.
- Found in a live tag duel with PPSSPP's debugger: the duel engine's per-side controller array (binary notes 9b).
  Cheat "Control Tag Partner (TF2 mod)" in `cheats/ULES00925_tf2mod.ini`, appended (off) to PPSSPP's
  `PSP/Cheats/ULES00925.ini` (backup in `research/runtime/`). Tested: owner, "it works i can control my partner".

### Fix: double DP (both ISOs rebuilt)
- Owner: "double dp is not working". Only one of the two places that hand the duel reward to addDP was patched:
  `rel_duel_mgr` 0x88C8 is `beql at, zero, 0x8960` and its delay slot 0x88CC carries its own `move a0, s4`, so the
  usual path jumps over the patched 0x895C (TF3 had the same pair). 0x88CC is now `sll a0, s4, 1` too.
  The result screen still shows the undoubled figure; the DP total is what changes. Not yet re-tested.

### Promoted to stable: QoL patches and the new NPC decks
- Owner: "yes look good we can move to stable" (after the test ISO with the new decks and the five patches).
- `dp_x2`, `packs_on_sale`, `half_price`, `all_cards`, `forbidden_one` moved from `TEST_FEATURES` to `STABLE_FEATURES`;
  `TF2_mod_stable.iso` rebuilt with the 431 new decks (deck archive 139,024 / 144,528 bytes, `recipe_name_j.bin` blanked).
  Both ISOs are now the same apart from the icon.

### Test ISO: every NPC deck a Zombie / Trooper / Demise tournament list, plus forbidden cards
- Owner: "yes then we need to one forbidden cards per deck"; on Metamorphosis: "the ai wont able to metamorphosis well
  lets remove those".
- `tools/fetch_formatlibrary.py`: 264 lists (64 Zombie, 158 Trooper, 42 Demise; OTK skipped); TF2 has every card.
- `tools/assign_all.py --apply`: all 431 NPC decks (not 000) get a list - own theme when the cards match (42 decks),
  otherwise spread over 26 archetypes by list count; 252 different lists; side decks dropped; lists as played (not made
  legal). Detail: `changes/2026-12-13_zombie_all.md`. Each deck file names its source list.
- `tools/add_forbidden.py --apply` (ported from TF5, same exclusions as there): the 114 Zombie-list decks get one
  September 2007 forbidden card each (Graceful Charity 15, Pot of Greed 13, Ring of Destruction 11, ...). The 317
  Trooper/Demise decks already hold 1-5 (Snatch Steal, Ring of Destruction, Confiscation) and keep them as played.
  `changes/2026-12-13_forbidden_pass.md`.
- `tools/remove_card.py "Metamorphosis" --apply`: removed from the 69 decks that had it; each copy replaced by one more
  copy of the deck's most-played unlimited card. `changes/2026-12-13_removed_Metamorphosis.md`.
- Test ISO rebuilt: 431 decks changed, deck archive 139,024 / 144,528 bytes. To fit, the build blanked
  `recipe_name_j.bin` (Japanese deck names; TF3/TF5 do the same, untested in TF2). Not tested in play.

### Test ISO: TF3 quality-of-life patches ported (promoted to stable, see above)
- Owner: "did you do the edits to shop unvailible cards etc. meanwhile do those" / "same as tf3".
- In `TF2_mod_test.iso` only (`TEST_FEATURES`), none tested in play yet:
  - `dp_x2`: duel DP reward doubled (`rel_duel_mgr` 0x895C).
  - `packs_on_sale`: a pack once unlocked stays on sale (`rel_shop` 0xA508, the same code as TF3).
  - `half_price`: pack prices halved (all three copies of the pack table; the special type-4 packs 25/44/45 left alone).
  - `all_cards`: the 18 playable cards that were in no pack (Raigeki, Pot of Greed, Monster Reborn, Il Blud, Phantom
    Dragonray Bronto, Thousand-Eyes Jellyfish, ...) replace duplicate entries in pack 15 (whose cards are all also in
    packs 9-14), rarity tier 1. `tools/packs2.py`.
  - `forbidden_one`: one forbidden card allowed in your deck after one finished story (was six), also for saves that
    already finished one (`rel_story` 0xE1C, BOOT getter 0x60FB0).
- Custom list: `custom_banlist.txt` (September 2007) installed as `YGTF000.YGL` in the TF2 save folder; not yet seen in game.
- NPC decks: lists from Demise (March 2007) and Trooper (June 2007) are being added to the Zombie ones (owner: "you can
  pull from demise and trooper format as well", "dont make them legal its ok": used as played). Not assigned yet.

### Project set up
- Owner: "lets start tag force 2 the same way we did to tag force three and five the format we are gonna do for tag
  force 2 is called zombie september 2007".
- Game: `Yu-Gi-Oh! GX - Tag Force 2 (Europe) (En,Fr,De,Es,It) (v2.00).iso` (ULES00925). Same layout as TF3: plain
  `BOOT.BIN`, `gmodule/rel_*.prx`, EHP archives.
- Tools ported from TF3/TF5: ISO list/extract/patch, EHP, deck export/build, deck editor (port 8732), card text, card
  art, `.ydk` import, download lists (`ygl.py`), recolored icons.
- TF2 differences found: `CARD_Prop` bit layout (13-bit card ids, different type fields), no 15-card extra-deck limit,
  deck archive at BOOT 0xC37E4 (432 decks), built-in list at BOOT 0x70BE0, download-list checksum seed 22320. See the
  binary notes.
- Exported the 432 NPC decks to `decks/`; an unchanged build reproduces `BOOT.BIN` byte for byte.
- Built `TF2_mod_stable.iso` and `TF2_mod_test.iso` (no changes yet apart from the icons and the plain BOOT.BIN written
  over EBOOT.BIN). Not yet booted.
- Format Library: Zombie format (September 2007 list) – 64 public decklists downloaded (OTK skipped), all their cards
  exist in TF2 (one alternate-art passcode: Premature Burial 70828913 -> 70828912). `custom_banlist.txt` = September
  2007 list (`tools/zombie_banlist.py`), not yet installed in the save.
