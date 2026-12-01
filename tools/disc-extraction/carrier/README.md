# Carrier

Dump: `Carrier (Europe) (En,Fr,De,Es)` (Redump, `.cue` and three `.bin`
tracks; T-44901D-50 V1.001). `Carrier (Japan)` (T-5701M V1.003) was
compared with it by hand and has the same art; the script doesn't read it.

What the script found is written up in the game's notes,
[`content/games/carrier.md`](../../../content/games/carrier.md).

## Run

```sh
DUMP="path/to/Carrier (Europe) (En,Fr,De,Es)"
OUT=/tmp/carrier
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN /ICONDATA.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the screens, the heart monitor, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm icons:import $OUT/out/sprites        # the monitor's labels, which name its screens
```

Run the script from this folder; it needs Pillow. It also checks the archive's
title screen against the disc (it was inverted, and the inbox's title replaces
it) and the save icon against `ICONDATA.BIN`.
