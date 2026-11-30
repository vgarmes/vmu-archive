# Cannon Spike

Dump: `Cannon Spike (Europe)` (Redump, `.cue` and three `.bin` tracks;
T-46601D-05 V1.000).

What the script found is written up in the game's notes,
[`content/games/cannon-spike.md`](../../../content/games/cannon-spike.md).

## Run

```sh
DUMP="path/to/Cannon Spike (Europe)"
OUT=/tmp/cannon-spike
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the four screens, contact sheet
pnpm icons:import $OUT/out/inbox
```

Run the script from this folder; it needs Pillow. `1ST_READ.BIN` is laid out
for `0x0C010000`, so `../common/sh4.py` and `find_code.py`, which assume
`0x8C010000`, print addresses with `8C` where the program's own say `0C`. The
script also checks the archive's save icon against the program.
