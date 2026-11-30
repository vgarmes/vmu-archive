# Shenmue II

Dumps: `Shenmue II v1.003 (2001)(Sega)(JP)(Disc 1 of 4)[!][3MM1]` (`.gdi`) and
`Shenmue II (Europe) (En,Fr,De,Es) (Disc 1)` (Redump, `.cue` and six `.bin`
tracks; MK-51184-50 V1.001). The VMU art is on disc 1 of each. `prep.py` gives
the Japanese disc's memory card messages region `ntsc-j` and the European
disc's `pal`; the screens both share get none.

What the scripts found is written up in the game's notes,
[`content/games/shenmue-ii.md`](../../../content/games/shenmue-ii.md).

## Run

The same for either disc:

```sh
DUMP="path/to/Shenmue II (Europe) (En,Fr,De,Es) (Disc 1)"
OUT=/tmp/shenmue2
python3 -E ../common/disc.py "$DUMP" $OUT/files /MISC/COLD.BIN
python3 -E vmu.py $OUT/files/MISC/COLD.BIN $OUT/out    # screens, sprites, manifest, contact sheet
python3 -E prep.py $OUT/out $OUT/inbox                 # anything new, ready to import
pnpm icons:import $OUT/inbox
```

Run the Python scripts from this folder.
