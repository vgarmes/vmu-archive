# Hanagumi Taisen Columns 2

Scripts: `tools/disc-extraction/hanagumi-columns-2/`.

Dump: Redump `Sakura Taisen - Hanagumi Taisen Columns 2 (Japan)` (`.cue` and
three `.bin` tracks). The game came out in Japan alone, so everything from it
is `ntsc-j`.

## What's on the disc

The VMU art is in five files inside `SYSCG.RQL`, one of the game's archives
(Tenky's format: a count and a copyright, 32-byte entries of name, first
sector and length in 2048-byte sectors, the data after them). `1ST_READ.BIN`
names them at `0x8C193820`, after the archive's name, and the VMU code at
`0x8C034908` loads them one by one:

| Layer | File           | Screens | Archive entries                                          |
| ----- | -------------- | ------- | -------------------------------------------------------- |
| 0     | `LOGO.VMD`     | 1       | Logo                                                     |
| 1     | `HANABIRA.VMD` | 6       | Falling petals                                           |
| 2     | `FACE.VMD`     | 12      | Sakura … Kaede                                           |
| 3     | `GAMEMESS.VMD` | 5       | Win, Lose, Success, Failure, Game over                   |
| 4     | `SAVEINFO.VMD` | 6       | Saving, Saved, Save failed, Loading, Loaded, Load failed |

Each `.VMD` starts `TEND`, then the payload's size, then two words. From
`0x20` comes a 192-byte block holding the screen count (the rest zero), then
the screens, 192 bytes each: 1 bit a dot, the high bit leftmost, rows top
down, 1 lit. Nothing is compressed. The petals are drawn the other way round
from the rest: white petals on a lit screen.

The faces follow the cast as `COLUMNS.INI` lists it after its six magic types
(さくら, すみれ, マリア, カンナ, アイリス, 紅蘭, 織姫, レニ, 米田, 加山,
帝劇三人娘, かえで), and the art agrees: Sakura's bow, Maria's fringe, Iris's
bow, Kohran's glasses, the three heads of the Teigeki Sannin Musume. The names
come from that order and the art; the code that picks a face
(`0x8C019E38`, passing the number through) wasn't traced to the character
it's called for.

## How the screens are shown

The game keeps a 1536-byte buffer per VMU, a byte a dot (15 lit, 0 not), and
sends it with Sega's `pdLcd` 1.04 (its write, `0x8C1B920C`, is loaded only
by the game's send at `0x8C149CDA`). Each VMU has a record of five layers at
`0x8C302A9C` (52 bytes a VMU), a frame and a countdown each, set through
`0x8C034D84`. Every tick (`0x8C034E82`) counts each layer down: a layer whose
countdown runs out switches off (-1 never runs out), and the topmost layer
still on is the one drawn. Screens never overlap.

- **Logo**: set at start-up, never timed out, so it's what rests on the VMU.
- **Petals**: set at `0x8C084112` and `0x8C08413A` with frame 0 and a period
  of 8. Instead of switching off, layer 1 reloads its countdown and steps
  its frame modulo 6, so the six frames loop, each held 9 ticks: 150 ms at a
  tick a frame (60 Hz, assumed).
- **Faces** (`0x8C019E38`) and **messages** (`0x8C06CFD0`) stay until
  replaced.
- **Save and load**: the memory card code sets Loading (3) and Saving (0)
  before it starts, and Saved (1) for a time read from `0x8C192824`. The
  failure and Loaded screens are picked by register on the result paths, which
  weren't followed, so none is marked unused.

## Save icons

The save icons are `TEND` files in `SYSCG.RQL` too: the frame count at `0x60`,
the palette at `0x80`, the frames after it.

- `ICON00.VMA` is the system save's (named beside システムデータ and
  花組対戦コラムス２／システム in the program). It's the System file icon
  already in the archive, read from a dumped save: the disc confirms its
  palette and all three frames.
- `ICON01.VMA`, one frame, is named beside ハナコラ２パズル, the puzzle
  files the game's editor writes. It isn't in the archive yet: no dumped
  puzzle save to read its header from, and its name and description weren't
  traced in the program.

**Puzzle data** is a different icon: `DPWWW/HANA2PZL.VMS`, a puzzle file the
disc's web page (`DPWWW/INDEX.HTM`, for the Dreamcast's browser) carries,
named PUZZLE DATA, 花コラパズル:HANA2PZL_902. It's imported from that file.
