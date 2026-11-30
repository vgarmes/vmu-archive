"""Pull Marvel vs. Capcom's VMU screens and save icon out of its program.

    python3 vmu.py <Japan folder with 0.BIN> <Europe folder with 0.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, upright, with its
sidecar, for `pnpm icons:import`), <out>/saves/ (the save's header rebuilt as
the game writes it, with a save-icons.json, for `pnpm saveicons:import`) and
<out>/contact-sheet.png.

Redump `Marvel vs. Capcom - Clash of Super Heroes (Japan)` (T-1202M V1.003)
and `(Europe)` (T-7002D-50 V1.000). The boot file is /0.BIN, which loads at
0x8C010000. The art is the same, byte for byte, on both discs, so its pieces
get no region; the script checks that, and the code facts the entries rest on,
in each program before writing anything. See content/games/marvel-vs-capcom.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x8C010000
W, H = 48, 32
SCREEN = W * H  # a byte a dot, 0x0F lit and 0 not, rows bottom first
BASE = dict(game='marvel-vs-capcom', publisher='Capcom', year=1999)

# The five screens, back to back, in the order the show routine numbers them
# after the logo: slug, title, tags, and the mode that picks it.
SCREENS = [
    ('marvel-vs-capcom-logo', 'Marvel vs. Capcom logo', ['logo'], 2),
    ('marvel-vs-capcom-saving', 'Saving', ['memory-card'], 0),
    ('marvel-vs-capcom-loading', 'Loading', ['memory-card'], 1),
    ('marvel-vs-capcom-ok', 'OK', ['memory-card'], 3),
    ('marvel-vs-capcom-ng', 'NG', ['memory-card'], 4),
]

# The Japanese program's addresses; the European one's are found by their
# bytes. SHOW (slot, mode) picks a screen by mode, LOGO sends the logo, SEND
# copies a screen to the LCD buffer bottom row first, which turns it upright.
JAPAN = dict(screens=0x8C267EF8, palette=0x8C2678B8, frames=0x8C2678F8, name=0x8C1D8BA0,
             desc=0x8C1D8BB4, save=0x8C269CF8, logo=0x8C05C1AC, show=0x8C05C1B8, send=0x8C05C220)
SIZES = dict(screens=5 * SCREEN, palette=64, frames=3 * 512, name=17, desc=33, save=13,
             logo=0x0C, show=0x48, send=0x40)
SAVE_FILE = 'MVLVSCAP_DAT'
FRAMES, SPEED = 3, 7  # the header builder's `mov #3` at +0x40, `mov #7` at +0x42


def at(b, addr, n):
    return b[addr - LOAD:addr - LOAD + n]


def literal_loads(b, value):
    """Addresses of `mov.l @(disp,pc),Rn` instructions loading value."""
    out = []
    for off in range(0, len(b) - 1, 2):
        w = b[off] | b[off + 1] << 8
        if w >> 12 == 0xD:
            lit = (off & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + off)
    return out


def locate(jp, b):
    """The Japanese addresses' bytes, found once in program b."""
    out = {}
    for k, a in JAPAN.items():
        chunk = at(jp, a, SIZES[k])
        i = b.find(chunk)
        assert i >= 0 and b.find(chunk, i + 1) < 0, k
        out[k] = LOAD + i
    return out


def check_program(b, a):
    assert at(b, a['save'], 13) == SAVE_FILE.encode() + b'\0'
    assert at(b, a['name'], 17) == b'MARVEL VS.CAPCOM\0'
    assert at(b, a['desc'], 32).decode('shift_jis') == 'ＭＡＲＶＥＬ　ＶＳ．ＣＡＰＣＯＭ'
    # The show routine loads each screen once, by mode (the logo for mode 2,
    # in LOGO and in the loop before them that sends it to VMUs as they're
    # plugged in, 0x1C4 bytes before LOGO); nothing else loads them.
    for k, (_, _, _, mode) in enumerate(SCREENS):
        loads = literal_loads(b, a['screens'] + SCREEN * k)
        assert all(a['logo'] - 0x1C4 <= x < a['show'] + 0x48 for x in loads), (k, loads)
    assert len(literal_loads(b, a['screens'])) == 3  # LOGO, mode 2, and the hot-plug loop
    # SEND starts at the last row (+1488) and steps back a row each time.
    assert at(b, a['send'] + 0x0E, 2) == bytes([0x6F, 0x94]) and struct.unpack_from(
        '<h', b, a['send'] + 0x0E + 4 + 0x6F * 2 - LOAD)[0] == 1488
    # The header builder: the palette and each frame loaded only there.
    for k in range(3):
        assert len(literal_loads(b, a['frames'] + 512 * k)) == 2, k
    assert len(literal_loads(b, a['palette'])) == 1
    assert len(literal_loads(b, a['name'])) == 1 and len(literal_loads(b, a['desc'])) == 1


