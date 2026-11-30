# Marvel vs. Capcom

Dumps: `Marvel vs. Capcom - Clash of Super Heroes (Japan)` (T-1202M V1.003)
and `(Europe)` (T-7002D-50 V1.000), Redump, each a `.cue` and three `.bin`
tracks. The boot file is `/0.BIN`.

What the script found is written up in the game's notes,
[`content/games/marvel-vs-capcom.md`](../../../content/games/marvel-vs-capcom.md).

## Run

```sh
JP="path/to/Marvel vs. Capcom - Clash of Super Heroes (Japan)"
EU="path/to/Marvel vs. Capcom - Clash of Super Heroes (Europe)"
OUT=/tmp/mvc
python3 -E ../common/disc.py "$JP" $OUT/Japan /0.BIN
python3 -E ../common/disc.py "$EU" $OUT/Europe /0.BIN
python3 -E vmu.py $OUT/Japan $OUT/Europe $OUT/out    # five screens, save icon, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the script from this folder; it needs Pillow. It checks both programs and
stops if their art differs.
