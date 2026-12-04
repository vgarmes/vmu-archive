# F355 Challenge

Scripts: `tools/disc-extraction/f355-challenge/`.

Dump: Redump `F355 Challenge (Japan)` (`.cue` and three `.bin` tracks;
HDR-0100 V1.003, 2000-07-13). Nothing here is marked as one region's: none of
it has Japanese text, and the other releases' discs weren't checked.

## What's on the disc

No file holds VMU art. `SPRITE.AFS`'s `vms_sprdata.bin`, named for the memory
card, is colour textures for the memory card menus on the TV, and the `DP`
folders are the Dream Passport browser the disc carries. `1ST_READ.BIN` links
Sega's `pdLcd` (version 1.04, built 2000-05-23) and is laid out for
`0x0C010000`, another window onto the memory `0x8C010000` names: its pointers
use that base. It holds the game's one VMU screen at `0x0C17033C`, 192 bytes,
a bit a dot, stored as shown: F355 over a script "challenge", between solid
bars at the top and bottom. It's the F355 Challenge logo entry.

## How the screen is shown

`0x0C08E6A0` copies the logo into a buffer turned 180° (byte 191 − i, its
bits reversed, to byte i), the way the LCD takes it, and hands it to the
library's raw send, which takes 192 bytes as they are. The library's other
write, which turns a screen by a direction flag, is never called.

Its one caller is the game's memory card callback (`0x0C08E7C0`), which the
backup library calls with a port, an event (1 to 18) and a result; it sends the
logo on event 18 and no other. The game starts the library (`0x0C08EA9E`) in
mode 0, and in that mode the library's poll (`0x0C0EBC20`) starts operation 18
for each card it finds (in any other mode, operation 1). So every VMU gets the
logo once the library has found it, and it stays: nothing animates, and
nothing else writes to the screen. The program's other raw Maple writes go to
the vibration pack and to the memory card's storage.

## Save icons

The game keeps a save for each course, `F355DATA.MTG` to `F355DATA.FIO`, a
player save (`F355DATA.PLY`) and a system save (`F355DATA.SYS`). Each one's
header is a 96-byte record from `0x0C18B478`: the VMU name, the description
(F355 Challenge MOTEGI Data and so on), and one frame at speed 30. The save
code (`0x0C08EEFC`) sets its palette and frame from two tables, `0x0C1733E4`
and `0x0C17341C`, by the same number. Each icon is a 32-byte palette and a
512-byte frame, back to back from `0x0C171844`: every course's is a map of
its track on yellow, and the player and system saves' are PLY and SYS over a
red car.

| Record | File           | Icon                          |
| ------ | -------------- | ----------------------------- |
| 0      | `F355DATA.MTG` | Motegi data                   |
| 1      | `F355DATA.SZS` | Suzuka Short data             |
| 2      | `F355DATA.MNZ` | Monza data                    |
| 3      | `F355DATA.SGO` | Sugo data                     |
| 4      | `F355DATA.SZK` | Suzuka data                   |
| 5      | `F355DATA.LNG` | Long Beach data (dumped save) |
| 6      | `F355DATA.MRN` | none: Motegi's, see below     |
| 7      | `F355DATA.ATL` | Atlanta data                  |
| 8      | `F355DATA.NUR` | Nürburgring data              |
| 9      | `F355DATA.LAG` | Laguna Seca data              |
| 10     | `F355DATA.SEP` | Sepang data (dumped save)     |
| 11     | `F355DATA.FIO` | Fiorano data                  |
| 12     | `F355DATA.PLY` | Player data (dumped save)     |
| 13     | `F355DATA.SYS` | System data (dumped save)     |

Record 6 has no description and points at Motegi's icon, so it adds nothing.
Nine of the course icons weren't in the archive; they were read from the
disc, their headers rebuilt the way the game builds them. Their VMU name is
the record's template, `9'99"999T:AT:RD2`, which the game fills in when it
saves: a dumped Sepang save reads `2'32"835F:AT:---`.

The disc confirms the four icons read from dumped saves: their palettes and
frames are the program's, byte for byte. The dumped Sepang save's description
is in capitals, F355 CHALLENGE SEPANG DATA, where this program writes F355
Challenge SEPANG Data, so another release's program wrote that save; its icon
is the same.
