# Hanagumi Taisen Columns 2

Dump: `Sakura Taisen - Hanagumi Taisen Columns 2 (Japan)` (Redump, `.cue` and
three `.bin` tracks). The game came out in Japan alone, so everything from it
is `ntsc-j`.

What the script found is written up in the game's notes,
[`content/games/hanagumi-taisen-columns-2.md`](../../../content/games/hanagumi-taisen-columns-2.md).

## Run

```sh
DUMP="path/to/Sakura Taisen - Hanagumi Taisen Columns 2 (Japan)"
OUT=/tmp/hanagumi-columns-2
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN /SYSCG.RQL \
  /COLUMNS.INI /DPWWW/HANA2PZL.VMS /DPWWW/HANA2PZL.VMI
python3 -E vmu.py $OUT/files $OUT/out     # screens, puzzle save, contact sheet
pnpm icons:import $OUT/out/inbox
pnpm saveicons:import $OUT/out/saves
```

Run the script from this folder; it needs Pillow. It also checks the
archive's System file icon against `SYSCG.RQL`.
