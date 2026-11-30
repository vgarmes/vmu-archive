"""Check what Yu Suzuki Game Works Vol. 1 has on the VMU against Shenmue II.

    python3 vmu.py <folder with 1ST_READ.BIN and MISC/COLD.BIN> <out dir>

The menu program carries Shenmue II's VMU and save code, and /MISC/COLD.BIN a
version of Shenmue II's VMU art, read with ../shenmue2/vmu.py's reader. Nothing
here is imported: the findings are in Shenmue II's notes. The script prints,
for each screen, whether the menu shows it and which archive entry it is, and
for each save icon the archive entry it matches; screens the archive lacks go
on <out>/contact-sheet.png.

Redump `Yu Suzuki Game Works Vol. 1 (Japan)` (610-8099 V1.002); 1ST_READ.BIN
loads at 0x8C010000. Before reporting anything it checks, in the program, the
facts the findings rest on. See content/games/shenmue-ii.md.
"""
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shenmue2'))
from vmu import entries, frame_hex  # noqa: E402  Shenmue II's COLD.BIN reader

LOAD = 0x8C010000
REPO = Path(__file__).resolve().parents[3]
W, H = 48, 32

# pdLcd 1.04's write, which takes a byte a dot and turns it for the VMU's
# orientation, is called in one place: 0x8C0C2CE2 sends the module's 48x32
# buffer (work area + 20) when it's flagged as changed.
LCD_WRITE, SEND_CALL = 0x8C1F1640, 0x8C0C2CFE

# At start-up 0x8C0C2660 loads every entry of the LCDM pack by name, in the
# order of the list at NAMES (12 bytes a name), into a table of pointers;
# SHOW (0x8C0C2F20) copies entry n of that table into the buffer.
NAMES, LOADER, LOADER_END = 0x8C22C6B0, 0x8C0C26B0, 0x8C0C27EC
SHOW = 0x8C0C2F20
# Everything outside the VMU module that calls SHOW: where it loads it, and
# the entry number it passes (`mov #n,r4` in the delay slot).
CALLS = {0x8C15658A: 0, 0x8C157F20: 0, 0x8C157F60: 0, 0x8C1B3ECA: 0,  # the logo
         0x8C157EC0: 5,   # SAVE_US, while saving
         0x8C157EEE: 7,   # OK_US
         0x8C157F40: 9}   # NG_US
MODULE = (0x8C0C2600, 0x8C0C3400)

# Shenmue II's save code: 0x8C05A0E0 builds a save's header, VMU name HEADER
# ("SHENMUE2") and description (シェンムー　２), with icon n (0-4) of five,
# 3 frames at speed 10: palettes at PALETTES (32 bytes each), frames at FRAMES
# (3 x 512 bytes each). Mode 3 (0x8C05A2C0), which the menu asks for, writes
# SHENMUE2_SYS with icon 0.
HEADER, PALETTES, FRAMES, ICONS = 0x8C221E3C, 0x8C221ECC, 0x8C221F6C, 5
SYS_NAME = 0x8C244770  # the pointer mode 3 names its file by


def at(b, addr, n):
    return b[addr - LOAD:addr - LOAD + n]


def word(b, addr):
    return struct.unpack('<I', at(b, addr, 4))[0]


