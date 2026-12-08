# Choukou Senki Kikaioh

Scripts: `tools/disc-extraction/kikaioh/`.

Dumps:

- Redump `Choukou Senki Kikaioh (Japan)` (`.cue`), T-1206M, V1.003, dated
  1999-11-18 in its IP.BIN. The archive files it under Tech Romancer, its US
  and European title.
- Redump `Tech Romancer (Europe)` (`.cue`), T-7009D-50, V1.002, dated
  2000-05-11: Tech Romancer Mini, the English Kikaioh Mini (see below).
- Redump `Choukou Senki Kikaioh for Matching Service (Japan)`, checked
  against the first: its `/GAME/KIKAIOH.BIN` is the same size and all 29
  Kikaioh Mini screens extracted from it are already in the archive, pixel
  for pixel, and its `1ST_READ.BIN` holds the same two screens, byte for
  byte (`0x2A0` and `0x360` after its save descriptor, ｷｶｲｵｰﾈｯﾄｾｰﾌﾞﾃﾞｰﾀ:
  this release saves to a file of its own). It adds nothing here.

The game's own two screens carry the Japanese logo, and most of Kikaioh Mini's
screens have Japanese text, so those get `ntsc-j`. Kikaioh Mini's screens in
English (the Capcom logo, the copyright, the money won) get no region, and
neither do Tech Romancer Mini's, which are English, nor the minigames' art.

## What's on the disc

`1ST_READ.BIN` (loading at `0x8C010000`) holds the save file's descriptor at
`0x8C160CE8`: its VMS description, ｷｶｲｵｰ ｾｰﾌﾞﾃﾞｰﾀ, its Dreamcast one,
キカイオー　セーブデータ, then two screens of 192 bytes stored upright in the
archive's own encoding (1 bit per pixel, high bit first).

| Screen | Address      | Archive entry |
| ------ | ------------ | ------------- |
| Logo   | `0x8C160D28` | Title screen  |
| ACCESS | `0x8C160DE8` | Access        |

`0x8C014066` sends one of them to every VMU (ports A to D, both slots): the logo
when its first argument is 0, ACCESS otherwise. `0x8C0141B8` does the same for
one VMU. Both have many callers in the save and load code, so both screens are
shown. Nothing animates.

## Save icons

Both save icons in the archive came from US saves, and both are on this disc
byte for byte, palette included:

- the save file's (`ROMANCER DATA`; `KIKAIOH__DAT` in Japan) at `0x8C160AC8`
  in `1ST_READ.BIN`, right before the descriptor above;
- Kikaioh Mini's three frames at `0x260` in `/GAME/KIKAIOH.BIN`, in the VMS
  header of the minigame (`TECHROMANCER` in the US, `KIKAIOH___VM` here).

So the Japanese release writes the same icons.

## Kikaioh Mini

The game carries a VMU game, キカイオー ミニ (Kikaioh Mini, Tech Romancer Mini in
the US), in its own file, `/GAME/KIKAIOH.BIN`: a whole VMU program of 63341
bytes, with its VMS header at `+0x200`, that the game writes to the memory card
as `KIKAIOH___VM`. It has three games, Love & Punch, Mugen Gattai!! (夢幻合体!!)
and Janken Fight! (じゃんけんファイト!), and keeps your money (G) and high
scores. It is Capcom's Power Stone Mini engine: the same timer setup, the same
drawing routines, and two screens pixel for pixel the same as other Capcom
games' (the Capcom logo is Power Stone Mini's, the low battery CAUTION is
Marvel vs. Capcom 2's), so those two aren't stored twice.

Addresses below are offsets into the program, which is how the VMU's CPU sees
its flash. All the art is plain 1 bit per dot, high bit first, upright.

### Screens

The program draws whole screens two ways, both taking the art's address in
TRH:TRL: `0x0DC3` copies 192 bytes straight to the LCD, and `0xAE57` copies
them into a 192-byte buffer in work RAM that is then sent to the LCD.
`0xAE57` is a case of `0xA8F7`, which copies any width and height into that
buffer (`0xA92A` ORs, `0xA95F` ANDs, for sprites with masks).

