# Dino Crisis

Scripts: `tools/disc-extraction/dino-crisis/`.

Dumps: Redump `Dino Crisis (Japan)` (T-1220M V1.000, 2000-07-14) and
`Dino Crisis (Europe)` (T-7019D-05 V1.000, 2000-10-14). The pieces written in
katakana, and the status screen they're drawn on, are marked as the Japanese
release's; their English versions, from the European disc, carry no region
(the American disc hasn't been looked at), and the rest is taken to be in
every release.

## What's on the disc

No file holds VMU art. `VMS.DAT` and `VMS2.DAT` are not VMU files: after a
"dummy header" filler they hold other game data. `1ST_READ.BIN` links Sega's
`pdLcd` (version 1.04) and loads at `0x8C010000`; from `0x8C129424` it holds
every image the game sends, each a width byte, a height byte and a byte a
dot, 15 lit and 0 not, stored as shown. A table at `0x8C12F01C` points at 41
of them, and the drawing code loads the others by address:

- nine whole screens: the Dino Crisis title, Regina, two DANGER! screens and
  five dinosaurs;
- the status screen's pieces: the digits 0 to 9 and an infinity sign (one
  font here), five health bars and an empty one, VITALITY drawn dark on light
  and light on dark, the names of the ten weapons, ノコリ ("remaining") and
  ダンガン ナシ ("no ammo");
- the save screen's pieces: a hazard stripe, SAVE, LOAD, ACCESS, COMPLETE!
  and ERROR!;
- GAME OVER.

## How the screens are drawn

One function, `0x8C02554C`, builds every screen, in a buffer at `0x8C249458`,
and sends it; the per-frame routine calls it (from `0x8C0509A4`), then counts
the frame (`0x8C2C7190`). It draws what a state word, `0x8C2C719C`, asks for,
in full when the state changes and, for some states, again every frame:

- 0, the title; 1, Regina. With a flag at `0x8C2EC558` set, Regina is drawn
  mirrored, but the copy forgets to skip the image's two size bytes, so it
  lands two dots to the right. The flag is cleared for a new game and kept in
  the save; no code was found that sets it, so the mirrored portrait isn't
  here.
- 2, saving: the stripe in rows 0 to 5, SAVE in rows 8 to 15, the save's
  status in rows 18 to 23 (ACCESS, then COMPLETE! or ERROR!, redrawn every
  frame from `0x8C247D3C`), and the stripe again, upside down, in rows 26 to 31. Only the save routine sets this state. A byte (`0x8C1C641A`) picks SAVE
  or LOAD; no code was found that writes it, so LOAD may never be shown and
  only the three save screens are here.
- 3, the status screen, redrawn every frame on a cleared screen: the equipped
  weapon's name in rows 0 to 7, ノコリ in rows 8 to 15 with the count in three
  digits beside it (rows 9 to 14), VITALITY in rows 16 to 23 and the health
  bar in rows 24 to 31. The bar goes by the health value (above 850, 550,
  350 and 250, then the last bar, which blinks with the empty one every 8
  frames). With a status flag set (+7164 of the player, `& 4`), VITALITY
  swaps between its two looks every 16 frames. With nothing equipped the
  weapon's place says ダンガン ナシ and the count is left out; one weapon
  number (10) shows the grenade's name with infinity instead of digits. The status
  screen here is one example: the 9mm handgun, 15 rounds, full health.
- 4, DANGER!: the two DANGER! screens, swapped every 4 frames.
- 6, GAME OVER on a fully lit screen; 7, a fully lit screen alone.
- 8, 9 and 11: the dinosaur head, the pteranodon and the dinosaur head from
  the side, chosen when the player dies by what killed them (anything else
  gives GAME OVER); 12, the roaring dinosaur, set from five places in the
  game's events.

Some of these draws slip. The weapon's name, the digits and ノコリ store a
dot and only then work out where it goes, so every dot lands where the one
before it should have: one column left, each row's first column (always
blank) left behind. The digits' destination also leaves out a row, so they
sit a row higher than ノコリ, from row 9. The status screen here was redrawn
by re-running these draws as the code does them, slips included. The weapon
names and ノコリ, starting a column off the screen's left edge, aren't given
a place on it.

**Never shown.** States 5 and 10 are never set. State 5 would pick one of the
dinosaurs from the frame count; state 10 is the only one that draws the
lunging dinosaur, so it's marked unused. The table's entry 28 repeats the
grenade's name and is never read.

## The European disc

Its `1ST_READ.BIN` (version 1.04 of `pdLcd` too) holds the same drawing
function, at `0x8C0232B0`, instruction for instruction: only the addresses it
loads have moved, so every screen is built the same way, slips, unset flags
and never-set states included. Its table, at `0x8C12E62C`, has the same 41
entries, and every image is byte for byte the Japanese one except the pieces
with text: the weapon names (9MM, SLUG, AN.DART S, M and L, POISON DART,
GRENADE, HEAT; SG and 40S&W are unchanged), COUNT in place of ノコリ and NO
AMMO in place of ダンガン ナシ. The status screen with them is here as the
English status screen, the same example. The save icon and the unwritten
memory card icon, with its Regina, are the same too.

## Save icons

The save's icon, palette at `0x8C0FDF18` and one frame at `0x8C0FDF38`, is
the one already here from a dumped save (DINO CRISIS / DINO/NORMAL/Facility
1F), which the disc confirms. The program also has a routine that writes a
memory card icon, `ICONDATA_VMS` (`0x8C0151A0`), named DINO CRISIS: that
same colour icon and a one-colour portrait of Regina for the VMU, at
`0x8C12B960`. It runs only when a flag (`0x8C247D38`) is set, and the
start-up code clears the flag and nothing sets it, so the game never writes
the icon and it isn't here.
