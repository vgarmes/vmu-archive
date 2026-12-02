# Dino Crisis

Dumps: `Dino Crisis (Japan)` (Redump, `.cue` and three `.bin` tracks;
T-1220M V1.000) and `Dino Crisis (Europe)` (T-7019D-05 V1.000), whose
differences `eu.py` pulls out.

What the script found is written up in the game's notes,
[`content/games/dino-crisis.md`](../../../content/games/dino-crisis.md).

## Run

```sh
JP="path/to/Dino Crisis (Japan)"
EU="path/to/Dino Crisis (Europe)"
OUT=/tmp/dino-crisis
python3 -E ../common/disc.py "$JP" $OUT/jp /1ST_READ.BIN
python3 -E ../common/disc.py "$EU" $OUT/eu /1ST_READ.BIN
python3 -E vmu.py $OUT/jp $OUT/out             # screens, pieces, contact sheet
python3 -E eu.py $OUT/jp $OUT/eu $OUT/out-eu    # what the European disc changes
pnpm icons:import $OUT/out/inbox
pnpm icons:import $OUT/out-eu/inbox
pnpm icons:import $OUT/out/sprites             # after both inboxes: they name their screens
pnpm icons:import $OUT/out-eu/sprites
```

Run the scripts from this folder; they need Pillow.
