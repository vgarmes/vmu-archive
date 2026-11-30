"""Pull Cannon Spike's VMU screens out of its program, and check its save icon.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`; the one the game never shows marked unused) and
<out>/contact-sheet.png. The save icon is already in the archive: the script
checks the program holds it, and writes nothing for it.

Redump `Cannon Spike (Europe)` (T-46601D-05 V1.000). 1ST_READ.BIN loads at
0x0C010000 (its pointers use that window onto the same memory as
0x8C010000). Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/cannon-spike.md.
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
SCREEN = W * H  # a byte a dot, 8 lit and 0 not, stored as shown
BASE = dict(game='cannon-spike', publisher='Capcom', year=2000)

# SHOW (slot in r4, screen number in r5) points at SCREENS + n * 1536 and
# hands it to pdLcd's write with a direction flag from a query of the device.
# It's the only code that loads SCREENS.
SHOW, SCREENS, SCREENS_LOAD = 0x0C03DD4C, 0x0C0A8A88, 0x0C03DD7C
ENTRIES = [  # by screen number: slug, title, tags
    ('cannon-spike-gun-spike-logo', 'Gun Spike logo', ['logo']),
    ('cannon-spike-ok', 'OK', ['memory-card']),
    ('cannon-spike-ng', 'NG', ['memory-card']),
    ('cannon-spike-logo', 'Cannon Spike logo', ['logo']),
]
# Every call of SHOW the program makes, and the screen number it passes: by a
# literal call (`jsr` after loading SHOW), through a register that holds it,
# or by `bsr`. None passes 0.
CALLS = {
    0x0C01073E: 3, 0x0C03ECEA: 2, 0x0C03F182: 2, 0x0C03F212: 2, 0x0C03F3BC: 3, 0x0C03F3E4: 1,
    0x0C03F5D8: 3, 0x0C03F5F8: 1, 0x0C03F670: 3, 0x0C03F834: 2, 0x0C03FF18: 3,
    0x0C03F294: 2, 0x0C03F29A: 2, 0x0C03F35C: 2, 0x0C03F460: 2, 0x0C03F4F4: 2, 0x0C03F564: 2,
    0x0C0401C2: 2, 0x0C0401D6: 2, 0x0C040244: 2, 0x0C0402C8: 1, 0x0C04034E: 1, 0x0C040366: 2,
    0x0C0403BA: 1, 0x0C040688: 2, 0x0C0406CE: 1, 0x0C0406F4: 2, 0x0C040772: 3,
    0x0C03DE5C: 1, 0x0C03DE6A: 2,  # bsr
}
# 0x0C03D8CA is a bsr too, passing 2 or 3 by a flag.
SHOW_LOADS = [0x0C01073A, 0x0C03ECE6, 0x0C03F170, 0x0C03F200, 0x0C03F24C, 0x0C03F3B8, 0x0C03F3DA,
              0x0C03F416, 0x0C03F5D4, 0x0C03F5F4, 0x0C03F66A, 0x0C03F820, 0x0C03FF10, 0x0C040086,
              0x0C040558]

# The save's header (0x0C03DA22): MAIN DATA / CANNONSPIKE / MAIN DATA, the
# palette at PALETTE and 3 frames from FRAMES at speed 8.
PALETTE, FRAMES = 0x0C0A8468, 0x0C0A8488


def at(b, addr, n):
    return b[addr - LOAD:addr - LOAD + n]


def word16(b, addr):
    return b[addr - LOAD] | b[addr - LOAD + 1] << 8


def literal_loads(b, value):
    out = []
    for off in range(0, len(b) - 1, 2):
        w = b[off] | b[off + 1] << 8
        if w >> 12 == 0xD:
            lit = (off & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + off)
    return out


def r5_before(b, call):
    """The `mov #n,r5` nearest before a call or in its delay slot (a tail call
    restores registers between them, hence the long reach)."""
    r5 = None
    for j in range(call - 32, call + 4, 2):
        y = word16(b, j)
        if y >> 8 == 0xE5:
            r5 = y & 0xFF
    return r5


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    assert literal_loads(b, SCREENS) == [SCREENS_LOAD]
    # SHOW multiplies the number by 1536: r5*3, << 8, << 1, + SCREENS
    assert at(b, SCREENS_LOAD + 2, 12) == bytes.fromhex('5363 0045 3c35 f264 1845 0045')
    assert literal_loads(b, SHOW) == SHOW_LOADS
    for call, n in CALLS.items():
        assert r5_before(b, call) == n, (hex(call), r5_before(b, call))
    # the bsr at 0x0C03D8CA: `mov #2,r5` or `mov #3,r5` by a flag, then the call
    assert at(b, 0x0C03D8C6, 6) == bytes.fromhex('02e5 03e5 3fb2')
    assert set(at(b, SCREENS, 4 * SCREEN)) == {0, 8}


def palette(raw):
    out = []
    for i in range(16):
        v = int.from_bytes(raw[2 * i:2 * i + 2], 'little')
        a, r, g, bl = (v >> 12) & 15, (v >> 8) & 15, (v >> 4) & 15, v & 15
        out.append('#' + ''.join(f'{n * 17:02x}' for n in (r, g, bl, a)))
    return out


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)
    shown = set(CALLS.values())
    assert shown == {1, 2, 3}  # never 0, the Gun Spike logo

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    screens = []
    for n, (slug, title, tags) in enumerate(ENTRIES):
        raw = at(b, SCREENS + SCREEN * n, SCREEN)
        im = Image.new('1', (W, H), 1)
        im.putdata([0 if v else 1 for v in raw])
        im.save(inbox / f'{slug}.png')
        meta = dict(title=title, **BASE, tags=tags, **({} if n in shown else {'unused': True}))
        (inbox / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
        screens.append((title, im))
        print(f'{SCREENS + SCREEN * n:#x} -> {slug}' + ('' if n in shown else ' (never shown)'))

    main_icon = json.loads((REPO / 'content/save-icons/cannon-spike/main-data.json').read_text())
    assert main_icon['palette'] == palette(at(b, PALETTE, 32))
    assert main_icon['frames'] == [at(b, FRAMES + 512 * k, 512).hex() for k in range(3)]
    assert main_icon['animationSpeed'] == 8
    print("the archive's main-data.json is the save's icon, all three frames")

    scale = 4
    sheet = Image.new('RGB', (16 + 4 * (W * scale + 16), 40 + H * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Cannon Spike (Europe): the VMU screens in 1ST_READ.BIN', fill='black')
    for k, (title, im) in enumerate(screens):
        x = 16 + k * (W * scale + 16)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, 40))
        draw.text((x, 44 + H * scale), title, fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