| Shows                         | Address  | Drawn by |
| ----------------------------- | -------- | -------- |
| CAUTION (replace the battery) | `0xA81D` | `0x0DC3` |
| CAPCOM                        | `0x8CC8` | `0x0DC3` |
| © CAPCOM 2000                 | `0x8D88` | `0x0DC3` |
| Title (a strip, see below)    | `0x8BE4` | `0x0DC3` |
| GREAT!! 5000G GET!            | `0x4421` | `0x0DC3` |
| TOTAL … G GET!!               | `0x44E1` | `0x0DC3` |
| … G GET!!                     | `0x5AF0` | `0xAE57` |
| GREAT!! 10000G GET!           | `0x5BB0` | `0xA8F7` |
| Money held (現在の所持金)     | `0x9CF0` | `0xAE57` |
| High score: Love & Punch      | `0x9880` | `0xAE57` |
| High score: Mugen Gattai!!    | `0x9940` | `0xAE57` |
| High score: Janken Fight!     | `0x9A00` | `0xAE57` |

The money and score screens are drawn with their numbers left blank; the game
writes the digits over them.

The title: `0x12B9` shows the 192 bytes at `0x8BE4`, then `0x12CF` moves the
start down a row (6 bytes) a tick until it reaches `0x8C08`, six rows on, and
waits there for A and B. The logo rises and PRESS: A+B comes up under it. The
archive keeps the seven positions as frames, the last held for the playback's
sake (the game holds it until you press A and B).

The rules: `0x1D49` picks one of three lists of big-endian pointers ended by a
0 byte (`0x9E40`, `0xA149`, `0xA390`) and shows a page a button press. Love &
Punch has 4 pages, Mugen Gattai!! 3, Janken Fight! 6, stored back to back after
their lists.

### The main menu

The menu is built in the work RAM buffer (`0x134E`): `0x1424` copies the
メニュー header (48x8, `0x8E48`) to rows 0 to 7, `0x1451` copies rows 2 to 20 of
the selected item to rows 10 to 28, `0x1487` ORs a frame (40x24, `0x8E78`) over
rows 8 to 31, and `0x14EA` puts an arrow (8x24) in the right-hand column. The
four items are 40x24 each, one under the next from `0x8F38` (a fifth copy of the
first closes the loop), and moving between them slides that strip 2 rows a tick
(`0x156F`). The archive has the four resting screens. Resting, the arrow steps
through `0x8EF0`, `0x8F08`, `0x8F20` and back to the first every 7 ticks: the
menu adds 1 to a counter each tick and the arrow routine adds 1 more when it
runs, every eighth count.

### Timing

Estimated, as for Power Stone Mini: timer 0's high byte (prescaler `0xF5`,
reload `0xF8`, set at `0x1134`) interrupts about 62 times a second if it counts
the 32.768 kHz crystal's cycle clock, and the main loop (`0x11AE`) wakes on its
handler (`0x0052`). So a tick is taken as 16 ms.

### Not yet extracted

The Japanese sub-menus and start menu (the mini ゲーム, ハイスコア and サウンド
headers, スタート and アソビカタ) and any minigame art whose Japanese version
differs: the archive has these from Tech Romancer Mini, in English. The two
programs' code is the same up to the art, but for the art's addresses, so the
English program's routines (below) find them; from `0x49F0` on the Japanese
program's art is laid out differently.

## Tech Romancer Mini

The European disc's `/GAME/ROMANCER.BIN` (VMS description ROMANCER MINI,
TECH ROMANCER MINI after it), 63281 bytes, is Kikaioh Mini in English, its
minigames renamed Love & Punches, Phantasm Unit and Rock-Paper-Scissors.
Script: `tools/disc-extraction/kikaioh/mini_eu.py`; addresses below are
offsets into this program. The code is the Japanese program's, at the same
addresses, but for the art's addresses it loads; the art itself is laid out
again, so its addresses differ. The general drawing routine mini.py calls
`0xA8F7` is at `0xA8D1` here (`0xA904` ORs, `0xA939` ANDs).

