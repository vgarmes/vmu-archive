"""Pull F355 Challenge's one VMU screen and its course saves' icons out of its
program.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (the screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`), <out>/saves/ (a header rebuilt the way the game builds
it for each course save whose icon the archive lacks, with a
save-icons.json, for `pnpm saveicons:import`) and <out>/contact-sheet.png.

Redump `F355 Challenge (Japan)` (HDR-0100 V1.003). 1ST_READ.BIN is laid out
for 0x0C010000 (its pointers use that window onto the same memory as
0x8C010000). Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/f355-challenge.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x0C010000
REPO = Path(__file__).resolve().parents[3]
W, H = 48, 32
GAME = dict(game='F355 Challenge', publisher='Sega', year=2000)

# SEND (port in r4) turns the 1-bit LOGO 180 degrees into a buffer (byte
# 191 - i, its bits reversed, to byte i) and hands it to pdLcd's raw send,
# RAW, which takes 192 bytes as the LCD wants them. The library's other
# write, WRITE, which turns a screen by a direction flag, is never called.
SEND, LOGO, RAW, WRITE = 0x0C08E6A0, 0x0C17033C, 0x0C0E75A0, 0x0C0E7520
# The game's memory card callback (port, event, result) sends the logo on
# event 18 and on no other. It's handed to the backup library at REGISTER.
CALLBACK, REGISTER, TABLE = 0x0C08E7C0, 0x0C08E946, 0x0C08E7F8
# The library's init (INIT), called once at INIT_CALL with mode 0 in r6, keeps
# the mode at MODE. Its poll (POLL) starts, for each card it finds, operation
# 18 (START_18) when the mode is 0, else operation 1 (START_1): so with this
# game every card gets event 18, and the logo, once it's mounted.
INIT, INIT_CALL, MODE = 0x0C0EBAA0, 0x0C08EA9E, 0x0C338164
POLL, START_18, START_1 = 0x0C0EBC40, 0x0C0EBEA0, 0x0C0EBE40

# A save's header is a 96-byte record (RECORDS + 96 * n): the VMU name (16
# bytes at +0, a template the game fills in), the description (32 at +0x12),
# the palette and frame pointers (+0x44, +0x48, set from PALETTES and FRAMES
# by the same n), the frame count and speed (+0x4C, +0x4E). NAMES holds the
# twelve course files' names, 16 bytes apart.
RECORDS, PALETTES, FRAMES, NAMES = 0x0C18B478, 0x0C1733E4, 0x0C17341C, 0x0C170490
SAVES = [  # by record: card file, title (None: record 6, empty, Motegi's icon)
    ('F355DATA.MTG', 'Motegi data'),
    ('F355DATA.SZS', 'Suzuka Short data'),
    ('F355DATA.MNZ', 'Monza data'),
    ('F355DATA.SGO', 'Sugo data'),
    ('F355DATA.SZK', 'Suzuka data'),
    ('F355DATA.LNG', 'Long Beach data'),
    ('F355DATA.MRN', None),
    ('F355DATA.ATL', 'Atlanta data'),
    ('F355DATA.NUR', 'Nürburgring data'),
    ('F355DATA.LAG', 'Laguna Seca data'),
    ('F355DATA.SEP', 'Sepang data'),
    ('F355DATA.FIO', 'Fiorano data'),
    ('F355DATA.PLY', 'Player data'),
    ('F355DATA.SYS', 'System data'),
]
# Already in the archive, from dumped saves: the disc must match them.
ARCHIVED = {5: 'long-beach-data', 10: 'sepang-data', 12: 'player-data', 13: 'system-data'}


def at(b, a, n):
    return b[a - LOAD:a - LOAD + n]


def word16(b, a):
    return struct.unpack_from('<H', b, a - LOAD)[0]


def long(b, a):
    return struct.unpack_from('<I', b, a - LOAD)[0]


def literal_loads(b, value):
    out = []
    for o in range(0, len(b) - 1, 2):
        w = b[o] | b[o + 1] << 8
        if w >> 12 == 0xD:
            lit = (o & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + o)
    return out


def branches_to(b, target):
    out = []
    for o in range(0, len(b) - 1, 2):
        w = b[o] | b[o + 1] << 8
        if w >> 12 in (0xA, 0xB):  # bra, bsr
            d = w & 0xFFF
            d = d - 4096 if d & 0x800 else d
            if LOAD + o + 4 + 2 * d == target:
                out.append(LOAD + o)
    return out


def cstr(raw):
    return raw.split(b'\0')[0]


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    # SEND: 191 (mov.w at SEND+0x18), LOGO read at 191 - byte, bits reversed
    # by the 8-step loop, then RAW with the port's device and the buffer
    assert at(b, SEND + 0x18, 2) == bytes.fromhex('3b9d') and word16(b, 0x0C08E732) == 191
    assert literal_loads(b, LOGO) == [0x0C08E6D0]
    assert at(b, 0x0C08E6DA, 10) == bytes.fromhex('01e1 2921 1821 028d 8737')
    assert literal_loads(b, RAW) == [0x0C08E716]
    assert literal_loads(b, WRITE) == [] and branches_to(b, WRITE) == []
    assert literal_loads(b, SEND) == [0x0C08E834] and branches_to(b, SEND) == []
    # the callback: events 1-18 through a jump table, base TABLE - 6; only
    # event 18's case (0x0C08E820) reaches SEND's call
    assert literal_loads(b, CALLBACK) == [REGISTER]
    assert at(b, 0x0C08E7DA, 2) == bytes.fromhex('11e1')  # mov #17,r1: events 1-18
    cases = [TABLE - 6 + word16(b, TABLE + 2 * k) for k in range(18)]
    assert cases[17] == 0x0C08E820 and 0x0C08E820 not in cases[:17]
    assert all(c > 0x0C08E834 or c < 0x0C08E820 for c in cases[:17])
    # init: mode 0 in r6, in the call's delay slot; stored at MODE
    assert literal_loads(b, INIT) == [INIT_CALL]
    assert at(b, INIT_CALL + 6, 2) == bytes.fromhex('00e6')
    assert literal_loads(b, MODE) == [0x0C0EBACC, POLL]
    assert at(b, 0x0C0EBACE, 2) == bytes.fromhex('9221')  # mov.l r9,@r1 (r9 = r6)
    # poll: START_18 is stored before the test, START_1 only when it fails
    assert literal_loads(b, START_18) == [POLL + 6] and POLL + 0xC in literal_loads(b, START_1)
    assert at(b, POLL, 16) == bytes.fromhex('49d1 1261 1821 49d1 028d 122e 48d1 122e')
    assert at(b, START_18 + 0x1C, 2) == bytes.fromhex('12e5')  # mov #18,r5
    # the logo's bytes are nowhere else in the program
    assert b.count(at(b, LOGO, 192)) == 1


def check_saves(b):
    # the builder (0x0C08EEFC) indexes both tables by the record number
    assert 0x0C08EEFC in literal_loads(b, PALETTES) and 0x0C08EF0E in literal_loads(b, FRAMES)
    for n, (card, title) in enumerate(SAVES):
        rec = RECORDS + 96 * n
        if n < 12:
            assert cstr(at(b, NAMES + 16 * n, 16)).decode() == card
        assert word16(b, rec + 0x4C) == 1 and word16(b, rec + 0x4E) == 30
        if title is None:
            assert at(b, rec + 0x12, 32) == bytes(32)
            assert long(b, PALETTES + 4 * n) == long(b, PALETTES)
        else:
            assert cstr(at(b, rec + 0x12, 32)).startswith(b'F355 Challenge ')
        assert long(b, FRAMES + 4 * n) == long(b, PALETTES + 4 * n) + 32
    for n, name in ARCHIVED.items():
        icon = json.loads((REPO / f'content/save-icons/f355-challenge/{name}.json').read_text())
        assert icon['title'] == SAVES[n][1], name
        assert icon['palette'] == palette(at(b, long(b, PALETTES + 4 * n), 32)), name
        assert icon['frames'] == [at(b, long(b, FRAMES + 4 * n), 512).hex()], name
        assert icon['animationSpeed'] == 30, name
        desc = cstr(at(b, RECORDS + 96 * n + 0x12, 32)).decode()
        # the dumped Sepang save says F355 CHALLENGE SEPANG DATA: another
        # release's program wrote it; this one writes the same icon
        assert icon['description'] == (desc.upper() if n == 10 else desc), name


def palette(raw):
    out = []
    for i in range(16):
        v = int.from_bytes(raw[2 * i:2 * i + 2], 'little')
        a, r, g, bl = (v >> 12) & 15, (v >> 8) & 15, (v >> 4) & 15, v & 15
        out.append('#' + ''.join(f'{n * 17:02x}' for n in (r, g, bl, a)))
    return out


def icon_image(b, n):
    pal = [int.from_bytes(at(b, long(b, PALETTES + 4 * n) + 2 * i, 2), 'little') for i in range(16)]
    im = Image.new('RGB', (32, 32))
    px = [k for v in at(b, long(b, FRAMES + 4 * n), 512) for k in (v >> 4, v & 15)]
    im.putdata([tuple(((pal[i] >> s) & 15) * 17 for s in (8, 4, 0)) for i in px])
    return im


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)
    check_saves(b)

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    raw = at(b, LOGO, 192)
    logo = Image.new('1', (W, H), 1)
    logo.putdata([0 if raw[y * 6 + x // 8] >> (7 - x % 8) & 1 else 1 for y in range(H) for x in range(W)])
    logo.save(inbox / 'f355-challenge-logo.png')
    (inbox / 'f355-challenge-logo.json').write_text(json.dumps(
        dict(title='F355 Challenge logo', **GAME, tags=['logo']), ensure_ascii=False, indent=1) + '\n')
    print(f'{LOGO:#x} -> f355-challenge-logo')

    saves = out / 'saves'
    shutil.rmtree(saves, ignore_errors=True)
    saves.mkdir(parents=True)
    titles = {}
    for n, (card, title) in enumerate(SAVES):
        if title is None or n in ARCHIVED:
            continue
        rec = RECORDS + 96 * n
        hdr = bytearray(0x80)
        hdr[0:16] = at(b, rec, 16)
        hdr[0x10:0x30] = cstr(at(b, rec + 0x12, 32)).ljust(32, b' ')
        struct.pack_into('<HH', hdr, 0x40, 1, 30)
        hdr[0x60:0x80] = at(b, long(b, PALETTES + 4 * n), 32)
        file = card.replace('.', '_') + '.VMS'
        (saves / file).write_bytes(bytes(hdr) + at(b, long(b, FRAMES + 4 * n), 512))
        titles[file] = title
        print(f'save {card}: {title}, palette {long(b, PALETTES + 4 * n):#x}')
    (saves / 'save-icons.json').write_text(json.dumps(
        dict(**GAME, disc='/1ST_READ.BIN', titles=titles), ensure_ascii=False, indent=1) + '\n')

    scale, icons = 4, [n for n, (_, t) in enumerate(SAVES) if t]
    width = max(16 + W * scale + 16, 16 + 7 * (32 * 3 + 16))
    sheet = Image.new('RGB', (width, 40 + H * scale + 32 + 2 * (32 * 3 + 32)), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'F355 Challenge (Japan): 1ST_READ.BIN', fill='black')
    sheet.paste(logo.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (16, 40))
    draw.text((16, 44 + H * scale), 'VMU screen', fill='black')
    y0 = 40 + H * scale + 32
    for k, n in enumerate(icons):
        x, y = 16 + (k % 7) * (32 * 3 + 16), y0 + (k // 7) * (32 * 3 + 32)
        sheet.paste(icon_image(b, n).resize((96, 96), Image.NEAREST), (x, y))
        draw.text((x, y + 98), SAVES[n][1] + ('' if n in ARCHIVED else ' *'), fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