def upright(raw):
    """A screen stored bottom row first, as an image: dark = lit."""
    rows = [raw[y * W:(y + 1) * W] for y in range(H)][::-1]
    assert {v for r in rows for v in r} <= {0, 0x0F}
    im = Image.new('1', (W, H), 1)
    im.putdata([0 if v else 1 for r in rows for v in r])
    return im


def icon(b, a):
    """The palette (32 bytes, ARGB4444) and frames (upright), as the header builder copies them."""
    halves = at(b, a['palette'], 64)
    assert all(halves[i + 1] == 0 for i in range(0, 64, 2))
    pal = bytes(halves[0::2])  # a byte in each 16-bit word
    frames = []
    for k in range(FRAMES):
        f = at(b, a['frames'] + 512 * k, 512)
        frames.append(b''.join(f[r * 16:(r + 1) * 16] for r in range(31, -1, -1)))  # bottom row first
    return pal, frames


def main(japan, europe, out):
    out = Path(out)
    jp = (Path(japan) / '0.BIN').read_bytes()
    eu = (Path(europe) / '0.BIN').read_bytes()
    found = {}
    for name, b in (('Japan', jp), ('Europe', eu)):
        a = JAPAN if b is jp else locate(jp, b)
        check_program(b, a)
        found[name] = (b, a)
        print(name, {k: hex(v) for k, v in a.items()})
    (jb, ja), (eb, ea) = found['Japan'], found['Europe']
    assert at(jb, ja['screens'], 5 * SCREEN) == at(eb, ea['screens'], 5 * SCREEN)
    assert icon(jb, ja) == icon(eb, ea)

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    screens = []
    for k, (slug, title, tags, _) in enumerate(SCREENS):
        im = upright(at(jb, ja['screens'] + SCREEN * k, SCREEN))
        im.save(inbox / f'{slug}.png')
        (inbox / f'{slug}.json').write_text(
            json.dumps(dict(title=title, **BASE, tags=tags), ensure_ascii=False, indent=1) + '\n')
        screens.append((slug, im))
        print(f'{ja["screens"] + SCREEN * k:#x} -> {slug}')

    pal, frames = icon(jb, ja)
    hdr = bytearray(0x80)
    hdr[0:16] = at(jb, ja['name'], 16)
    hdr[0x10:0x30] = at(jb, ja['desc'], 32)
    struct.pack_into('<HH', hdr, 0x40, FRAMES, SPEED)
    hdr[0x60:0x80] = pal
    folder = out / 'saves'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    (folder / f'{SAVE_FILE}.VMS').write_bytes(bytes(hdr) + b''.join(frames))
    (folder / 'save-icons.json').write_text(json.dumps(dict(
        **BASE, disc='/0.BIN', titles={f'{SAVE_FILE}.VMS': 'Save file'}), ensure_ascii=False, indent=1) + '\n')

    scale = 4
    sheet = Image.new('RGB', (16 + 5 * (W * scale + 16), 40 + H * scale + 24 + 32 * scale + 16), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Marvel vs. Capcom: the VMU screens and save icon in /0.BIN (Japan and Europe)', fill='black')
    for k, (slug, im) in enumerate(screens):
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (16 + k * (W * scale + 16), 40))
    colours = []
    for i in range(16):
        v = int.from_bytes(pal[2 * i:2 * i + 2], 'little')
        colours.append(tuple(((v >> s) & 15) * 17 for s in (8, 4, 0)))
    for n, f in enumerate(frames):
        im = Image.new('RGB', (32, 32))
        im.putdata([colours[f[p // 2] >> 4 if p % 2 == 0 else f[p // 2] & 15] for p in range(1024)])
        sheet.paste(im.resize((32 * scale, 32 * scale), Image.NEAREST), (16 + n * (32 * scale + 8), 64 + H * scale))
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
