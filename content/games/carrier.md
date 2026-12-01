# Carrier

Scripts: `tools/disc-extraction/carrier/`.

Dump: Redump `Carrier (Europe) (En,Fr,De,Es)` (`.cue` and three `.bin`
tracks; T-44901D-50 V1.001, 2000-11-20). Nothing here is marked as one
region's: the Japanese and American discs weren't checked.

## What's on the disc

No file holds the VMU screens; they're in `1ST_READ.BIN`, which links Sega's
`pdLcd` (version 1.04) and loads at `0x8C010000`. Every screen is a byte a
dot, 15 lit and 0 not, bottom row first: the game sends its buffers in the
library's mode 1, which sets a dot where a byte has bit 3 and puts the buffer's
last row at the top of the VMU. There are three sets.

**Eight screens back to back at `0x8C27D4F4`**, with an 11-entry table of
pointers after them (`0x8C2804F4`): the first six screens, DANGER four times,
then the blank one.

| Number | Address      | Shows                                     | Archive entry           |
| ------ | ------------ | ----------------------------------------- | ----------------------- |
| 0      | `0x8C27D4F4` | GAME MODE                                 | Game mode (unused)      |
| 1      | `0x8C27DAF4` | An octagon crossed by a line, a box in it | Octagon (unused)        |
| 2      | `0x8C27E0F4` | The CARRIER logo, light on a dark screen  | Title screen            |
| 3      | `0x8C27E6F4` | JALECO                                    | Jaleco logo             |
| 4      | `0x8C27ECF4` | LOADING                                   | Loading                 |
| 5      | `0x8C27F2F4` | SAFE                                      | Safe (unused)           |
| 6–9    | `0x8C27F8F4` | DANGER                                    | Danger (unused)         |
| 10     | `0x8C27FEF4` | Nothing                                   | none: it clears the VMU |

**Four memory card screens at `0x8C24702E`**: ACCESS, OK, ERROR and a blank
one, all dark on a clear screen.

**The heart monitor's three labels at `0x8C0C32D4`**, each 48x11: SAFE,
DANGER and OBJECT, in that order, pointed to by a table at `0x8C281600`.
Right before them, at `0x8C0C32A4`, are the 48 signed bytes of a heartbeat:
flat, a rise to 14, a dip to −15, a smaller bump, flat again. They're kept as
sprites.

**The title was inverted.** The archive's title screen, added before the disc
was read, came from a screenshot whose dots were read the wrong way round: it
matched the disc only with every dot inverted. The game sends it as stored, so
the CARRIER logo is light on a dark screen. The entry now holds the disc's
bytes.

## How the screens are shown

`0x8C0B2258` takes a table number, copies that screen into a 48x32 buffer
(`0x8C324CA4`) and sends it to the VMU in the first slot of port A. It would shift each row sideways
by an amplitude times a sine of a phase plus 2048 per row (one wave down the
screen), but the two shorts it reads them from (`0x8C27D4F0`, right before the
screens) are 0 on the disc and nothing else in the program loads their
address, so every screen is copied straight.

The program calls it eleven times, each with a number set just before: 2, the
title, once (`0x8C01249A`); 3, JALECO, twice (`0x8C020240`, `0x8C02052C`);
4, LOADING, five times; and 10, the blank screen, three times. Nothing
animates. What leads to each call wasn't traced.

**Five screens are never shown.** No call passes 0, 1, 5 or 6–9, so GAME MODE,
the octagon, and the full-screen SAFE and DANGER are left over. SAFE and
DANGER use the lettering of the heart monitor's labels, drawn lower on the
screen; they may come from before the monitor drew its labels itself.

The memory card code (`0x8C099BAE`) sends one of the four memory card screens
by a state byte, 1 ACCESS, 2 OK, 3 ERROR, anything else the blank one, to the
VMU of the slot in use (one of eight ports from a table at `0x8C246F84`).
Another loop (`0x8C09CF3E`) sends the blank screen to all eight.

## The heart monitor

During play the VMU shows a monitor the game draws live, so it isn't archived
as a screen. One object (`0x8C57F9CC`) holds its own 48x32 buffer; each update
(`0x8C0BBF38`, called from `0x8C01630A` and `0x8C086F5C`):

1. clears the buffer;
2. if a label is set, copies it into the top 11 rows;
3. draws a trace from the heartbeat bytes, scrolling with a phase that
   advances each update, around row 21 under a label or the middle of the
   screen without one, its height scaled by a value from the player's state
   (offset 314, the value the game also tests for below 0, likely health);
4. sends the buffer in mode 1.

The label follows the scanner the game shows on the TV. Three calls set it,
each with the colour stored for the scanner: SAFE in green (`0x7F0ABF0A`,
`0x8C03D160`), DANGER in red (`0x7FBF0A0A`, `0x8C03D0AC`) and OBJECT in
yellow (`0x7FBFBF00`, `0x8C03D104`). Three more pass −1, which keeps the
trace low with nothing above it, and six take the label away. The routines that set
the trace's speed and width are reached without a literal address, and weren't
traced, so the monitor's motion isn't recorded here.

## Save icons

`ICONDATA.BIN` on the disc is the save's icon: its palette, then three 32x32
frames, 1568 bytes. It's the Save file icon already in the archive, read from
a dumped save (`CARRIER__002`, GAMEFILE); the disc confirms it, palette and
all three frames.
