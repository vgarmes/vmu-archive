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
Yu Suzuki Game Works Vol. 1 carries another version of the same pack, and the
save code; see [below](#yu-suzuki-game-works-vol-1).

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

## Yu Suzuki Game Works Vol. 1

Scripts: `tools/disc-extraction/game-works/`. Dump: Redump `Yu Suzuki Game
Works Vol. 1 (Japan)` (610-8099 V1.002, 2001-11-01), a Japanese compilation of
Hang-On, Space Harrier, Out Run, After Burner II and Power Drift sold with a
book. Its menu, `1ST_READ.BIN` (`YSC.BIN` is the same program without its first
64 KB), carries Shenmue II's VMU module and save code, and `/MISC/COLD.BIN` a
version of this pack. None of it is archived as a game of its own.

The pack has the Japanese disc's names, with the same 17 screens and 29
sprites. Fifteen of the screens are entries here, pixel for pixel: the
Japanese disc's 13, and the European disc's Save complete and Save failed in
English (as `OK_US` and `NG_US`). Two exist on this disc alone and aren't
archived: Now Loading and Now Saving, each over "Don't Remove the VMU". The
Japanese disc's say "Don't Pull VM Out." there, and the European Now Saving
says "VM" for "VMU".

At start-up `0x8C0C2660` loads every entry by name from the list at
`0x8C22C6B0`; `0x8C0C2F20` copies entry _n_ into the 48x32 buffer, which goes
out through `pdLcd`'s write (`0x8C1F1640`, version 1.04). Outside the module
the menu shows four of them: the logo, what it rests on (`0x8C15658A`,
`0x8C157F20`, `0x8C157F60`, `0x8C1B3ECA`), Now Saving (`0x8C157EC0`), then
Save complete (`0x8C157EEE`) or Save failed (`0x8C157F40`). The rest, Now
Loading among them, is carried but never shown.

The save code (`0x8C05A0E0`) builds a header with the VMU name SHENMUE2 and the
description シェンムー　２, and one of five icons, 3 frames at speed 10
(palettes at `0x8C221ECC`, frames at `0x8C221F6C`): the five save icons here,
pixel for pixel. The menu calls it for mode 3 (`0x8C1576C4`, `0x8C1576F0`),
which writes `SHENMUE2_SYS`, Shenmue II's system file, with icon 0. Why it
does wasn't traced, nor the mode of its third call (`0x8C15772E`).

Of the five games, Hang-On's `/HANGON/HANGON.EMU` (loaded at `0x0C400000`)
links `pdLcd` 1.03 with the rest of Sega's libraries, but no code in it sends a
screen. Out Run, After Burner II and Power Drift don't link it, and Space
Harrier's `/HARRIER/HARRIER.PKS` is packed and wasn't searched.
