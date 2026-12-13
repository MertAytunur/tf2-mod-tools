# tf2-mod-tools

Tools, deck lists and reverse-engineering notes for a personal mod of **Yu-Gi-Oh! GX Tag Force 2** (PSP, Europe v2.00,
ULES00925), played in PPSSPP. Sister projects: [tf3-mod-tools](https://github.com/MertAytunur/tf3-mod-tools), [tf5-mod-tools](https://github.com/MertAytunur/tf5-mod-tools),
[tf6-mod-tools](https://github.com/MertAytunur/tf6-mod-tools).

## Disclaimer

- This is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by or supported by Konami.
- Yu-Gi-Oh!, Tag Force and all related names, characters, card names, card text and story text are the property of
  Konami and the respective rights holders.
- **No game is included.** There is no ISO, no executable, no artwork and no audio in this repository. The tools work
  on a copy of the game that you must own and dump yourself.
- `tools/card_text.json`, `tools/banlist_ids.json` and the deck lists contain data decoded from the game. They are here
  only as reference data for the tools and remain the property of their owners. They will be removed on request from a
  rights holder.
- Everything else (scripts, notes) is provided as is, with no warranty. Patching a game can break saves; keep backups.

## Status

Early. Working so far: exporting the 432 NPC decks to text, a deck editor (`Deck Editor.bat`), and a build script that
packs edited decks back into the game. Planned, as in the TF3 mod: stronger NPC decks, every card obtainable from
packs, packs that stay on sale, more DP from duels, custom Forbidden/Limited lists, tournament rotation.

## Special thanks

- **[Format Library](https://formatlibrary.com)**, for its archive of Zombie format (September 2007) tournament decklists. The NPC decks
  that follow real Zombie-format archetypes are built from lists published there; all credit for those lists goes to Format
  Library and the players who built them.

## Setup

TF2's `BOOT.BIN` is a plain ELF, so no decryption step is needed:

1. List and extract the game files: `python tools\isols.py <iso> > filelist.txt`, then
   `python tools\isoextract.py <iso> filelist.txt extracted SYSDIR/BOOT.BIN PARAM.SFO /gmodule/ /script/ /shop/ /deck/ /duelsys/`
   (in Git Bash set `MSYS_NO_PATHCONV=1`).
2. `python tools\ehp.py unpack extracted/PSP_GAME/USRDIR/duelsys/cardinfo_eng.ehp extracted/unpacked/cardinfo_eng`.
3. `python tools\export_decks.py`, then `Deck Editor.bat` or `python tools\build.py [--test]`.

## Layout

| Path | Contents |
|---|---|
| `tools/build.py` | Builds the modded ISOs from the original (`--test` for the test build) |
| `tools/deck_editor.py` | Local web UI for the NPC decks (`Deck Editor.bat`, http://127.0.0.1:8732) |
| `tools/` | EHP archives, deck format, card data and text, card pictures, MIPS disassembler, module imports, ISO patching |
| `decks/`, `decks_original/` | Editable NPC decks and the game's originals, as text |
| `research/binary_notes.md` | What is where in the game's code and data |
| `CHANGELOG.md` | Every change and finding, newest first |

The build expects the original ISO in `D:\PSP\` (path in `tools/build.py`).
