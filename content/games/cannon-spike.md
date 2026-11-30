# Cannon Spike

Scripts: `tools/disc-extraction/cannon-spike/`.

Dump: Redump `Cannon Spike (Europe)` (`.cue` and three `.bin` tracks;
T-46601D-05 V1.000, 2001-08-08). Nothing here is marked as one region's: the
Japanese and American discs weren't checked.

## What's on the disc

No file holds the VMU art; `RESOURCE_MEMCARD_MESSAGE.BIN` and its texture are
the memory card messages shown on the TV. `1ST_READ.BIN` links Sega's
`pdLcd` (version 1.04) and is laid out for `0x0C010000`, another window onto
the memory `0x8C010000` names: its pointers use that base. Four screens sit
back to back at `0x0C0A8A88`, right after the save icon, a byte a dot, 8 lit
and 0 not, stored as shown:

| Number | Address      | Shows                         | Archive entry           |
| ------ | ------------ | ----------------------------- | ----------------------- |
| 0      | `0x0C0A8A88` | GUN SPIKE beside a crosshair  | Gun Spike logo (unused) |
| 1      | `0x0C0A9088` | OK, dark on a lit screen      | OK                      |
| 2      | `0x0C0A9688` | NG, dark on a lit screen      | NG                      |
| 3      | `0x0C0A9C88` | CANNON SPIKE over a crosshair | Cannon Spike logo       |

## How the screens are shown

`0x0C03DD4C` takes a VMU slot and a screen number, points at the screen
(`0x0C0A8A88` plus the number times 1536, the only place the program loads
that address) and hands it to the library's write with a direction flag from
a query of the device. The program calls it 31 times, each with a number it
sets just before: 3 from boot (`0x0C01073E`) and the memory card code, 1 and 2
after a save or load, and one call (`0x0C03D8CA`) passes 2 or 3 by a flag.
Nothing animates.

**The Gun Spike logo is never shown.** No call passes 0. Gunspike is the game's
arcade name in Japan; the European program carries the logo but rests on the
Cannon Spike one. Whether a Japanese disc shows it wasn't checked.

## Save icons

The game keeps one save, `CANNONSP_001`. Its header is built at `0x0C03DA22`:
the VMU name MAIN DATA (`0x0C0939CC`), the description CANNONSPIKE / MAIN DATA
(`0x0C0939D8`), and 3 frames at speed 8, the palette at `0x0C0A8468` and the
frames from `0x0C0A8488`. It's the Main data icon already in the archive, read
from a dumped save, its first two frames the same; the disc confirms it.

**The memory card icon isn't the game's.** The archive's `ICONDATA_VMS`
icon, named Megaman X, turns up nowhere on the disc: none of its 225 files
holds its colour frame, its palette or its one-colour VMU icon (either way
round), and no file holds the name `ICONDATA` or Megaman X. A player or a tool
made it, so it's marked as not made by the game.
