# Dead or Alive 2

Scripts: `tools/disc-extraction/doa2/`.

Dump: Redump `Dead or Alive 2 (Japan)` (`.cue` and three `.bin` tracks;
T-3602M V1.001, 2000-08-29). The screens are in English, and nothing here is
marked as one region's: the American and European discs weren't checked.

## What's on the disc

`1ST_READ.BIN` runs from `0x8C010000` and links Sega's `pdLcd` library
(version 1.04, found by the tables after its version string, which only its
own code loads). The VMU art is in the program: seven screens of 48x32, 1 bit
a dot with the leftmost dot in a byte's top bit, stored as shown, 192 bytes
each, back to back from `0x8C1E0954`. Each has the game's logo above a line
of text:

| Address      | Text            | Archive entry        |
| ------------ | --------------- | -------------------- |
| `0x8C1E0954` | DEAD OR ALIVE 2 | Dead or Alive 2 logo |
| `0x8C1E0A14` | SUCCESSFUL !!   | Successful           |
| `0x8C1E0AD4` | FAILED...       | Failed               |
| `0x8C1E0B94` | AUTO SAVE ON!!  | Auto save on         |
| `0x8C1E0C54` | NOW SAVING..    | Now saving           |
| `0x8C1E0D14` | NOW LOADING..   | Now loading          |
| `0x8C1E0DD4` | SELECTING...    | Selecting            |

Just before them are the save icon's palette (`0x8C1E0334`) and its three
frames (`0x8C1E0354`). The files with VMU-ish names aren't VMU art:
`/DOA2/SPR_VM.BIN` and `SPR_VM2.BIN` are 4-bit colour sprites, and
`/DPTEX/VMSPARTS.PVR` and `VMSPART2.PVR` belong to the web browser the disc
carries (`2_DP.BIN`).

## How the screens are shown

The game uses the library's raw write (`0x8C13E6A2`), which sends 192 bytes
as they are, and loads it in one place, `0x8C109748`. That routine reverses
the screen's bytes, and the bits in each, first when the VMU reports it's
upside down.

`0x8C1097C0` picks the screen. It takes a mode, 0 to 5, and one of the eight
VMU slots, which `0x8C107D4E` turns into the library's port number. It sends
to a slot only if a VMU is there.

- **Mode 0**, the resting screen: the logo with DEAD OR ALIVE 2. The VMU on
  the memory card holding the save (the slot at `0x8C1E0330`) shows AUTO SAVE
  ON!! instead when the work byte at `+2329` is clear. At boot the game sends
  mode 0 to the slots one by one (`0x8C0184C2`).
- **Modes 3, 4 and 5**: NOW SAVING.., NOW LOADING.. and SELECTING.... They
  also set a busy flag (`0x8C23620C`), which modes 0 to 2 clear.
- **Modes 1 and 2**: SUCCESSFUL !! or FAILED... after a save or a load. A save
  sends NOW SAVING.. first (for example `0x8C107F3C`), then one of these
  (`0x8C107FA4`, `0x8C107F94`).

About fifty places in the memory card code call it, and every mode has callers,
so the game shows all seven screens. None animates. A screen stays until the
game sends another.

## Save icons

The game writes two kinds of save with the same icon at speed 15. The main
save, `DOA2DATA_JPN` (MAIN SAVE FILE, built at `0x8C108D00`), shows all three
frames: it's the icon already in the archive, read from a dumped save, and
the program holds its exact bytes. The three Ups saves, `DOA2DATA_UP1` to
`_UP3` (UPS SAVE FILE 1 to 3, built at `0x8C109174`), use the same palette and
frames with a frame count of 1, so they show the first frame alone. That still
is its own entry, rebuilt from the program.
