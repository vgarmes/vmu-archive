"""Pull Dino Crisis's VMU screens and the pieces it builds screens from out of its program.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (the whole screens as PNGs, dark = lit, with sidecars, for
`pnpm icons:import`), <out>/sprites/ (the smaller pieces, imported after the
inbox, since they name the screens they're drawn on) and <out>/contact-sheet.png.

Redump `Dino Crisis (Japan)` (T-1220M V1.000). 1ST_READ.BIN loads at
0x8C010000. Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/dino-crisis.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x8C010000
W, H = 48, 32
GAME = dict(game='Dino Crisis', publisher='Capcom', year=2000)
JP = dict(region='ntsc-j')

# DRAW (0x8C02554C), called once a frame from 0x8C0509A4, builds the screen in
# BUF (a byte a dot, 15 lit) and sends it through SEND. Images are a width
# byte, a height byte and a byte a dot; TABLE points at 41 of them.
DRAW, CALLER, SEND, BUF = 0x8C02554C, 0x8C0509A4, 0x8C160458, 0x8C249458
STATE, TABLE, TABLE_LEN = 0x8C2C719C, 0x8C12F01C, 41
# Images DRAW loads by their own address rather than through TABLE.
TITLE, REGINA, STRIPE = 0x8C12E416, 0x8C12EA18, 0x8C12C4EA
GAME_OVER, NOKORI, NO_AMMO, EMPTY_BAR = 0x8C12AA5A, 0x8C12A968, 0x8C12A17C, 0x8C12C368
# The ICONDATA_VMS writer (0x8C0151A0) runs only when ICON_FLAG is set; the
# start-up code clears it (0x8C014584) and nothing sets it.
ICON_WRITER, ICON_FLAG, MONO_ICON = 0x8C0151A0, 0x8C247D38, 0x8C12B960
# The colour save icon's palette and frame, as in the archive's dumped save.
SAVE_PALETTE, SAVE_FRAME = 0x8C0FDF18, 0x8C0FDF38


def off(a):
    return a - LOAD


def at(b, a, n):
    return b[off(a):off(a) + n]


def long(b, a):
    return struct.unpack_from('<I', b, off(a))[0]


def word16(b, a):
    return b[off(a)] | b[off(a) + 1] << 8


def literal_loads(b, value):
    out = []
    for o in range(0, len(b) - 1, 2):
        w = b[o] | b[o + 1] << 8
        if w >> 12 == 0xD:
            lit = (o & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + o)
    return out


def image(b, a):
    w, h = b[off(a)], b[off(a) + 1]
    return w, h, at(b, a + 2, w * h)


def table(b, i, at=TABLE):
    return long(b, at + 4 * i)


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    assert literal_loads(b, DRAW) == [CALLER]
    assert len(literal_loads(b, SEND)) == 2 and all(DRAW <= a < 0x8C026620 for a in literal_loads(b, SEND))
    # every image is whole: 15 and 0 only
    ptrs = [table(b, i) for i in range(TABLE_LEN)]
    for a in ptrs + [TITLE, REGINA, STRIPE, GAME_OVER, NOKORI, NO_AMMO, EMPTY_BAR]:
        w, h, px = image(b, a)
        assert 0 < w <= W and 0 < h <= H and set(px) <= {0, 15}, hex(a)
    assert ptrs[26] == ptrs[28]  # the grenade's name twice
    # the images DRAW loads by address are loaded inside DRAW
    for a in (TITLE, REGINA, STRIPE, GAME_OVER, NOKORI, NO_AMMO, EMPTY_BAR):
        assert literal_loads(b, a) and all(DRAW <= x < 0x8C026620 for x in literal_loads(b, a)), hex(a)
    # the offsets the draws use (see draw_* below)
    assert word16(b, 0x8C025A6C) == 384        # GAME OVER from row 8
    assert word16(b, 0x8C02593C) == 288 and word16(b, 0x8C02593E) == 1535  # stripe; turned-over stripe
    assert word16(b, 0x8C025F6A) == 480 and word16(b, 0x8C026072) == 480  # the digits' 480
    assert word16(b, 0x8C0261A8) == 384        # nokori from row 8
    assert word16(b, 0x8C0262E2) == 1152 and word16(b, 0x8C02641C) == 768  # health bar, VITALITY
    # the memory card icon: a 1-bit icon at +0x20, the save icon's palette and frame
    assert literal_loads(b, MONO_ICON) == [0x8C015216]
    assert literal_loads(b, SAVE_PALETTE) == [0x8C014796, 0x8C015226] and literal_loads(b, SAVE_FRAME) == [0x8C0147BC, 0x8C01522E]
    assert literal_loads(b, ICON_WRITER) == [0x8C024D20]
    assert sorted(literal_loads(b, ICON_FLAG)) == [0x8C014574, 0x8C024D18, 0x8C024D3C]
    assert at(b, 0x8C014576, 2) == bytes.fromhex('00e3') and at(b, 0x8C014584, 2) == bytes.fromhex('3220')  # mov #0,r3 ; mov.l r3,@r0


class Screen:
    """BUF as DRAW fills it, with the destination it carries between draws."""

    def __init__(self, fill=0):
        self.buf = bytearray([fill]) * (W * H)
        self.dest = 0

    def linear(self, img, start):
        """Most draws: the destination starts at `start` and steps by one."""
        w, h, px = img
        self.dest = start
        for v in px:
            self.buf[self.dest] = v
            self.dest += 1

    def lagged(self, img, after):
        """The weapon, digit and nokori draws store a dot, then work out the
        destination from that dot's row and column, so each dot goes where the
        one before it should have: one column left, column 0 to the place the
        previous draw left the destination."""
        w, h, px = img
        for r in range(h):
            for c in range(w):
                self.buf[self.dest] = px[r * w + c]
                self.dest = after(r, c, w)

    def turned(self, img):
        """The memory card screen's bottom stripe: rows from the bottom up."""
        w, h, px = img
        self.dest = 1535
        for r in range(h):
            for c in range(w):
                self.buf[self.dest] = px[r * w + (w - 1 - c)]
                self.dest -= 1

    def skip(self, n):
        self.dest += n

    def image(self):
        im = Image.new('1', (W, H), 1)
        im.putdata([0 if v & 8 else 1 for v in self.buf])
        return im


