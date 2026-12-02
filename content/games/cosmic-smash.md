# Cosmic Smash

Scripts: `tools/disc-extraction/cosmic-smash/`.

Dump: Redump `Cosmic Smash (Japan)` (`.cue` and three `.bin` tracks;
HDR-0176 V1.000, 2001-07-23). Nothing here is marked as one region's.

## What's on the disc

No file holds VMU art. `1ST_READ.BIN` links Sega's `pdLcd` (version 2.00) and
loads at `0x8C010000`; it holds the game's one VMU screen at `0x8C0C08D8`, a
byte a dot, 8 lit and 0 not, stored as shown: the game's C mark, outlined
twice, dark on a clear screen. It's the Cosmic Smash logo entry.

`APP.NIB`, a second program with many of the same strings, refers to none of
the VMU code below. The other `.NIB` files are textures (`CONT.NIB`,
`MEM.NIB`, the `TITLE_` files), polygons, sprites and sound (`COSMIC.NIB`).

## How the screen is shown

`0x8C03BD36` asks whether a VMU is in the first slot of port A. The first time
one is, it sends the logo through the library's write in mode 3 (a dot where a
byte has bit 3, rows as stored) and sets a flag (`0x8C0C0F08`) so it isn't
sent again; the flag clears when the VMU is taken out, so plugging it back in
sends the logo again. The main loop calls it (through `0x8C03ABDA`) on every
pass, after the current state's handler, so the logo appears whatever the game
is doing. Nothing else in the program writes to the screen: the library's
other caller of the raw Maple write (`0x8C0973A4`) talks to the memory card.

## Save icons

The game keeps one save, `COSMIC_SMASH`: 180 bytes of scores. Its header is
filled at `0x8C03D668`: the VMU name COSMIC SMASH DAT (`0x8C0C0F64`), the
description COSMIC SMASH　スコアデータ, "score data" (`0x8C0C0F75`), a
palette at `0x8C0C0F90` and one frame from `0x8C0C0FB0`, at speed 1. The
frame is the same C mark, light grey on black, using two of the palette's
colours; the other fourteen are left over and unused. No dumped save was at
hand, so the Score data icon was read from the disc, its header rebuilt the
way the game builds it.
