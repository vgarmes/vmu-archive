# Yu Suzuki Game Works Vol. 1

Dump: `Yu Suzuki Game Works Vol. 1 (Japan)` (Redump, `.cue` and six `.bin`
tracks; 610-8099 V1.002).

Its menu carries Shenmue II's VMU and save code and a version of its VMU art,
so nothing from it is in the archive as a game of its own: what the script
found is written up in Shenmue II's notes,
[`content/games/shenmue-ii.md`](../../../content/games/shenmue-ii.md#yu-suzuki-game-works-vol-1).

## Run

```sh
DUMP="path/to/Yu Suzuki Game Works Vol. 1 (Japan)"
OUT=/tmp/game-works
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN /MISC/COLD.BIN
python3 -E vmu.py $OUT/files $OUT/out     # each screen and save icon against the archive
```

Run the script from this folder; it needs Pillow and reads `COLD.BIN` with
`../shenmue2/vmu.py`. It imports nothing: it prints which archive entry each
screen and save icon is, and draws the two screens the archive lacks on
`$OUT/out/contact-sheet.png`.
