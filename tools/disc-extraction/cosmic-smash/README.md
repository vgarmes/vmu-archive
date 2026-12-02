# Cosmic Smash

Dump: `Cosmic Smash (Japan)` (Redump, `.cue` and three `.bin` tracks;
HDR-0176 V1.000).

What the script found is written up in the game's notes,
[`content/games/cosmic-smash.md`](../../../content/games/cosmic-smash.md).

## Run

```sh
DUMP="path/to/Cosmic Smash (Japan)"
OUT=/tmp/cosmic-smash
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN /APP.NIB
python3 -E vmu.py $OUT/files $OUT/out     # the screen, the save's header, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the script from this folder; it needs Pillow. It reads `APP.NIB` only to
check that it doesn't use the VMU code.
