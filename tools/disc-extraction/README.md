# Disc extraction

Scripts that pull VMU screens, and the order and timing they play in, straight
from a Dreamcast disc dump. They record how each game's entries were derived, so
anyone with the same dump can check them. They are not part of the site build.

Needs Python 3.9+ and Pillow (`pip3 install pillow`). Disc dumps are never
committed; point the scripts at your own copy. Write output outside the dump's
folder, and run with `python3 -E` so nothing from the environment changes how
Python loads modules.

## Layout

- `common/` works for any game.
  - `disc.py` lists or copies files from a dump: the folder holding a `.gdi`
    or a Redump `.cue`, and its tracks.
  - `sh4.py` is a small disassembler for the main CPU (SH-4), enough to read
    control flow, constants and the FPU's float maths (FTRV, FSCA). Between
    a pair of `fschg`, an `fmov` moves register pairs, into the back bank
    (XMTRX) when its odd register is named. `1ST_READ.BIN` loads at
    `0x8C010000`.
  - `lc86k.py` is the same for the VMU's own CPU (LC86K), for VMU programs a
    game carries. `refs` finds where the code loads an address into TRH/TRL,
    the pointer its `LDC` reads art through.
  - `find_code.py` finds the code that drives the VMU screen: `seq` searches for
    a known frame sequence loaded as literals, `refs` finds every caller of a
    routine.
- One folder per game, with its own README naming the exact dump it was run on
  and how to run its scripts. Code addresses only hold for that release.
- What the scripts found is not here: each game's notes are in
  `content/games/<game slug>.md` (the slug of the archive's `game` name, as in
  `content/sprites/`), so the site can show them.

## Method

1. List the disc (`disc.py <dump> inventory.json`) and look for VMU-ish names
   (`LCD`, `VMU`, `VMS`, `ICON`). Copy candidates out with `disc.py <dump> <out> <path>…`.
2. Work out the bitmap format. Try packed 1 bit per pixel (192 bytes per screen)
   and 1 byte per pixel, and both mirror directions. Berserk used bytes, mirrored.
3. Compare the decoded screens with entries already in the archive. Exact matches
   prove the decoding.
4. For order and timing, take an animation you captured from an emulator, find
   its screen numbers with `find_code.py <1ST_READ.BIN> seq …`, and read the code
   around the hit with `sh4.py`. The captured timing tells you the tick rate.
5. Write a per-game script that walks that code and emits every animation, then
   import the result with `pnpm icons:import`.
6. Smaller art the game draws onto a screen (digits, buttons, counters) isn't a
   screen, but keep it: have the script emit it with `"sprite": true` in its
   sidecar, and the importer stores it at its own size in `content/sprites/`.
   The site never shows sprites; `pnpm content:check` validates them.
   Keep a font in the archive's one form, whatever the disc's layout: one
   sprite, upright, its characters one under the next in the game's order,
   with each character's size in `"glyphs"` (see `src/lib/glyphs.ts`). Never
   lay pieces out in a grid or side by side. Keep every stored pixel, dropping
   only bytes shown to be empty padding, and have the script rebuild the
   disc's bytes from what it keeps and compare them (Jet Set Radio's `app.py`,
   with per-glyph headers, and the VMU BIOS's `vmubios.py`, with planes, do).
7. Write the findings (format, timing, unused screens, sprites) in the game's
   notes, `content/games/<game slug>.md`, one file per game in the archive. The
   game's README here keeps the dump and how to run its scripts, and links to
   the notes.

Captures stay the ground truth: a game's code says what it can play, a capture
shows what it did.

## How games store their VMU art

Every game so far did it differently. What has turned up:

**Where it lives.**

