# Tag Force 2 mod – project rules

Personal mod of Yu-Gi-Oh! GX Tag Force 2 (PSP, Europe v2.00, ULES00925) for PPSSPP.
The original ISO `D:\PSP\Yu-Gi-Oh! GX - Tag Force 2 (Europe) (En,Fr,De,Es,It) (v2.00).iso` is never modified.
Sister projects: `D:\PSP\TF3_mod` (closest engine: same file layout, plain `BOOT.BIN`), `D:\PSP\TF5_mod`,
`D:\PSP\TF6_mod`. Their `research/binary_notes.md` are the best guide to where things probably are here.
Format for the NPC decks: **Zombie (September 2007 list)**, decklists from Format Library.

1. **Changelog.** After every change to decks, tools or game files, add an entry to `CHANGELOG.md` (newest first, dated):
   what changed, why (quote the owner's request), and whether it was tested.
2. **Binary documentation.** Every finding about the game's code or data (addresses, structures, file formats, opcodes,
   limits, crash causes) is written into `research/binary_notes.md` in the same session, in the matching section, with
   its status (confirmed / read / guess). Update or delete entries that turn out to be wrong, and keep the
   "Open questions" list current. The changelog records when and why; the notes record what is where.
   Read `research/binary_notes.md` before starting any reverse-engineering or patching work.
   When a TF3/TF5/TF6 finding is carried over, re-check it in TF2 before marking it anything but "guess": addresses differ.
3. **Two ISOs.** `TF2_mod_stable.iso` (`python tools\build.py`, black-and-white icon) only gets changes the owner has
   confirmed in play. New or risky changes go to `TF2_mod_test.iso` (`--test`, purple/amber icon) first (`TEST_FEATURES`).
4. **Memory limit.** Anything that makes a RAM-resident game file bigger (story script above all) must be tested by the
   owner on a story-ending duel with a save before it goes to stable (lesson from TF3, binary notes section 2 there).
5. **Owner's decks.** Deck 000 (the starting deck) is the owner's; never auto-edit it.
6. **Git.** Commit only when asked, and push to `origin` (public: github.com/MertAytunur/tf2-mod-tools) after every commit. The repo is public: check new files for
   personal data before committing. No git identity is configured: use
   `-c user.name="TF2 mod" -c user.email="tf2mod@localhost"`.
7. **Ask the owner** about unknown cards, passcodes or in-game facts instead of guessing.
8. **Shell.** Use `python -I`. Give Python Windows paths (`D:/PSP/...`). Set `MSYS_NO_PATHCONV=1` when passing
   arguments that start with `/` in Git Bash. Never launch PPSSPP while the owner may be playing.
9. **Websites.** Check `robots.txt` before fetching from a new site. Do not scrape edisonformat.net (it blocks
   Anthropic's crawlers).
