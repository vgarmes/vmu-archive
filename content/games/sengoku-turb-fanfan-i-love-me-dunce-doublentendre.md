# Sengoku Turb: Fanfan I Love Me Dunce-doublentendre

Scripts: `tools/disc-extraction/sengoku-turb/`.

Dump: Redump `Sengoku Turb - Fanfan I Love Me Dunce-doublentendre (Japan)`
(`.cue` and five `.bin` tracks). The game, a collection of minigames, was only
released in Japan, so everything from it is `ntsc-j`.

The disc carries two kinds of VMU art: screens the game's own modules send
while you play, and three VMU programs, which the game writes to the memory
card for the VMU to run on its own: two sets of VMChan (VMちゃん), a pet, and
Dot I Love Me (ドットアイラブミー), a gallery of pictures.

## The game's screens

The game is a menu (`1ST_READ.BIN`) and a module per minigame, each loaded at
`0x8C010000`. Seven link Sega's LCD library (`pdLcd`; 1.04zr in `1ST_READ` and
`BKTB`, 1.03 in the rest). Their screens are 48x32 at a byte a dot, stored as
shown (lit is 15 in `1ST_READ` and `BKTB`, 8 elsewhere; the library tests bit
3), each sent whole with the library's write, which turns it 180° for the LCD.
Nothing animates: a screen stays until the next one is sent. No module sends
anything to the LCD except through that write, and its raw 192-byte write is
never called. `modules.py` reads each module's table.

| Module     | Table        | Screens | Shown                                                                                                    |
| ---------- | ------------ | ------- | -------------------------------------------------------------------------------------------------------- |
| `1ST_READ` | `0x8C0153B4` | 1       | Logo (戦国TURB F.I.D.), sent on every pass of the main loop, when the first VMU found is in controller A |
| `BKTB`     | `0x8C028738` | 3       | Bakutotsu Turb (爆突TURB): title at start-up, then new save or save found                                |
| `ZERO`     | `0x8C083830` | 12      | Loading, saving, title, game over, 戦 and じん modes, OK, NG, selecting                                  |
| `CAMERA`   | `0x8C071AD4` | 13      | ZERO's, with its own title (戦国カメラマン)                                                              |
| `RACE`     | `0x8C048948` | 1       | A face, sent to every VMU                                                                                |
| `USERDOT`  | `0x8C019A20` | 40      | Saving, Dot I Love Me's 36 pictures, OK, NG, blank                                                       |
| `VMCHAN`   | `0x8C01937C` | 4       | Saving, OK, NG, blank                                                                                    |

- **Bakutotsu Turb** sends its title (`0x8C010F86`), then looks for its save,
  `TURB_FID.BKT`: an empty frame with a small stroke when there's none and it
  makes one (`0x8C011030`), the frame with a filled mark when there is one and
  it reads it (`0x8C011120`).
- **ZERO, CAMERA, USERDOT and VMCHAN** share the same code: a call picks a
  screen by number and sends it to the VMU in the controller's first slot,
  and a counter sends the same screen again every 60 calls. OK or NG follows
  each save. ZERO's 戦 モード shows one of three poses at random (`0x8C050F3C`
  with 1 and 3 picks 4, 7 or 11, at `0x8C057E4A`) and じん モード one of two.
- **Gallery mode**, CAMERA's 13th screen, is asked for (`0x8C05ACE0` and
  others) but never sent: the send returns for a number above 11
  (`0x8C057858`), a limit that fits ZERO's twelve. It's kept as unused.
- **USERDOT**, the picture gallery on the Dreamcast, puts the picture you're
  looking at on the VMU too: its 36 are Dot I Love Me's, dot for dot, so the
  archive keeps them once, under Dot I Love Me.
- Screens several modules share are one entry each; the blank screens aren't
  kept.

## VMU programs

The `VMCHAN.BIN` and `USERDOT.BIN` modules both name all three programs.