def literal_loads(b, value):
    """Addresses of `mov.l @(disp,pc),Rn` instructions loading value, and their register."""
    out = []
    for off in range(0, len(b) - 1, 2):
        w = b[off] | b[off + 1] << 8
        if w >> 12 == 0xD:
            lit = (off & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append((LOAD + off, (w >> 8) & 15))
    return out


def names(b):
    """The loader's names, in the order it fills the table."""
    out = []
    for addr in range(LOADER, LOADER_END, 2):
        w = b[addr - LOAD] | b[addr - LOAD + 1] << 8
        if w >> 8 == 0xD5:  # mov.l @(disp,pc),r5: the name it looks up
            ptr = word(b, (addr & ~3) + 4 + (w & 0xFF) * 4)
            out.append((ptr, at(b, ptr, 8).decode('ascii').rstrip(' \0')))
    return out


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    assert SEND_CALL in [a for a, _ in literal_loads(b, LCD_WRITE)]
    listed = names(b)
    assert [p for p, _ in listed] == [NAMES + 12 * k for k in range(len(listed))], listed
    shown = {}
    for addr, reg in literal_loads(b, SHOW):
        if MODULE[0] <= addr < MODULE[1]:
            continue
        # the `jsr @reg` right after the load, then `mov #n,r4` in its delay slot
        jsr = (0x400B | reg << 8).to_bytes(2, 'little')
        k = next(k for k in range(addr + 2, addr + 16, 2) if at(b, k, 2) == jsr)
        nxt = at(b, k + 2, 2)
        assert nxt[1] == 0xE4, hex(addr)
        shown[addr] = nxt[0]
    assert shown == CALLS, {hex(a): n for a, n in shown.items()}
    # The digits aren't in the list: the module looks them up by filling in
    # the "?" of BT_S? and BT_L? (0x8C24DAB0).
    assert at(b, 0x8C24DAB0, 16) == b'BT_S?   BT_L?   '
    # The save: its header, the 3-frame, speed-10 icon picked from five, and
    # the system file mode 3 writes.
    assert at(b, HEADER, 16) == b'SHENMUE2' + b' ' * 8
    assert at(b, HEADER + 16, 14).decode('shift_jis') == 'シェンムー　２'
    assert at(b, 0x8C05A15A, 2) == bytes([0x03, 0xE1]) and at(b, 0x8C05A160, 2) == bytes([0x0A, 0xE1])
    assert [a for a, _ in literal_loads(b, PALETTES)] == [0x8C05A144]
    assert [a for a, _ in literal_loads(b, FRAMES)] == [0x8C05A150]
    assert at(b, word(b, SYS_NAME), 13) == b'SHENMUE2_SYS\0'
    return [n for _, n in listed], {listed[n][1] for n in CALLS.values()}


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
    order, shown = check_program(b)
    assert shown == {'SHENMUE', 'SAVE_US', 'OK_US', 'NG_US'}, shown
    pack = {e['name']: e for e in entries((src / 'MISC/COLD.BIN').read_bytes())}
    digits = {f'BT_{s}{d}' for s in 'SL' for d in range(10)}
    assert set(order) | digits == set(pack), (set(order) | digits) ^ set(pack)

    have = {}
    for path in (REPO / 'content/icons').glob('*.json'):
        for f in json.loads(path.read_text()).get('frames', []):  # a scroll isn't one screen
            have.setdefault(f, path.stem)

    lacking = []
    for name in order:
        e = pack[name]
        if (e['width'], e['height']) != (W, H):
            continue  # digits and QTE buttons, drawn onto a screen
        h = frame_hex(e['rows'])
        note = 'shown' if name in shown else 'never shown'
        print(f'{name:9} {note:12} {have.get(h, "not in the archive")}')
        if h not in have:
            im = Image.new('1', (W, H), 1)
            im.putdata([0 if v else 1 for row in e['rows'] for v in row])
            lacking.append((name, note, im))

    icons = {}
    for path in (REPO / 'content/save-icons').glob('*/*.json'):
        s = json.loads(path.read_text())
        icons[(tuple(s['palette']), tuple(s['frames']))] = f'{path.parent.name}/{path.stem}'
    for n in range(ICONS):
        key = (tuple(palette(at(b, PALETTES + 32 * n, 32))),
               tuple(at(b, FRAMES + 1536 * n + 512 * f, 512).hex() for f in range(3)))
        print(f'save icon {n}: {icons.get(key, "not in the archive")}')

    out.mkdir(parents=True, exist_ok=True)
    scale = 4
    sheet = Image.new('RGB', (16 + max(1, len(lacking)) * (W * scale + 16), 40 + H * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Yu Suzuki Game Works Vol. 1: screens the archive lacks', fill='black')
    for k, (name, note, im) in enumerate(lacking):
        x = 16 + k * (W * scale + 16)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, 40))
        draw.text((x, 44 + H * scale), f'{name} ({note})', fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