### Screens and menus

The title (`0x8BBE`, risen 6 rows as in Japan), CAUTION (`0xA7F7`), money
(`0x9CCA`), the three high scores (`0x985A`, `0x991A`, `0x99DA`) and the
rules, through lists at `0x9E1A`, `0xA123` and `0xA36A` (4, 3 and 6 pages:
RULES, TIP, CTRL. and POINT pages). The CAPCOM and copyright screens and the
minigames' result screens are the Japanese program's pixels.

The menus are built by the routines the main menu uses (see above): header
`0x8E22`, frame `0x8E52`, arrows `0x8ECA`, `0x8EE2`, `0x8EFA`, items PLAY
GAME, HISCORES, EARNINGS and SOUND from `0x8F12`. The sub-menus:

| Menu      | Built by | Header   | Items                                      |
| --------- | -------- | -------- | ------------------------------------------ |
| Hi-scores | `0x15F6` | `0x982A` | the minigames, by `0x1D`, or locked        |
| Mini game | `0x187A` | `0x916A` | the minigames, or locked; pictures swap in |
| Sound     | `0x1770` | `0x9A9A` | ON `0x9ACA`, OFF `0x9B42`, by `0x26`       |

The minigames' items are `0x919A`, `0x9212` and `0x928A`; a minigame not yet
opened (`0x3D` counts the open ones) shows the locked `?` (`0x97B2`) instead.
On the Mini game menu an open minigame's item swaps with its picture
(`0x964A`, `0x96C2`, `0x973A`) every 91 ticks (`0x1924`: `0x1A` counts 90
down), a multiple of the arrow's 7, so the archive keeps 52 arrow steps, after
which both are back where they started.

Picking a minigame opens its start menu (`0x1A44`): `0x1A95` copies the
minigame's item (40x24) to rows 0 to 23, `0x1ACA` the top 5 rows of START
(`0x9D8A`) or GUIDE (`0x9DBA`) to rows 24 to 28, `0x1AF7` ORs a frame
(`0x9C32`, 40x19) over rows 13 to 31 and `0x1B36` an arrow (8x19: `0x9C91`,
`0x9CB7`, `0x9CA4`) in their last byte. The item swaps with its picture as on
the Mini game menu.

### The minigames' art

