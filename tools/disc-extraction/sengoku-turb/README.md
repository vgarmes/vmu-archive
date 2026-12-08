# Sengoku Turb: Fanfan I Love Me Dunce-doublentendre

Dump: `Sengoku Turb - Fanfan I Love Me Dunce-doublentendre (Japan)` (Redump,
`.cue` and five `.bin` tracks). The game came out in Japan alone, so
everything from it is `ntsc-j`.

What the scripts found is written up in the game's notes,
[`content/games/sengoku-turb-fanfan-i-love-me-dunce-doublentendre.md`](../../../content/games/sengoku-turb-fanfan-i-love-me-dunce-doublentendre.md).

## Run

```sh
DUMP="path/to/Sengoku Turb - Fanfan I Love Me Dunce-doublentendre (Japan)"
OUT=/tmp/sengoku-turb
python3 -E ../common/disc.py "$DUMP" $OUT/files /VMCHAN/DAT/VMC_SET1._VM \
    /VMCHAN/DAT/VMC_SET2._VM /USERDOT/DAT/DOTILOVE._VM /1ST_READ.BIN /BKTB.BIN \
    /CAMERA.BIN /RACE.BIN /USERDOT.BIN /VMCHAN.BIN /ZERO.BIN
python3 -E vmu.py $OUT/files $OUT/out     # the VMU programs' screens, the programs as saves
python3 -E modules.py $OUT/files $OUT/out # the game's own screens, from its modules
python3 -E prep.py $OUT/out $OUT/inbox    # sidecars for the importer
pnpm icons:import $OUT/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the Python scripts from this folder.