def status_screen(b, weapon, count, bar, table_at=TABLE, nokori=NOKORI):
    """State 3's screen (0x8C025C68 on): cleared, then, in the order drawn, the
    weapon's name, the count's three digits (or infinity), nokori, the health
    bar and VITALITY."""
    s = Screen()
    s.dest = 0
    t = lambda i: image(b, table(b, i, table_at))
    s.lagged(t(18 + weapon), lambda r, c, w: 48 * r + c)                                # 0x8C025D9E
    for k, digit in enumerate((count % 10, count % 100 // 10, count // 100)):           # 0x8C025E66, EF0, F86
        s.lagged(t(digit), lambda r, c, w, k=k: 480 + 48 * r - (k + 1) * w + c)
    s.lagged(image(b, nokori), lambda r, c, w: 384 + 48 * r + c)                        # 0x8C026098
    s.linear(t(11 + bar), 1152)                                                         # 0x8C02630A
    s.linear(t(16), 768)                                                                # 0x8C0263D4
    return s


def save_screen(b, status):
    """State 2 (0x8C02569E): cleared, the stripe, SAVE, ACCESS / COMPLETE! /
    ERROR!, and the stripe again turned over at the bottom."""
    s = Screen()
    s.linear(image(b, STRIPE), 0)
    s.skip(96)
    s.linear(image(b, table(b, 32)), s.dest)
    s.skip(96)
    s.linear(image(b, table(b, 29 + status)), s.dest)
    s.turned(image(b, STRIPE))
    return s


def game_over_screen(b):
    """State 6 (0x8C0259C8): every dot lit, then GAME OVER from row 8."""
    s = Screen(15)
    s.linear(image(b, GAME_OVER), 384)
    return s


def whole(b, a):
    w, h, px = image(b, a)
    assert (w, h) == (W, H)
    s = Screen()
    s.linear((w, h, px), 0)
    return s


def piece(img):
    w, h, px = img
    im = Image.new('1', (w, h), 1)
    im.putdata([0 if v & 8 else 1 for v in px])
    return im


def sid(title):
    import re
    t = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    return t if t.startswith('dino-crisis') else f'dino-crisis-{t}'


# The example status screen: the 9mm handgun with 15 rounds and full health.
EXAMPLE = dict(weapon=6, count=15, bar=0)

SCREENS = [  # (title, how it's made, extra sidecar fields)
    ('Dino Crisis title', lambda b: whole(b, TITLE), dict(tags=['logo'])),
    ('Regina', lambda b: whole(b, REGINA), {}),
    ('Status screen', lambda b: status_screen(b, **EXAMPLE), JP),
    ('DANGER! (starburst)', lambda b: whole(b, table(b, 34)), {}),
    ('DANGER! (boxed)', lambda b: whole(b, table(b, 35)), {}),
    ('Dinosaur head', lambda b: whole(b, table(b, 36)), {}),
    ('Pteranodon', lambda b: whole(b, table(b, 37)), {}),
    ('Dinosaur lunging', lambda b: whole(b, table(b, 38)), dict(unused=True)),
    ('Dinosaur head (side)', lambda b: whole(b, table(b, 39)), {}),
    ('Dinosaur roaring', lambda b: whole(b, table(b, 40)), {}),
    ('Saving', lambda b: save_screen(b, 0), {}),
    ('Save complete', lambda b: save_screen(b, 1), {}),
    ('Save error', lambda b: save_screen(b, 2), {}),
    ('Game over', game_over_screen, {}),
]

STATUS, SAVES = sid('Status screen'), [sid(t) for t in ('Saving', 'Save complete', 'Save error')]
# eu.py's status screen, with the European pieces: the rest is drawn on it alike
STATUS_EN = sid('Status screen (English)')
WEAPONS = ['SG', 'Slug', 'Anaesthetic (weak)', 'Anaesthetic (medium)', 'Anaesthetic (strong)',
           'Poison', '9mm', '40S&W', 'Grenade', 'Heat']
JP_WEAPONS = {1, 2, 3, 4, 5, 8, 9}  # written in katakana


def sprites(b):
    """(title, image, address, drawnAt, extra) for each piece."""
    out = []
    at_ = lambda screen, x, y: dict(screen=screen, x=x, y=y)
    for k, name in enumerate(['Health bar (full)', 'Health bar 2', 'Health bar 3', 'Health bar 4',
                              'Health bar (low)']):
        out.append((name, piece(image(b, table(b, 11 + k))), table(b, 11 + k),
                    [at_(s, 0, 24) for s in (STATUS, STATUS_EN)] if k == EXAMPLE['bar'] else [], {}))
    out.append(('Health bar (empty)', piece(image(b, EMPTY_BAR)), EMPTY_BAR, [], {}))
    out.append(('VITALITY (inverse)', piece(image(b, table(b, 16))), table(b, 16), [at_(s, 0, 16) for s in (STATUS, STATUS_EN)], {}))
    out.append(('VITALITY', piece(image(b, table(b, 17))), table(b, 17), [], {}))
    for w, name in enumerate(WEAPONS):  # drawn one column left of the screen's edge, so no drawnAt
        out.append((name, piece(image(b, table(b, 18 + w))), table(b, 18 + w), [],
                    JP if w in JP_WEAPONS else {}))
    out.append(('Remaining', piece(image(b, NOKORI)), NOKORI, [], JP))
    out.append(('No ammo', piece(image(b, NO_AMMO)), NO_AMMO, [], JP))
    out.append(('Hazard stripe', piece(image(b, STRIPE)), STRIPE, [at_(s, 0, 0) for s in SAVES], {}))
    out.append(('SAVE', piece(image(b, table(b, 32))), table(b, 32), [at_(s, 0, 8) for s in SAVES], {}))
    out.append(('LOAD', piece(image(b, table(b, 33))), table(b, 33), [], {}))
    for k, name in enumerate(['ACCESS', 'COMPLETE!', 'ERROR!']):
        out.append((name, piece(image(b, table(b, 29 + k))), table(b, 29 + k), [at_(SAVES[k], 0, 18)], {}))
    out.append(('GAME OVER', piece(image(b, GAME_OVER)), GAME_OVER, [at_(sid('Game over'), 0, 8)], {}))
    # the digits and infinity, one font, 12 wide for infinity
    font = Image.new('1', (12, 66), 1)
    for k in range(11):
        font.paste(piece(image(b, table(b, k))), (0, 6 * k))
    c = EXAMPLE['count']
    digits = [at_(s, x, 9) | dict(glyph=d) for s in (STATUS, STATUS_EN)
              for x, d in ((29, c // 100), (35, c % 100 // 10), (41, c % 10))]
    out.append(('Ammo digits', font, table(b, 0), digits,
                dict(glyphs=dict(height=6, width=[6] * 10 + [12]))))
    return out


def write(folder, slug, im, meta):
    im.save(folder / f'{slug}.png')
    (folder / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)

    sheet = []
    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    for title, make, extra in SCREENS:
        im = make(b).image()
        slug = sid(title)
        write(inbox, slug, im, dict(dict(title=title, **GAME, tags=[]), **extra))
        sheet.append((title, im))
        print(f'-> {slug}')

    folder = out / 'sprites'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for title, im, addr, drawn, extra in sprites(b):
        meta = dict(title=title, **GAME, sprite=True, source=dict(file='/1ST_READ.BIN', offset=off(addr)),
                    tags=[], **extra)
        if drawn:
            meta['drawnAt'] = drawn
        write(folder, sid(title) + '-sprite', im, meta)
        sheet.append((title, im))
        print(f'{addr:#x} -> {sid(title)}-sprite')

    mono = at(b, MONO_ICON, 128)
    icon = Image.new('1', (32, 32), 1)
    icon.putdata([0 if mono[i // 8] >> (7 - i % 8) & 1 else 1 for i in range(1024)])
    sheet.append(('Memory card icon (never written)', icon))

    scale, cols = 3, 5
    cw = W * scale + 24
    rows = [sheet[k:k + cols] for k in range(0, len(sheet), cols)]
    heights = [max(p.height for _, p in row) * scale + 34 for row in rows]
    im = Image.new('RGB', (cols * cw + 16, 40 + sum(heights)), '#f5f2e9')
    draw = ImageDraw.Draw(im)
    draw.text((16, 12), 'Dino Crisis (Japan): 1ST_READ.BIN', fill='black')
    for r, row in enumerate(rows):
        for k, (title, pic) in enumerate(row):
            x, y = 16 + k * cw, 40 + sum(heights[:r])
            im.paste(pic.convert('RGB').resize((pic.width * scale, pic.height * scale), Image.NEAREST), (x, y))
            draw.text((x, y + pic.height * scale + 4), title, fill='black')
    im.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