Kept as sprites, each set of same-size frames one under the next in the
game's order; a masked sprite (rows of mask bytes then image bytes, `and
mask; or image`) has its mask as a sprite of its own, lit where the sprite is
opaque. `mini_eu.py` checks every pointer table it reads against the bytes.

Rock-Paper-Scissors (Janken Fight!, run from `0x7FD2`) draws into the work
RAM buffer; `0xA9A6` reads entry ACC of the pointer table at `[0x8B:0x8A]`.

- The fighters standing, two frames each (toggled every 4 ticks by
  `0xAF65`), facing right (tables `0x4A0E`, `0x4A1E`) and left (`0x4A2E`,
  `0x4A3E`), 24x32.
- Their poses, picked by `0xC3` and `0xC4` (`0xABD1`): attacking (`0x4AC6`,
  `0x4AF6`; 40 wide for the second, third, fifth, sixth and eighth fighter,
  32 for the rest, `0xAC7C`), guarding (`0x4AD6`, `0x4B06`, 32x32) and
  dazed (`0x4AE6`, `0x4B16`, 24x32) with stars over them (`0x7F8A`, its mask
  a bitmap of its own at `0x7F9A`, ANDed first). Each fighter's two copies
  are stored one after the other.
- Who won and who lost (`0x4A4E`, `0x4A5E`, 32x32): the eighth fighter's are
  whole screens (`0xAE1B`), kept as screens.
- The hands (`0x49F0`: rock, scissors, paper and a fourth, the super move),
  slid in by `0xAE4A`; the fighters' names (`0x49F8`, 32x8), the countdown
  (`0x4A96`), the VS plate (`0x4EDE`) and the 20 stage numbers after it
  (`0x4A6E`, 24x10), WIN!, LOSE and GAME OVER (`0x4A08`, 48x7), CONTINUE and
  EXIT (`0x5A66`, 40x20), the cursor (`0x4C16`), the score digits (`0x4A9E`,
  16x8, dark on lit) and the digits written over G GET!! (`0x4AB2`, 8x8).

Phantasm Unit (Mugen Gattai!!, run from `0x1D79`) builds each frame in a
buffer of its own, 8 bytes a row, and sends bytes 1 to 6 of rows 8 to 39.

- The ship (table `0x33D1`), its partner (`0x3561`), the explosion
  (`0x30C1`) and six objects (`0x3BA1`, `0x3AB1`, `0x39C1`, `0x38D1`,
  `0x37E1`, `0x36F1`, picked by their type byte from `0xB4` and its bit 7),
  all masked, each through a table of 8 copies pre-shifted 0 to 7 dots for
  the game to pick by x & 7. Every copy was checked to be the first shifted;
  only the first is kept.
- The walls (`0x2C11`, 16x64), read from the bottom up: screen row r is row
  `(0x94 - r) & 63`, so they scroll as `0x94` rises. Kept as stored.
- The banners, copied to rows 13 to 19 by `0x2F1B`: two lives, one life,
  TIME OVER, START, GAME OVER and STAGE 1 to 5 (`0x8A8E`).
- The stage clear: `0x2034` shows the 8 screens of table `0x3C91`, a tick
  each, `0x20FB` sending their top 26 rows and the bottom 6 from `0x3D3D`
  (SYNC); then `0x2098` and `0x20AF` swap `0x42A1` and `0x4361` every 8
  ticks (G GET!!). Both are kept as screens as shown, and the 8 as stored as
  a sprite: they're stored back to back in reverse, and the rows never drawn
  from 7 of them still say シンクロ率, the Japanese for sync rate.
- The timer's digits (4x5 in a nibble, tens ORed and ones copied into one
  byte), the sync gauge's marks (`0x45CB`, 0 to 100), the result digits
  (`0x465B`, `0x4697`), the total's (`0x46D3`) and the block `0x25DB` moves
  round the screen's edge between stages (`0x26D3`).

Love & Punches (run from `0xB193`) draws straight to the LCD, in two 24x32
windows (`0xB4BF` right, `0xB5A3` left). `0xBBBD` picks one of 5 faces, each
6 sequences (table `0xBBFD`), lists of frames ended by 0 whose ninth is the
face to hit. Each face is stored as 7 frames, a strip, 7 more and two sets of
5; the strip (24x92) holds the blank face every sequence starts and ends on
(rows 0 to 31) and the face to hit (rows 32 to 63), and two sequences scroll
through it 4 rows a tick. The archive keeps each face's 24 frames as one
sprite and its strip as another. Then KISS and PUNCH (`0xF2E9`, `0xF349`: KISS
is right for the first face, PUNCH for the others, `0xB872`), GET READY, GO!
and TIME OVER (48x12), the result screens (`0xF481`, `0xF541`, kept as
screens), and the timer's, score's and popups' digits (the popups' 4x8 in a
nibble: 0 to 9, blank, + and −).

Shared: the small digits (4x5 in a nibble) of the money screen, the high
scores and the Rock-Paper-Scissors list, right half (table `0x7FBE`) and
left (`0x7FAA`).

### Never drawn

Nothing loads or points at these, here or (at `+0x26`) in the Japanese
program: 8x8 digits (`0x88E2`), and from `0x8932`, filling the space up to
the stage banners' table exactly, a メニュー header, a menu box reading
ミニゲームで遊ぶ (play a minigame), a 24x18 explosion and READY (48x8). The
explosion and its mask are Power Stone Mini's, pixel for pixel, so the
archive keeps them there; the rest are tagged unused.