- In the program itself, `1ST_READ.BIN`, with no file of its own: Bangaioh,
  Capcom vs. SNK 1 and 2, Choukou Senki Kikaioh (in its save file's descriptor),
  Crazy Taxi 2, Ikaruga, Jet Set Radio, Marvel vs. Capcom 2, Moero! Justice
  Gakuen, Power Stone 1 and 2, Resident Evil Code: Veronica, Sonic Shuffle,
  Street Fighter III 3rd Strike, Super Puzzle Fighter II X, Vampire Chronicle,
  Border Down,
  Virtua Tennis 2, Space Channel 5 (in its copy of Sega's sample `vmslcd.c`,
  a table of rectangles and bitmaps), Space Channel 5: Part 2, Napple Tale,
  Cool Cool Toon, Guilty Gear X, Grandia II (its overlays pick the screen
  through a pointer the program copies to a fixed address), Mars Matrix
  (whose boot file is named `00MMXDC.BIN`), Dead or Alive 2, Cannon Spike (laid out for
  `0x0C010000`), Marvel vs. Capcom
  (whose boot file is named `0.BIN`), Carrier, Cosmic Smash, Dino Crisis,
  F355 Challenge (laid out for `0x0C010000` too), Gunbird 2 (copied onto the
  stack before each send).
- In the game's own program, loaded by a small `1ST_READ.BIN`: Metropolis
  Street Racer's `MSR.BIN` (it runs from `0x8C010000`; string pointers give
  the base away), and Rainbow Cotton's overlays `TITLE.BIN`, `GAME.BIN`,
  `BO01.BIN` and `LAST.BIN`, each with its own copy (all run from
  `0x8C200000`).
- In a Windows CE program's `.data`: Shinseiki Evangelion: Typing E-Keikaku's
  `TYPE_E.EXE` (a PE file; map addresses through its section table).
- In a Windows CE program's resources: Resident Evil 2's `BIO2DC.EXE`, as
  resources of type `BM` named for what they hold (`VTITLE`, `VNUMBERS`…),
  with its save icons beside them as BMPs. Find the loader by following
  `FindResource`'s callers, and the VMU code from `MAPLEDEV.dll`'s imports.
- In a dedicated file: Berserk's `LCDIMG.BIN`, Tokyo Bus Guide's
  `SYSTEM/*.LCD`, Resident Evil 3's `RETENUTO/DC/VMS_1.DCL` (all 45 screens
  back to back, nothing else), Spider-Man's `VMU*.BMP` (a Windows BMP a
  screen).
- In a VMU program the game carries for the VMU to run, with its own code:
  Shenmue Passport's Goodies viewer (`SYEN.BIN`), Power Stone Mini, a whole
  VMS image inside Power Stone's `1ST_READ.BIN`, and Jet Set Radio's graffiti
  viewer, the first member of `JETRADIO/SYSOPTION.AFS`, and Marvel vs.
  Capcom 2's VS.COM, `/VS4.BIN`, which the game writes to the memory card,
  and Kikaioh Mini, `/GAME/KIKAIOH.BIN` (Power Stone Mini's engine;
  Tech Romancer Mini, `/GAME/ROMANCER.BIN`, in Europe), and
  Tokyo Bus Guide's traffic sign quiz, `/SYSTEM/PDAQUIZ.BIN`, and Sengoku Turb
  F.I.D.'s VMChan and Dot I Love Me, `/VMCHAN/DAT/*._VM` and
  `/USERDOT/DAT/DOTILOVE._VM`. Find one by its VMS header
  (a 16-byte description at `+0x200`); read its code with `lc86k.py`.
- In a system ROM, not a disc: the VMU's own BIOS (fonts and clock sprites,
  from which it builds every screen) and the Dreamcast's `dc_boot.bin` (its
  memory card icons). See [`bios/`](bios/).
- As a chunk inside a bigger file: Shenmue and Shenmue II's `IWAD` chunk in
  `MISC/COLD.BIN`, and Yu Suzuki Game Works Vol. 1's (a version of Shenmue
  II's, with its VMU code).
- As small blocks in many files: Sakura Taisen 3's `LCD1` blocks, in its own
  `.LC1` files and inside minigame and battle files.
- Inside an archive, per character: Soul Calibur's `HUMAN.DAT`.
- Inside an archive, a file per set of screens: Hanagumi Taisen Columns 2's
  `.VMD` files in `SYSCG.RQL` (logo, petals, faces, messages, save and load),
  packed screens after a `TEND` header, the game's layers each showing one.
- Nowhere: Record of Lodoss War only clears the screen. To tell, follow the
  calls into the LCD library's write (here `pdLcd`, found by its version
  string) back to where the screen pointer is set. pdLcd 1.04's routines are
  the same bytes in every game that links it, so one found in one game finds
  it in the next: Guilty Gear X's write was found from Resident Evil 3's.

File names rarely help. Shenmue II's `SPRITE/VM_*.GZ` sound like VMU art but are
colour textures; the real art was found by following the code that loads it.

**How the dots are stored.**

