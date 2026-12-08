# Choukou Senki Kikaioh

Dumps: Redump `Choukou Senki Kikaioh (Japan)` (`.cue`), T-1206M, V1.003, and
Redump `Tech Romancer (Europe)` (`.cue`), T-7009D-50, V1.002. The archive files
both under Tech Romancer.

- `vmu.py` decodes the game's two screens from the Japanese `1ST_READ.BIN`.
- `mini.py` extracts Kikaioh Mini, the VMU game in the Japanese
  `/GAME/KIKAIOH.BIN`, and its screens.
- `mini_eu.py` extracts Tech Romancer Mini, the same game in English, from the
  European `/GAME/ROMANCER.BIN`: its screens and menus, and the minigames' art
  as sprites. It imports `mini.py`'s helpers.

What the scripts found is written up in the game's notes,
[`content/games/tech-romancer.md`](../../../content/games/tech-romancer.md).

## Run

```sh
DUMP="path/to/Choukou Senki Kikaioh (Japan)"
OUT=/tmp/kikaioh
python3 -E ../common/disc.py "$DUMP" $OUT/files /1ST_READ.BIN /GAME/KIKAIOH.BIN
python3 -E vmu.py $OUT/files/1ST_READ.BIN $OUT/main
python3 -E mini.py $OUT/files/GAME/KIKAIOH.BIN $OUT/mini
pnpm icons:import $OUT/main/inbox
pnpm icons:import $OUT/mini/inbox

DUMP="path/to/Tech Romancer (Europe)"
python3 -E ../common/disc.py "$DUMP" $OUT/eu /GAME/ROMANCER.BIN
python3 -E mini_eu.py $OUT/eu/GAME/ROMANCER.BIN $OUT/mini-eu
pnpm icons:import $OUT/mini-eu/inbox
```

Run the Python scripts from this folder.
