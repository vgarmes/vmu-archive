"""What the European disc changes in Dino Crisis's VMU art.

    python3 eu.py <folder with the Japanese 1ST_READ.BIN> <folder with the European one> <out dir>

Writes <out>/inbox/ (the status screen with the European pieces, for
`pnpm icons:import`), <out>/sprites/ (the pieces the European program has and
the Japanese one doesn't, imported after the inbox) and <out>/contact-sheet.png.

Redump `Dino Crisis (Europe)` (T-7019D-05 V1.000). It finds the European copy
of the drawing function and checks that it's the Japanese one with only its
addresses moved, maps each address it uses to the Japanese one, and then
checks that every image is the same except the pieces with text. See
content/games/dino-crisis.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import vmu
from vmu import LOAD, image, piece, sid, write

JS, JE = vmu.DRAW, 0x8C026618  # the Japanese function, to its last literal
EU_DRAW = 0x8C0232B0
# The pieces with text, by table entry, and the two drawn by address.
# Titles the Japanese pieces already use get "(English)".
TEXT = {19: 'Slug (English)', 20: 'Anaesthetic dart (S)', 21: 'Anaesthetic dart (M)',
        22: 'Anaesthetic dart (L)', 23: 'Poison dart', 24: '9mm (English)', 26: 'Grenade (English)',
        27: 'Heat (English)'}


def decoded(b, a, n):
    """The function's instructions, with each PC-relative load's value."""
    out = []
    for k in range(0, n, 2):
        o = a - LOAD + k
        w = b[o] | b[o + 1] << 8
        if w >> 12 == 0xD:
            lit = (o & ~3) + 4 + (w & 0xFF) * 4
            out.append(('long', (w >> 8) & 15, struct.unpack_from('<I', b, lit)[0]))
        elif w >> 12 == 0x9:
            lit = o + 4 + (w & 0xFF) * 2
            out.append(('word', (w >> 8) & 15, b[lit] | b[lit + 1] << 8))
        else:
            out.append(w)
    return out


def relocation(jp, eu):
    """JP address -> EU address for everything the drawing function loads."""
    pool = set()
    for k in range(0, JE - JS, 2):
        o = JS - LOAD + k
        w = jp[o] | jp[o + 1] << 8
        if w >> 12 == 0xD:
            lit = LOAD + (o & ~3) + 4 + (w & 0xFF) * 4
            pool |= {lit, lit + 2}
        elif w >> 12 == 0x9:
            pool.add(LOAD + o + 4 + (w & 0xFF) * 2)
    a, b = decoded(jp, JS, JE - JS), decoded(eu, EU_DRAW, JE - JS)
    moved = {}
    for k, (x, y) in enumerate(zip(a, b)):
        if JS + 2 * k in pool:
            continue
        if isinstance(x, tuple) and isinstance(y, tuple) and x[:2] == y[:2]:
            if x[0] == 'word':
                assert x == y, (hex(JS + 2 * k), x, y)  # small constants: offsets and sizes
            else:
                assert moved.setdefault(x[2], y[2]) == y[2]
        else:
            assert x == y, (hex(JS + 2 * k), x, y)
    return moved


def main(jp_dir, eu_dir, out):
    jp = (Path(jp_dir) / '1ST_READ.BIN').read_bytes()
    eu = (Path(eu_dir) / '1ST_READ.BIN').read_bytes()
    vmu.check_program(jp)
    assert b'pdLcd Ver 1.04' in eu
    moved = relocation(jp, eu)
    assert len(vmu.literal_loads(eu, EU_DRAW)) == 1  # called from one place, as in Japan
    # the table: the function loads it at several entries; any one gives its start
    starts = {moved[a] - (a - vmu.TABLE) for a in moved if vmu.TABLE <= a < vmu.TABLE + 4 * vmu.TABLE_LEN}
    assert len(starts) == 1
    table_eu = starts.pop()
    same, changed = [], []
    for i in range(vmu.TABLE_LEN):
        j, e = image(jp, vmu.table(jp, i)), image(eu, vmu.table(eu, i, table_eu))
        (same if j == e else changed).append(i)
    assert changed == sorted(TEXT) + [28], changed  # 28 repeats 26
    by_address = {}
    for name in ('TITLE', 'REGINA', 'STRIPE', 'GAME_OVER', 'NOKORI', 'NO_AMMO', 'EMPTY_BAR'):
        a = getattr(vmu, name)
        by_address[name] = moved[a]
        if (image(jp, a) == image(eu, moved[a])) != (name not in ('NOKORI', 'NO_AMMO')):
            raise AssertionError(name)
    # the memory card icon and the save icon, unchanged
    assert vmu.at(jp, vmu.MONO_ICON, 128) in eu
    assert vmu.at(jp, vmu.SAVE_PALETTE, 32 + 512) in eu

    out = Path(out)
    sheet = []
    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    title = 'Status screen (English)'
    s = vmu.status_screen(eu, **vmu.EXAMPLE, table_at=table_eu, nokori=by_address['NOKORI'])
    write(inbox, sid(title), s.image(), dict(title=title, **vmu.GAME, tags=[]))
    sheet.append((title, s.image()))
    print(f'-> {sid(title)}')

    folder = out / 'sprites'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    pieces = [(name, vmu.table(eu, i, table_eu)) for i, name in sorted(TEXT.items())]
    pieces += [('Count', by_address['NOKORI']), ('No ammo (English)', by_address['NO_AMMO'])]
    for name, a in pieces:
        im = piece(image(eu, a))
        meta = dict(title=name, **vmu.GAME, sprite=True, source=dict(file='/1ST_READ.BIN', offset=a - LOAD), tags=[])
        write(folder, sid(name) + '-sprite', im, meta)
        sheet.append((name, im))
        print(f'{a:#x} -> {sid(name)}-sprite')

    scale, cols = 3, 4
    cw, ch = vmu.W * scale + 24, vmu.H * scale + 30
    rows = (len(sheet) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw + 16, 40 + rows * ch), '#f5f2e9')
    draw = ImageDraw.Draw(im)
    draw.text((16, 12), 'Dino Crisis (Europe): 1ST_READ.BIN, what differs', fill='black')
    for k, (name, pic) in enumerate(sheet):
        x, y = 16 + k % cols * cw, 40 + k // cols * ch
        im.paste(pic.convert('RGB').resize((pic.width * scale, pic.height * scale), Image.NEAREST), (x, y))
        draw.text((x, y + pic.height * scale + 4), name, fill='black')
    im.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