| File                        | Header (`0x200`)                  | Archive entries  |
| --------------------------- | --------------------------------- | ---------------- |
| `/VMCHAN/DAT/VMC_SET1._VM`  | VMChan SET1, ＶＭちゃん ＳＥＴ１  | VMChan, VMChan 1 |
| `/VMCHAN/DAT/VMC_SET2._VM`  | VMChan SET2, ＶＭちゃん ＳＥＴ２  | VMChan, VMChan 2 |
| `/USERDOT/DAT/DOTILOVE._VM` | Dot I love Me, ドットアイラブミー | Dot I Love Me    |

All three are built the same way (the copyright screens say NEC HE and qnep,
1999). Code starts at `0x1000`. A screen is sent in two
halves: the code points TRH:TRL at 96 bytes (16 rows) and calls a routine that
copies them into one bank of the screen's memory, then does the same for the
bottom half, 96 bytes on. Art is 1 bit a dot, high bit first, 1 lit, as shown.
`vmu.py` finds every screen by that pattern in the code.

### Timing

The base timer's interrupt (vector `0x1B`) runs the BIOS's own handler first,
the one that keeps the VMU's clock, then the program's counter. None of the
programs touch the timer's setup, so it ticks at the rate the BIOS clock
counts, half a second; the times below assume that.

### Title

Each program opens on "(C) NEC HE 1999" for 4 ticks and "(C) qnep 1999" for 4,
then its title (VMちゃん1 or VMちゃん2 PRESS A+B; どっとえ I♡me PRESS A+B), which
waits up to 60 ticks for A and B together before the credits come round
again: 2, 2 and 30 seconds. The credit screens are the same in all three.

When port 7 reports a low battery, each shows デンチコウカンヲシテクダサイ
("replace the battery") until MODE. It's one entry, since all three draw it
alike.

### VMChan

A pet that ages with the VMU's clock: the program copies the date and time
(`0x17`–`0x1D`) into its own bank on every tick.

Every pose is two pictures that alternate: `0x2B8D`, run on each tick, flips
`0x01F` between 1 and 2 every third tick, and the main loop shows one picture
or the other. So each archive entry is two frames of 1.5 seconds.

**Stages.** `0x08F` holds the stage.

- Stage 1, the baby, until the day has changed three times.
- Stages 2, 3 and 4 each have nine forms (`0x08E`, 1–9). `0x2ABA` picks one
  from a personality (`0x08B`, 1–3) and a sub-form (`0x08C`, 1–3, moving on
  every second day change): form = 3 × (personality − 1) + sub-form.
- The personality comes from when you play. Pressing A adds to a count for
  the time of day (`0x2926`, by the hour: 6–11, 12–17, 18–23 and 0–5);
  `0x298F` finds the busiest one, and `0x2A26` turns that and the hour now
  into a personality.
- When a stage's day count (`0x092`, back to 1 at each change of stage)
  reaches 7, a pet of personality 1 or 3 shows its stage's special pair
  instead (`0x093` = 2): "ready to change" in the archive.
  Pressing A then takes personality 1 a stage back and personality 3 a stage
  on (`0x1DEB`), not below stage 2 or above 4.

The two sets share all the code (`0x1000`–`0x2BEB`, the same bytes) and lay
their art out alike, but draw different pets from stage 3 on. Stage 1, all of
stage 2, and stage 4's special pair (a big heart) are the same pictures in
both, so they're one entry each, "VMChan: …"; the rest are "VMChan 1: …" and
"VMChan 2: …".

**Hop.** Pressing A (outside a change) shows the current picture from 2 rows
further into its data, so the pet jumps up until the next flip (`0x1DDC`, then
`0x279D`). The pets' pictures are stored 34 rows tall for this, the last 2
always empty, so the raised view shows nothing the archive's frames lack (it
only loses the top two rows); it isn't kept as entries of its own.

### Dot I Love Me

36 pictures at `0x1824`, one after another, 192 bytes each. After the title
the screen is blank; each press of A shows the next picture (`0x013`, 1–36,
back to 1 after the last), held until the next press. They're "Dot I Love Me:
picture 01" to "36", in that order.

## Save icons

Each program's header carries its own colour icon for the Dreamcast's file
menu, imported from the disc: "VMChan" (both sets have the same icon) and
"Dot I Love Me".
