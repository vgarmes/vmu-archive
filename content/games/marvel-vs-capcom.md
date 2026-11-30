# Marvel vs. Capcom

Scripts: `tools/disc-extraction/mvc/`.

Dumps: Redump `Marvel vs. Capcom - Clash of Super Heroes (Japan)` (T-1202M
V1.003, 1999-02-17) and `(Europe)` (T-7002D-50 V1.000, 1999-08-19), each a
`.cue` and three `.bin` tracks. The VMU art and the save icon are the same,
byte for byte, on both discs, so they get no region.

## What's on the disc

The boot file is `/0.BIN`, not `1ST_READ.BIN`; it loads at `0x8C010000`. No
file of its own holds VMU art, and the program carries no `pdLcd` version
string. The five screens sit back to back in `0.BIN` (Japan `0x8C267EF8`,
Europe `0x8C269E30`), found by searching for 1536-byte runs of `0x0F` and 0:
a byte a dot, `0x0F` lit and 0 not, stored bottom row first. Before them is the
save icon, and after them the save's file name, `MVLVSCAP_DAT`.

| Address (Japan) | Shows                            | Mode | Archive entry          |
| --------------- | -------------------------------- | ---- | ---------------------- |
| `0x8C267EF8`    | MARVEL VS CAPCOM, in a starburst | 2    | Marvel vs. Capcom logo |
| `0x8C2684F8`    | SAVING... between two lit bars   | 0    | Saving                 |
| `0x8C268AF8`    | LOADING...                       | 1    | Loading                |
| `0x8C2690F8`    | OK!!                             | 3    | OK                     |
| `0x8C2696F8`    | NG!!                             | 4    | NG                     |

The European program is the same code moved by 0x14E4 bytes here
(`0x8C05D69C` for Japan's `0x8C05C1B8`); the script finds each address there
by its bytes.

## How the screens are shown

`0x8C05C220` sends a screen to one of the eight VMU slots: it copies it into
a buffer (`0x8CCCBC68`) bottom row first, starting at its last row (`+1488`),
which turns it upright, and hands the buffer to the library's write with a
direction flag (0 or 3) from a query of the device. `0x8C05C1B8` picks the
screen by mode, as in the table; `0x8C05C1AC` sends the logo. The loop at
`0x8C05BFB8` sends the logo to each VMU as it's plugged in, so the logo is
what the VMU rests on. Nothing animates.

## Save icons

The game keeps one save, `MVLVSCAP_DAT`. `0x8C05CAC0` builds its header: the
VMU name MARVEL VS.CAPCOM (`0x8C1D8BA0`), the description in full-width
letters, ＭＡＲＶＥＬ　ＶＳ．ＣＡＰＣＯＭ (`0x8C1D8BB4`), 3 frames at speed 7,
the palette from `0x8C2678B8` (16 colours, a byte in each 16-bit word, so 64
bytes for 32) and the frames from `0x8C2678F8`, each stored bottom row first.
It's the save icon already in the archive, read from a dumped save; the disc
confirms it. That save's description is MARVEL VS.CAPCOM in plain letters, so
it likely came from the American release, which wasn't checked.
