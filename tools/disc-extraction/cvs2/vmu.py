"""Pull Capcom vs. SNK 2's VMU screens and save icons out of its program.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`), <out>/saves/ (one save per distinct icon, its header
rebuilt the way the game builds it, with a save-icons.json, for
`pnpm saveicons:import`) and <out>/contact-sheet.png.

Redump `Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan)` (T-1249M
V1.001); 1ST_READ.BIN loads at 0x8C010000. The game came out in Japan alone,
so everything from it is ntsc-j. Before writing anything it checks, in the
program, the facts the entries rest on. See content/games/capcom-vs-snk-2.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x8C010000
W, H = 48, 32
SIZE = W * H // 8  # 1 bit a dot, high bit first, 1 = lit, stored as shown
BASE = dict(game='capcom-vs-snk-2', publisher='Capcom', year=2001, region='ntsc-j')

# The first game's VMU code: SPREAD spreads a screen's bits into the byte
# buffer BUFFER (8 for a 1 bit, 0 for a 0), SEND hands the buffer to the
# library's write for one slot, with a flag of 0 or 3 from a query of the
# device. Every caller loads a screen's address into r4 and calls SPREAD.
SPREAD, SEND, BUFFER = 0x8C06E574, 0x8C06E5BC, 0x8C1C989C

# Four screens back to back after the buffer: address, slug, title, tags, and
# where they're loaded (into r4, before a call of SPREAD). OK! and ERROR!
# follow them, but nothing loads their addresses.
SCREENS = [
    (0x8C1C9E9C, 'capcom-vs-snk-2-title-screen', 'Title screen', ['logo'],
     [0x8C06CD5C, 0x8C06CF78, 0x8C06CFCA, 0x8C06D278]),
    (0x8C1C9F5C, 'capcom-vs-snk-2-access', 'Access', ['memory-card'], [0x8C06CA6E, 0x8C06CDF2]),
    (0x8C1CA01C, 'capcom-vs-snk-2-ok', 'OK', ['memory-card'], []),
    (0x8C1CA0DC, 'capcom-vs-snk-2-error', 'Error', ['memory-card'], []),
]

# The save header builder (0x8C06D3C0 on) takes a save type, 0-27, one per
# memory card name in the list at NAMES (16 bytes a name). The VMU name and
# description come from the pointers at VMU_NAMES and DESCRIPTIONS, the
# palette from PALETTES and the frame from FRAMES, by type: 1 frame at
# animation speed 5 (`mov #1`, `mov #5` at 0x8C06D492 and 0x8C06D4A4).
NAMES, VMU_NAMES, DESCRIPTIONS = 0x8C1C842C, 0x8C1C8ACC, 0x8C1C8B3C
PALETTES, FRAMES, TYPES = 0x8C1C97BC, 0x8C1C982C, 28
# The distinct icons, by the first type that has each.
SAVES = {0: 'System file', 1: 'Capcom network file', 2: 'Replay file', 26: 'UPLOAD file', 27: 'DOWNLOAD file'}


def at(b, addr, n):
    return b[addr - LOAD:addr - LOAD + n]


def word(b, addr):
    return struct.unpack('<I', at(b, addr, 4))[0]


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


def check_program(b):
    assert literal_loads(b, BUFFER) == [0x8C06E584, 0x8C06E5EC]  # SPREAD and SEND
    assert len(literal_loads(b, SPREAD)) == 6
    for addr, _, _, _, loads in SCREENS:
        assert literal_loads(b, addr) == loads, (hex(addr), [hex(a) for a in literal_loads(b, addr)])
        if not loads:  # and no table points at the unused ones either
            assert not any(struct.unpack_from('<I', b, o)[0] == addr for o in range(0, len(b) - 3, 4))
    assert [SCREENS[k][0] for k in range(4)] == [BUFFER + 1536 + SIZE * k for k in range(4)]
    assert literal_loads(b, PALETTES) == [0x8C06D488] and literal_loads(b, FRAMES) == [0x8C06D494]
    assert at(b, 0x8C06D492, 2) == bytes([0x01, 0xE1]) and at(b, 0x8C06D4A4, 2) == bytes([0x05, 0xE3])
    assert FRAMES + 4 * TYPES == BUFFER  # 28 types, then the buffer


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

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    screens = []
    for addr, slug, title, tags, loads in SCREENS:
        raw = at(b, addr, SIZE)
        im = Image.new('1', (W, H), 1)
        im.putdata([0 if raw[y * 6 + x // 8] >> (7 - x % 8) & 1 else 1 for y in range(H) for x in range(W)])
        im.save(inbox / f'{slug}.png')
        meta = dict(title=title, **BASE, tags=tags, **({} if loads else {'unused': True}))
        (inbox / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
        screens.append((title, im))
        print(f'{addr:#x} -> {slug}' + ('' if loads else ' (never shown)'))

    # Which types share an icon: the five in SAVES stand for the rest.
    icons = {}
    for t in range(TYPES):
        icons.setdefault((word(b, PALETTES + 4 * t), word(b, FRAMES + 4 * t)), t)
    assert sorted(icons.values()) == sorted(SAVES), sorted(icons.values())

    folder = out / 'saves'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    titles, drawn = {}, []
    for t, title in SAVES.items():
        name = at(b, NAMES + 16 * t, 16).split(b'\0')[0].decode()
        vmu_name = at(b, word(b, VMU_NAMES + 4 * t), 16)
        description = at(b, word(b, DESCRIPTIONS + 4 * t), 32)
        pal = at(b, word(b, PALETTES + 4 * t), 32)
        frame = at(b, word(b, FRAMES + 4 * t), 512)
        hdr = bytearray(0x80)
        hdr[0:16] = vmu_name.split(b'\0')[0].ljust(16, b' ')
        hdr[0x10:0x30] = description.split(b'\0')[0].ljust(32, b' ')
        struct.pack_into('<HH', hdr, 0x40, 1, 5)
        hdr[0x60:0x80] = pal
        (folder / f'{name}.VMS').write_bytes(bytes(hdr) + frame)
        titles[f'{name}.VMS'] = title
        drawn.append((title, pal, frame))
        print(f'type {t:2} {name} -> {title}')
    (folder / 'save-icons.json').write_text(json.dumps(dict(
        **BASE, disc='/1ST_READ.BIN', titles=titles), ensure_ascii=False, indent=1) + '\n')

    scale = 4
    sheet = Image.new('RGB', (16 + 5 * (W * scale + 16), 40 + H * scale + 24 + 32 * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Capcom vs. SNK 2: the VMU screens and save icons in 1ST_READ.BIN', fill='black')
    for k, (title, im) in enumerate(screens):
        x = 16 + k * (W * scale + 16)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, 40))
    for k, (title, pal, frame) in enumerate(drawn):
        colours = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in palette(pal)]
        im = Image.new('RGB', (32, 32))
        im.putdata([colours[frame[p // 2] >> 4 if p % 2 == 0 else frame[p // 2] & 15] for p in range(1024)])
        x = 16 + k * (32 * scale + 24)
        sheet.paste(im.resize((32 * scale, 32 * scale), Image.NEAREST), (x, 64 + H * scale))
        draw.text((x, 68 + H * scale + 32 * scale), title, fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
