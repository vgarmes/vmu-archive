# F355 Challenge

Dump: `F355 Challenge (Japan)` (Redump, `.cue` and three `.bin` tracks;
HDR-0100 V1.003).

What the script found is written up in the game's notes,
[`content/games/f355-challenge.md`](../../../content/games/f355-challenge.md).

## Run

```sh
DUMP="path/to/F355 Challenge (Japan)"
OUT=/tmp/f355-challenge
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the logo, course save icons, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the script from this folder; it needs Pillow. `1ST_READ.BIN` is laid out
for `0x0C010000`, so `../common/sh4.py` and `find_code.py`, which assume
`0x8C010000`, print addresses with `8C` where the program's own say `0C`. The
script also checks the archive's four save icons from dumped saves against
the program, and writes only the icons the archive lacks.
