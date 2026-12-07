# Gunbird 2

Scripts: `tools/disc-extraction/gunbird-2/`.

Dump: Redump `Gunbird 2 (Europe)` (`.cue` and three `.bin` tracks;
T-7018D-50 V1.000, 2000-11-22). Nothing here is marked as one region's: the
Japanese disc wasn't checked.

## What's on the disc

No file holds the VMU art. `1ST_READ.BIN` links Sega's `pdLcd` (version 1.04)
and loads at `0x8C010000`. Four screens sit back to back at `0x8C07E098`, a
byte a dot, `0x0F` lit and 0 not, stored as shown:

| Number | Address      | Shows                                                        | Archive entry  |
| ------ | ------------ | ------------------------------------------------------------ | -------------- |
| 0      | `0x8C07E098` | GUNBIRD on a banner across a big 2, outlined on a lit screen | Gunbird 2 logo |
| 1      | `0x8C07E698` | OK, dark on a clear screen                                   | OK             |
| 2      | `0x8C07EC98` | NG, dark on a clear screen                                   | NG             |
| 3      | `0x8C07F298` | nothing                                                      | not kept       |

The other files with code-like names (`MAIN.OSB`, the `P*.OSB`, `RESOURCE.BIN`,
`MAIGO.BIN`, `SG_DPLDR.BIN`) hold no VMU screen.

## How the screens are shown

The memory card routine, `0x8C025BA6`, which the game's loops call from twelve
places, copies all four screens onto its stack (the only place the program
loads their address) and, at `0x8C026242`, sends one to VMU 1 through the
library's write (`0x8C09171C`, loaded nowhere else) with a flag of 3. Which
one is a byte at `0x8C26C83C`, and a state byte at `0x8C169B13` decides when:

- **0**: send the screen. If it's the logo, go to 1; anything else, go to 2.
- **1**: the logo is up; send nothing.
- **2**: OK or NG is up. Count a byte at `0x8C26C83D` down once a pass, then
  go back to 0 with the logo.

When the device in that slot doesn't report as ready (bit 2 of its status
clear), the routine goes back to 0 with the logo, so the logo is sent again
when a VMU returns.

The save (`0x8C0293C8`) sets OK when it goes through (`0x8C0297EA`), and the
load (`0x8C029840`) when it does (`0x8C0299C0`). Both call an error handler,
`0x8C028C60`, ten times between them, which sets NG, unless the card the
error came from was taken out, when it goes straight back to the logo. Each
OK or NG is held for 60 passes, a second if the routine runs once a frame
(not traced). Nothing animates.

**The fourth screen is never shown.** It's blank, and no code sets the number
to 3; the program only stores 0, 1 and 2 there.

## Save icons

The game keeps one save, `GB_2_EUR_DAT` (`0x8C07F8C8`). Its header is built
at `0x8C029596`: the VMU name MAIN_BACKUP_DATA (`0x8C07F8D8`) and the
description GUNBIRD2/MAIN (`0x8C07F8EC`), or Score Data and Ｓｃｏｒｅ　Ｄａｔａ
(`0x8C07F910`, `0x8C07F924`) when a flag at `0x8C1A0DC0` is set (what sets it
wasn't traced), and 3 frames at speed 4, the palette at `0x8C0892E8` and the
frames from `0x8C089308`. That's the Main backup icon already in the archive,
byte for byte, all three frames. It was read from a dumped save named
`GUNBIRD2_DAT`, not the name this disc writes, so it most likely came from
another release, with the same icon.
