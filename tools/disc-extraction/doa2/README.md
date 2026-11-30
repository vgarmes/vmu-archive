# Dead or Alive 2

Dump: `Dead or Alive 2 (Japan)` (Redump, `.cue` and three `.bin` tracks;
T-3602M V1.001).

What the script found is written up in the game's notes,
[`content/games/dead-or-alive-2.md`](../../../content/games/dead-or-alive-2.md).

## Run

```sh
DUMP="path/to/Dead or Alive 2 (Japan)"
OUT=/tmp/dead-or-alive-2
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the seven screens, Ups save icon, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves/ups
```

Run the script from this folder; it needs Pillow. It also checks that the
archive's main save icon is the one in the program.
