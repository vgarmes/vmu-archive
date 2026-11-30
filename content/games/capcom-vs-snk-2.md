# Capcom vs. SNK 2

Scripts: `tools/disc-extraction/cvs2/`.

Dump: Redump `Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan)` (`.cue`
and three `.bin` tracks; T-1249M V1.001, 2001-07-31). The Dreamcast version
came out in Japan alone, so its pieces are `ntsc-j`.

## What's on the disc

No file holds the VMU art: `DPETC/VMS.DPS` and the `DPTEX/VMSPART*.PVR`
textures belong to the bundled Dream Passport browser. `1ST_READ.BIN` runs
from `0x8C010000` and carries [Capcom vs. SNK](capcom-vs-snk-millennium-fight-2000.md)'s
VMU code. Four screens sit back to back right after its byte buffer, 1 bit a
dot, high bit first, 1 = lit, stored as shown:

| Screen | Address      | Shown | Archive entry                                                                                 |
| ------ | ------------ | ----- | --------------------------------------------------------------------------------------------- |
| Logo   | `0x8C1C9E9C` | yes   | Title screen                                                                                  |
| ACCESS | `0x8C1C9F5C` | yes   | Access                                                                                        |
| OK!    | `0x8C1CA01C` | no    | Super Puzzle Fighter II X's [OK](super-puzzle-fighter-ii-x-for-matching-service.md), the same |
| ERROR! | `0x8C1CA0DC` | no    | Super Puzzle Fighter II X's Error, the same                                                   |

Every caller loads a screen's address into `r4` and calls `0x8C06E574`, which
spreads its bits into the buffer at `0x8C1C989C` (8 for a 1 bit, 0 for a 0
bit); `0x8C06E5BC` hands the buffer to the library's write for one VMU slot,
with a flag of 0 or 3 from a query of the device. The logo is loaded from four
places and ACCESS from two, all in the memory card code (`0x8C06CA6E`–
`0x8C06D278`). Nothing animates.

**OK! and ERROR! are never shown.** Nothing loads their addresses and no table
points at them, as in Super Puzzle Fighter II X, whose block of four screens
ends with the same two, pixel for pixel. They're archived there, marked
unused, and not again here.

The buffer isn't empty on the disc: its 1,536 bytes hold part of a face drawn
in lines, left over from the build. The game fills the buffer before every
send, so it's never shown, and it isn't kept.

## Save icons

The header builder (`0x8C06D3C0` on) takes a save type, 0–27, one for each
memory card name in the list at `0x8C1C842C`. By type it takes the VMU name
from the pointers at `0x8C1C8ACC`, the description from `0x8C1C8B3C`, the
palette from `0x8C1C97BC` and the frame from `0x8C1C982C`, 1 frame at
animation speed 5. The types share five icons:

| Types    | Memory card name                | VMU name           | Archive entry                       |
| -------- | ------------------------------- | ------------------ | ----------------------------------- |
| 0, 22–25 | `CVS.S2___SYS`                  | `CVS.S 2 ｼｽﾃﾑﾌｧｲﾙ` | System file (confirmed)             |
| 1        | `CAP_MM__.NET`                  | `CAP-MM__NETﾌｧｲﾙ`  | Capcom network file (from the disc) |
| 2–21     | `CVS.S2___RD0` to `_RD9`, twice | `CVS.S 2 REPLAY0`… | Replay file (confirmed)             |
| 26       | `CVS.S2___UPL`                  | `CVS.S 2 UPLOAD`   | UPLOAD file (from the disc)         |
| 27       | `CVS.S2___DNL`                  | `CVS.S 2 DNLOAD`   | DOWNLOAD file (from the disc)       |

- **Confirmed.** The System and Replay file icons already in the archive, read
  from dumped saves, are the game's own: the rebuilt headers' palettes and
  frames match them.
- **From the disc.** The script rebuilds the other three headers as the
  builder does, and they're imported with the disc as their source. The
  network file is Capcom's Multi Matching service (カプコン ﾏﾙﾁﾏｯﾁﾝｸﾞ
  ﾈｯﾄﾜｰｸﾌｧｲﾙ), not the first game's CAP-NET; UPLOAD and DOWNLOAD show a VMU
  under a red arrow pointing up and a yellow one pointing down.
