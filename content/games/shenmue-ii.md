# Shenmue II

Scripts: `tools/disc-extraction/shenmue2/`.

Dumps: `Shenmue II v1.003 (2001)(Sega)(JP)(Disc 1 of 4)[!][3MM1]` (`.gdi`) and
Redump `Shenmue II (Europe) (En,Fr,De,Es) (Disc 1)` (`.cue` and six `.bin`
tracks; MK-51184-50 V1.001, 2001-10-24). The VMU art is on disc 1. The two
releases share the logo, PK and the battle screens; their memory card messages
differ, so the Japanese disc's (in Japanese and English) are `ntsc-j` and the
European disc's (in English, French, German and Spanish) are `pal`.

The first game stores its art the same way, under the same names, and twelve of
the screens are pixel for pixel the same; see [Shenmue](shenmue.md).
[Yu Suzuki Game Works Vol. 1](yu-suzuki-game-works-vol-1.md) carries another
version of the same pack.

## What's on the disc

The `/SPRITE/VM_*.GZ` files are not VMU art: they're 512×512 colour textures.
The European disc has a copy of them for each language (`/FRENCH`, `/GERMAN`,
`/SPANISH`).

The VMU art is one `IWAD` chunk inside `/MISC/COLD.BIN`, a pack the game loads at
boot. It was found from the code: the Japanese `1ST_READ.BIN` (loaded at
`0x8C010000`) allocates a buffer tagged `'LCDM'` at `0x8C0C2460` and looks
entries up in it by name (`0x8C0C2420`) from a list at `0x8C22EF68`. Searching
the disc for those names led to `COLD.BIN`. The format is in `vmu.py`: a
directory of 8-character names, and each entry is a width byte, a height byte
and upright rows, high bit first, 1 = lit.

Each disc's pack has 46 entries: 17 whole 48×32 screens, all of them in that
disc's lookup list (the European one is at `0x8C22BAD0`), and 29 sprites the
game draws onto a screen at run time, the same on both discs, so not imported:

- `BT_L0`–`BT_L9` (9×22) and `BT_S0`–`BT_S9` (5×10): digits for the BT_COUNT
  counter, looked up as `BT_L?` and `BT_S?`
- `WAZA_*` (10×14): the QTE buttons A, B, X, Y, L, R, the d-pad and arrows

On both discs:

| Entry      | Shows                          | Archive title |
| ---------- | ------------------------------ | ------------- |
| `SHENMUE`  | Shenmue II logo                | Title screen  |
| `PK`       | ←P K                           | PK            |
| `BT_START` | Battle START!                  | Battle start  |
| `BT_COUNT` | Defeated (digits drawn on top) | Defeated      |
| `BT_END`   | All Defeated! Congrats!        | All defeated  |

On the Japanese disc alone, in Japanese and English:

| Entry                | Shows                                                  | Archive title     |
| -------------------- | ------------------------------------------------------ | ----------------- |
| `LOAD_JP`, `LOAD_US` | ロードちゅうです / Now Loading, Don't Pull VM Out.     | Loading           |
| `SAVE_JP`, `SAVE_US` | セーブちゅうです / Now Saving, Don't Pull VM Out.      | Saving            |
| `OK_JP`, `OK_US`     | セーブしゅうりょう! / OK!                              | Save complete, OK |
| `NG_JP`, `NG_US`     | セーブしっぱい! / NG!                                  | Save failed, NG   |
| `RSM_JP`, `RSM_US`   | じゅんびちゅうです / Please Wait, Don't Remove the VMU | Please wait       |
| `RSM_OK`, `RSM_NG`   | しゅうりょう! / しっぱい!                              | Complete, Failed  |

On the European disc alone, in English, French, German and Spanish (`_E`,
`_F`, `_G`, `_S`); it has no loading or please-wait screens:

| Entry    | Shows                                                                     | Archive title             |
| -------- | ------------------------------------------------------------------------- | ------------------------- |
| `SAVE_*` | Now Saving, Don't Remove the VM / Sauvegarde… / Speicherung… / Guardando… | Saving (and the language) |
| `OK_*`   | Complete / Terminé / Vollendet / Completado                               | Save complete (…)         |
| `NG_*`   | Failed! / Echec. / Erfolglos! / ¡Error!                                   | Save failed (…)           |

Nothing here animates by itself; whether the game cycles any of these screens
wasn't traced.