| Encoding                 | Example                                                                                                                                                                                                                                                                                            |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 bit per dot, as shown  | Moero! Justice Gakuen, Ikaruga, Rainbow Cotton, Cool Cool Toon, Shenmue 1 and 2 (with a width and height byte), Space Channel 5 (with a rectangle), Dead or Alive 2, Hanagumi Taisen Columns 2 (its petals inverted), F355 Challenge (the game turns it 180° itself before the library's raw send) |
| 1 bit per dot, low first | Metropolis Street Racer: bit 0 of each byte is the leftmost dot                                                                                                                                                                                                                                    |
| 1 bit per dot, a sheet   | Code: Veronica: one 128x128 sheet, cut by a rectangle table into every screen's parts                                                                                                                                                                                                              |
| 1 bit per dot, rotated   | Bangaioh, Crazy Taxi 2, Grandia II, Jet Set Radio, Space Channel 5: Part 2, Typing E-Keikaku, Virtua Tennis 2: turned 180°, as the LCD takes it; Resident Evil 2 stores its rows mirrored and copies them bottom row first                                                                         |
| 1 bit per dot, inverted  | Power Stone's title (the game inverts it again before sending)                                                                                                                                                                                                                                     |
| 1 bit per dot, masked    | Power Stone Mini: each row is the mask's bytes, then the image's                                                                                                                                                                                                                                   |
| 1 byte per dot, mirrored | Berserk                                                                                                                                                                                                                                                                                            |
| 1 byte per dot, as shown | Tokyo Bus Guide: `0x0F` lit, 0 not, after a frame count; Resident Evil 3: likewise, no count; Border Down, Guilty Gear X, Mars Matrix, Cannon Spike and Cosmic Smash: 8 lit, 0 not; Napple Tale: 255 lit, 0 not; Dino Crisis: 15 lit, after a width and a height byte; Gunbird 2: 15 lit, 0 not    |
| 1 byte per dot, rows up  | Marvel vs. Capcom: `0x0F` lit, 0 not, bottom row first (its save icon's frames too); Carrier: likewise (15 lit, and its heart monitor's labels too)                                                                                                                                                |
| 1 byte per dot, a sheet  | Sonic Shuffle's hand: one 48x32 sheet of 8 (lit) or 0, cut by a rectangle table                                                                                                                                                                                                                    |
| A two-colour BMP         | Spider-Man: 8 bits a dot, its palette white then black, black lit, rows bottom up                                                                                                                                                                                                                  |
| Brightness 0–15 per dot  | Sakura Taisen 3: lit where the value is below 8                                                                                                                                                                                                                                                    |
| Several values per dot   | Soul Calibur: 15 lit; 0 and 128 unlit (figure and background)                                                                                                                                                                                                                                      |

So try every packing, every flip and mirror, and inverted bits before
concluding the art isn't there. A sprite can also be stored eight times, shifted
right 0–7 dots so the VMU never shifts at run time (Power Stone Mini); copy 0
is the art.

**Compression.** Most games store their art plainly, which is why searching the
disc for an entry already in the archive usually works. Three don't:

- Sakura Taisen 3 run-length codes its `LCD1` blocks (one byte: a 4-bit run and a
  4-bit value).
- Cool Cool Toon packs its save icons (`/CCT/VM_ICON_*.HBN`, `MBIN` files)
  with LZSS: flags low bit first, 12-bit position and 4-bit length, a 4 KiB
  window written from `0xFEE`. It was found without the game's code, by
  trying the common LZSS variants until one rebuilt the archive's icon.
- Soul Calibur packs its pictures with the game's own LZ routine
  (`0x8C0EE76C`), used for much of the game's data. No plain search or common
  decompressor (LZSS, PRS) finds them; reimplementing that routine does.

If a known screen doesn't turn up anywhere, look for the decompressor: a
short loop that reads a flag byte bit by bit, copies literal bytes, and copies
runs from earlier in its own output. Then run it on each member of the data
files and look for the screen in what comes out.

**Order and timing.**

- From code tables: Berserk (frames held 4 or 8 ticks of 60 Hz), Bangaioh
  (animation scripts) and Crazy Taxi 2 (a frame counter, assuming a 60 Hz
  loop). Ikaruga's SAVE holds each frame while a counter runs to 15, which
  gives at least 17 steps, but what paces a step wasn't traced. Power Stone
  Mini's Falcon course: the order of its sections and the speed from code, the
  tick estimated from a timer's setup. It scrolls down the screen, so it's a
  `"direction": "down"` scroll (see the main README). Jet Set Radio's radio:
  a null-terminated list of screens stepped every 6 ticks, assuming 60 Hz.
  Rainbow Cotton: lists of a screen and its hold in ticks, ticked once a game
  loop, assuming 60 Hz. Sengoku Turb F.I.D.'s VMU programs: a flip every 3
  base timer ticks; their interrupt runs the BIOS's clock handler before
  their own, so the ticks are taken as the clock's half seconds.
- Rebuilt from drawing code: Jet Set Radio's graffiti viewer composes its
  screens from bitmaps, sprites and font strings, so they were redrawn from
  what its code places where. Its ticks come from the VMU's base timer at a
  rate it never sets, so they play at the site's default. Code: Veronica
  composes every screen from its sheet with a small byte-code interpreter and
  draw modes, so its screens were redrawn by re-running those modes tick by
  tick (a tick every second pass of the game loop, assuming 60 Hz). Virtua
  Tennis 2 turns its title logo in 3D, a perspective projection of the logo's
  dots through the matrix library, so the turn was redrawn by re-running that
  renderer in single-precision floats. Carrier's heart monitor sweeps a piece
  of a heartbeat table across the screen with fixed settings from its set-up,
  so its loops were redrawn by re-running its update (one a frame, assuming
  60 Hz). Dino Crisis builds its status, save and game over screens from
  pieces, so they were redrawn by re-running its draws, slips included.
- From captures: Sakura Taisen 3's title (100 ms a frame) and its scrolling
  banners (1 px per tick, stored as one strip; see the main README).
- Unknown yet: Soul Calibur's fighters play at the site's default until someone
  captures them.

The code also says what the game never shows: screens nothing calls are marked
`unused` (Berserk, Bangaioh, Ikaruga's second LOAD pose).

## Games

| Game                             | Dump                                                       | Folder                                               | Notes                                                                                                                         |
| -------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Sword of the Berserk: Guts' Rage | US v1.000 (2000, Eidos)                                    | [`berserk/`](berserk/)                               | [berserk-millennium-falcon-hen-wasurebana-no-sho](../../content/games/berserk-millennium-falcon-hen-wasurebana-no-sho.md)     |
| Bakuretsu Muteki Bangaioh        | JP v1.003 (1999, ESP)                                      | [`bangaioh/`](bangaioh/)                             | [bangai-o](../../content/games/bangai-o.md)                                                                                   |
| Moero! Justice Gakuen            | JP v1.004 (2000, Capcom)                                   | [`justice/`](justice/)                               | [project-justice](../../content/games/project-justice.md)                                                                     |
| Power Stone, Power Stone 2       | JP v1.020 (1999), JP v2.000 (2000), Capcom                 | [`power-stone/`](power-stone/)                       | [power-stone](../../content/games/power-stone.md), [power-stone-2](../../content/games/power-stone-2.md)                      |
| Shenmue                          | JP v1.007 disc 1 (1999, Sega)                              | [`shenmue/`](shenmue/)                               | [shenmue](../../content/games/shenmue.md)                                                                                     |
| Shenmue II                       | JP v1.003 and EU V1.001 disc 1 (2001, Sega)                | [`shenmue2/`](shenmue2/)                             | [shenmue-ii](../../content/games/shenmue-ii.md)                                                                               |
| Yu Suzuki Game Works Vol. 1      | JP V1.002 (2001, Sega), Redump                             | [`game-works/`](game-works/)                         | [shenmue-ii](../../content/games/shenmue-ii.md#yu-suzuki-game-works-vol-1): Shenmue II's art, not archived on its own         |
| Sakura Taisen 3                  | JP v1.003 disc 1 (2001, Sega)                              | [`sakura3/`](sakura3/)                               | [sakura-taisen-3-paris-wa-moete-iru-ka](../../content/games/sakura-taisen-3-paris-wa-moete-iru-ka.md)                         |
| Street Fighter III 3rd Strike    | JP v1.003 (2000, Capcom)                                   | [`sf3/`](sf3/)                                       | [street-fighter-iii-3rd-strike](../../content/games/street-fighter-iii-3rd-strike.md)                                         |
| Ikaruga                          | JP v1.002 (2002, ESP)                                      | [`ikaruga/`](ikaruga/)                               | [ikaruga](../../content/games/ikaruga.md)                                                                                     |
| Crazy Taxi 2                     | US v1.004 (2001, Sega)                                     | [`crazytaxi2/`](crazytaxi2/)                         | [crazy-taxi-2](../../content/games/crazy-taxi-2.md)                                                                           |
| Typing E-Keikaku                 | JP v1.001 (2001, Gainax)                                   | [`eva-typing/`](eva-typing/)                         | [shinseiki-evangelion-typing-e-keikaku](../../content/games/shinseiki-evangelion-typing-e-keikaku.md)                         |
| Jet Set Radio                    | JP (2000, Sega), Redump                                    | [`jsr/`](jsr/)                                       | [jet-set-radio](../../content/games/jet-set-radio.md)                                                                         |
| Marvel vs. Capcom                | JP V1.003 and EU V1.000 (1999, Capcom), Redump             | [`mvc/`](mvc/)                                       | [marvel-vs-capcom](../../content/games/marvel-vs-capcom.md)                                                                   |
| Marvel vs. Capcom 2              | JP (2000, Capcom), Redump                                  | [`mvc2/`](mvc2/)                                     | [marvel-vs-capcom-2](../../content/games/marvel-vs-capcom-2.md)                                                               |
| Resident Evil Code: Veronica     | JP and EU disc 1 (2000, Capcom), Redump                    | [`cvx/`](cvx/)                                       | [resident-evil-code-veronica](../../content/games/resident-evil-code-veronica.md)                                             |
| Metropolis Street Racer          | EU Rev B (2000, Sega), Redump                              | [`msr/`](msr/)                                       | [metropolis-street-racer](../../content/games/metropolis-street-racer.md)                                                     |
| Sonic Shuffle                    | JP (2000, Sega), Redump                                    | [`sonic-shuffle/`](sonic-shuffle/)                   | [sonic-shuffle](../../content/games/sonic-shuffle.md)                                                                         |
| Super Puzzle Fighter II X        | JP v1.001 (2001, Capcom), Redump                           | [`spf2x/`](spf2x/)                                   | [super-puzzle-fighter-ii-x-for-matching-service](../../content/games/super-puzzle-fighter-ii-x-for-matching-service.md)       |
| Tokyo Bus Guide                  | JP Rev A V2.000 (1999, Fortyfive), Redump                  | [`tokyo-bus/`](tokyo-bus/)                           | [tokyo-bus-guide](../../content/games/tokyo-bus-guide.md)                                                                     |
| Border Down                      | JP v1.000 (2003, G.rev), Redump                            | [`border-down/`](border-down/)                       | [border-down](../../content/games/border-down.md)                                                                             |
| Soul Calibur (partly imported)   | US v1.000 (1999, Namco)                                    | [`soulcalibur/`](soulcalibur/)                       | [soul-calibur](../../content/games/soul-calibur.md)                                                                           |
| Choukou Senki Kikaioh            | JP V1.003 and EU V1.002 (1999, Capcom), Redump             | [`kikaioh/`](kikaioh/)                               | [tech-romancer](../../content/games/tech-romancer.md)                                                                         |
| Capcom vs. SNK                   | JP Rev A (2000, Capcom), Redump                            | [`cvs/`](cvs/)                                       | [capcom-vs-snk-millennium-fight-2000](../../content/games/capcom-vs-snk-millennium-fight-2000.md)                             |
| Capcom vs. SNK 2                 | JP V1.001 (2001, Capcom), Redump                           | [`cvs2/`](cvs2/)                                     | [capcom-vs-snk-2](../../content/games/capcom-vs-snk-2.md)                                                                     |
| Cannon Spike                     | EU V1.000 (2001, Capcom), Redump                           | [`cannon-spike/`](cannon-spike/)                     | [cannon-spike](../../content/games/cannon-spike.md)                                                                           |
| Carrier                          | EU V1.001 and JP V1.003 (2000, Jaleco), Redump             | [`carrier/`](carrier/)                               | [carrier](../../content/games/carrier.md)                                                                                     |
| Cosmic Smash                     | JP V1.000 (2001, Sega), Redump                             | [`cosmic-smash/`](cosmic-smash/)                     | [cosmic-smash](../../content/games/cosmic-smash.md)                                                                           |
| Dino Crisis                      | JP V1.000 and EU V1.000 (2000, Capcom), Redump             | [`dino-crisis/`](dino-crisis/)                       | [dino-crisis](../../content/games/dino-crisis.md)                                                                             |
| Hanagumi Taisen Columns 2        | JP (2000, Sega), Redump                                    | [`hanagumi-columns-2/`](hanagumi-columns-2/)         | [hanagumi-taisen-columns-2](../../content/games/hanagumi-taisen-columns-2.md)                                                 |
| F355 Challenge                   | JP V1.003 (2000, Sega), Redump                             | [`f355-challenge/`](f355-challenge/)                 | [f355-challenge](../../content/games/f355-challenge.md)                                                                       |
| Gunbird 2                        | EU V1.000 (2000, Capcom), Redump                           | [`gunbird-2/`](gunbird-2/)                           | [gunbird-2](../../content/games/gunbird-2.md)                                                                                 |
| Virtua Tennis 2                  | EU (2001, Sega), Redump                                    | [`vt2/`](vt2/)                                       | [virtua-tennis-2](../../content/games/virtua-tennis-2.md)                                                                     |
| Vampire Chronicle                | JP (2000, Capcom), Redump                                  | [`vampire/`](vampire/)                               | [vampire-chronicle-for-matching-service](../../content/games/vampire-chronicle-for-matching-service.md)                       |
| Rainbow Cotton                   | JP V1.009 (1999, Success), Redump                          | [`rainbow-cotton/`](rainbow-cotton/)                 | [rainbow-cotton](../../content/games/rainbow-cotton.md)                                                                       |
| Space Channel 5                  | JP V1.001 (1999, Sega), Redump                             | [`space-channel-5/`](space-channel-5/)               | [space-channel-5](../../content/games/space-channel-5.md)                                                                     |
| Space Channel 5: Part 2          | JP V2.000 (2002, Sega), Redump                             | [`space-channel-5-part-2/`](space-channel-5-part-2/) | [space-channel-5-part-2](../../content/games/space-channel-5-part-2.md)                                                       |
| Napple Tale                      | JP V1.006 (2000, Sega), Redump                             | [`napple-tale/`](napple-tale/)                       | [napple-tale-arsia-in-daydream](../../content/games/napple-tale-arsia-in-daydream.md)                                         |
| Cool Cool Toon                   | JP V1.012 (2000, SNK), Redump                              | [`cool-cool-toon/`](cool-cool-toon/)                 | [cool-cool-toon](../../content/games/cool-cool-toon.md)                                                                       |
| Guilty Gear X                    | JP V2.000 (2000, Sammy), Redump                            | [`guilty-gear-x/`](guilty-gear-x/)                   | [guilty-gear-x](../../content/games/guilty-gear-x.md)                                                                         |
| Resident Evil 2                  | EU V1.000 and JP V1.005 disc 1 (1999–2000, Capcom), Redump | [`re2/`](re2/)                                       | [resident-evil-2](../../content/games/resident-evil-2.md)                                                                     |
| Resident Evil 3: Nemesis         | JP V1.002 and EU V1.000 (2000, Capcom), Redump             | [`re3/`](re3/)                                       | [resident-evil-3-nemesis](../../content/games/resident-evil-3-nemesis.md)                                                     |
| Spider-Man                       | US (2001, Activision), Redump                              | [`spider-man/`](spider-man/)                         | [spider-man](../../content/games/spider-man.md)                                                                               |
| Mars Matrix                      | JP V1.000 (2000, Capcom), Redump                           | [`mars-matrix/`](mars-matrix/)                       | [mars-matrix](../../content/games/mars-matrix.md)                                                                             |
| Dead or Alive 2                  | JP V1.001 (2000, Tecmo), Redump                            | [`doa2/`](doa2/)                                     | [dead-or-alive-2](../../content/games/dead-or-alive-2.md)                                                                     |
| Grandia II                       | JP V1.001 and EU V1.000 (2000, Game Arts), Redump          | [`grandia-2/`](grandia-2/)                           | [grandia-2](../../content/games/grandia-2.md)                                                                                 |
| Sengoku Turb F.I.D.              | JP (1999, NEC Home Electronics), Redump                    | [`sengoku-turb/`](sengoku-turb/)                     | [sengoku-turb-fanfan-i-love-me-dunce-doublentendre](../../content/games/sengoku-turb-fanfan-i-love-me-dunce-doublentendre.md) |
| Record of Lodoss War             | JP Rev A, Redump                                           | [`lodoss/`](lodoss/)                                 | none: it draws nothing on the VMU (see its README)                                                                            |
| Visual Memory Unit, Dreamcast    | US v1.05, JP v1.004 VMU BIOS, `dc_boot.bin`                | [`bios/`](bios/)                                     | [visual-memory-unit](../../content/games/visual-memory-unit.md), [dreamcast](../../content/games/dreamcast.md)                |
