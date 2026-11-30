# Capcom vs. SNK 2

Dump: `Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan)` (Redump, `.cue`
and three `.bin` tracks; T-1249M V1.001). The game came out in Japan alone,
so everything from it is `ntsc-j`.

What the script found is written up in the game's notes,
[`content/games/capcom-vs-snk-2.md`](../../../content/games/capcom-vs-snk-2.md).

## Run

```sh
DUMP="path/to/Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan)"
OUT=/tmp/cvs2
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # screens, save headers, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the script from this folder; it needs Pillow. OK! and ERROR! are the same
as Super Puzzle Fighter II X's, so the importer skips them; the System and
Replay file icons are already in the archive and are skipped too.
