# Gunbird 2

Dump: `Gunbird 2 (Europe)` (Redump, `.cue` and three `.bin` tracks;
T-7018D-50 V1.000).

What the script found is written up in the game's notes,
[`content/games/gunbird-2.md`](../../../content/games/gunbird-2.md).

## Run

```sh
DUMP="path/to/Gunbird 2 (Europe)"
OUT=/tmp/gunbird-2
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the three screens, contact sheet
pnpm icons:import $OUT/out/inbox
```

Run the script from this folder; it needs Pillow. It also checks the
archive's save icon against the program.
