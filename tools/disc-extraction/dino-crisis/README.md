# Dino Crisis

Dump: `Dino Crisis (Japan)` (Redump, `.cue` and three `.bin` tracks;
T-1220M V1.000).

What the script found is written up in the game's notes,
[`content/games/dino-crisis.md`](../../../content/games/dino-crisis.md).

## Run

```sh
DUMP="path/to/Dino Crisis (Japan)"
OUT=/tmp/dino-crisis
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN
python3 -E vmu.py $OUT/files $OUT/out     # screens, pieces, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm icons:import $OUT/out/sprites        # after the inbox: they name its screens
```

Run the script from this folder; it needs Pillow.
