"""Pull Dead or Alive 2's VMU screens, and the save icon of its Ups saves, out
of its program.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`), <out>/saves/ups/ (an Ups save's header rebuilt as the
game writes it, with a save-icons.json, for `pnpm saveicons:import`) and
<out>/contact-sheet.png.

Redump `Dead or Alive 2 (Japan)` (T-3602M V1.001); 1ST_READ.BIN loads at
0x8C010000. Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/dead-or-alive-2.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x8C010000
REPO = Path(__file__).resolve().parents[3]
W, H = 48, 32
SIZE = W * H // 8  # 1 bit a dot, the leftmost dot in a byte's top bit
BASE = dict(game='dead-or-alive-2', publisher='Tecmo', year=2000)

# pdLcd 1.04's raw write, 0x8C13E6A2, sends 192 bytes as they are. The game
# loads it in one place, SEND (0x8C109748), which reverses the screen's bytes
# and their bits first for a VMU that's upside down. 0x8C1097C0 picks the
# screen from a mode, 0 to 5, for one of the eight VMU slots; about fifty
# places in the memory card code call it.
LCD_RAW_WRITE, SEND, SHOW = 0x8C13E6A2, 0x8C109748, 0x8C1097C0

# The seven screens, 192 bytes each, back to back from 0x8C1E0954. Each with
# where the mode routine loads its address and its entry.
SCREENS = [
    # Mode 0, on every VMU but the one holding the save.
    (0x8C1E0954, 0x8C10982C, 'dead-or-alive-2-logo', 'Dead or Alive 2 logo', ['logo']),
    # Mode 1 and 2: how a save or a load went.
    (0x8C1E0A14, 0x8C10986C, 'dead-or-alive-2-successful', 'Successful', ['memory-card']),
    (0x8C1E0AD4, 0x8C10987C, 'dead-or-alive-2-failed', 'Failed', ['memory-card']),
    # Mode 0 on the VMU holding the save, when the work byte at +2329 is clear.
    (0x8C1E0B94, 0x8C109822, 'dead-or-alive-2-auto-save-on', 'Auto save on', ['logo', 'memory-card']),
    # Modes 3 to 5, which also set the busy flag modes 0 to 2 clear.
    (0x8C1E0C54, 0x8C10988C, 'dead-or-alive-2-now-saving', 'Now saving', ['memory-card']),
    (0x8C1E0D14, 0x8C109896, 'dead-or-alive-2-now-loading', 'Now loading', ['memory-card']),
    (0x8C1E0DD4, 0x8C1098A0, 'dead-or-alive-2-selecting', 'Selecting', ['memory-card']),
]

# The save icon: its palette (ARGB4444) and three 32x32 frames at 4 bits a
# pixel. The main save (0x8C108D00) gives it 3 frames, the Ups saves
# (0x8C109174) 1, both at speed 15; nothing else loads either address.
PALETTE, FRAMES = 0x8C1E0334, 0x8C1E0354
MAIN_ICON = [0x8C108D70, 0x8C108D78]
UPS_ICON = [0x8C1091E4, 0x8C1091E8]
UPS_FILE = 0x8C16F4F0  # DOA2DATA_UP1, then _UP2 and _UP3, 16 bytes apart
UPS_NAMES, UPS_DESCRIPTIONS = 0x8C1E0EA0, 0x8C1E0EAC  # three pointers each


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


def text(b, addr):
    return at(b, addr, 64).split(b'\0')[0].decode('shift_jis')


def palette(raw):
    out = []
    for i in range(16):
        v = int.from_bytes(raw[2 * i:2 * i + 2], 'little')
        a, r, g, bl = (v >> 12) & 15, (v >> 8) & 15, (v >> 4) & 15, v & 15
        out.append('#' + ''.join(f'{n * 17:02x}' for n in (r, g, bl, a)))
    return out


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    assert at(b, 0x8C17B0A4 - 0x2B, 14) == b'pdLcd Ver 1.04'
    assert literal_loads(b, LCD_RAW_WRITE) == [0x8C1097AC]  # inside SEND
    # SEND is reached only by its four `bsr`s in the mode routine.
    bsr = [LOAD + o for o in range(0, len(b) - 1, 2)
           if b[o + 1] >> 4 == 0xB and LOAD + o + 4 + 2 * (((b[o + 1] & 15) << 8 | b[o]) - (
               0x1000 if b[o + 1] & 8 else 0)) == SEND]
    assert bsr == [0x8C109830, 0x8C109870, 0x8C109880, 0x8C1098A4], [hex(a) for a in bsr]
    assert len(literal_loads(b, SHOW)) > 40
    for addr, load, *_ in SCREENS:
        assert literal_loads(b, addr) == [load], (hex(addr), [hex(a) for a in literal_loads(b, addr)])
    # Back to back, and nothing else in the program points into them.
    assert [s[0] for s in SCREENS] == sorted(s[0] for s in SCREENS)
    assert all(b2[0] - a[0] == SIZE for a, b2 in zip(sorted(SCREENS), sorted(SCREENS)[1:]))
    assert FRAMES + 3 * 512 == SCREENS[0][0] and PALETTE + 32 == FRAMES
    assert literal_loads(b, PALETTE) == [MAIN_ICON[0], UPS_ICON[0]]
    assert literal_loads(b, FRAMES) == [MAIN_ICON[1], UPS_ICON[1]]
    # Frame count and speed: main `mov #3,r4` … `mov.w r4,@(r0,r15)` at +84,
    # `mov #15,r3` at +86; Ups `mov #1,r7` and `mov #15,r3`.
    assert at(b, 0x8C108D62, 2) == bytes([0x03, 0xE4]) and at(b, 0x8C108D7E, 2) == bytes([0x0F, 0xE3])
    assert at(b, 0x8C1091EA, 2) == bytes([0x01, 0xE7]) and at(b, 0x8C1091F8, 2) == bytes([0x0F, 0xE3])


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    screens = []
    for addr, _, slug, title, tags in SCREENS:
        raw = at(b, addr, SIZE)
        im = Image.new('1', (W, H), 1)
        im.putdata([0 if raw[y * 6 + x // 8] >> (7 - x % 8) & 1 else 1 for y in range(H) for x in range(W)])
        im.save(inbox / f'{slug}.png')
        (inbox / f'{slug}.json').write_text(
            json.dumps(dict(title=title, **BASE, tags=tags), ensure_ascii=False, indent=1) + '\n')
        screens.append((addr, slug, im))
        print(f'{addr:#x} -> {slug}')

    # The icon: the archive's main save icon must be these three frames.
    pal = at(b, PALETTE, 32)
    frames = [at(b, FRAMES + 512 * n, 512) for n in range(3)]
    main_icon = json.loads((REPO / 'content/save-icons/dead-or-alive-2/main-save-file.json').read_text())
    assert main_icon['palette'] == palette(pal) and main_icon['frames'] == [f.hex() for f in frames]
    assert main_icon['animationSpeed'] == 15
    print('the archive\'s main-save-file.json is the main save\'s icon, all three frames')

    # The Ups saves show frame 0 alone. Rebuild one save's header (VMU name,
    # description, frame count, speed, palette) and that frame.
    shutil.rmtree(out / 'saves', ignore_errors=True)
    folder = out / 'saves' / 'ups'
    folder.mkdir(parents=True)
    titles = {}
    for k in range(3):
        name = text(b, UPS_FILE + 16 * k)
        assert name == f'DOA2DATA_UP{k + 1}'
        vmu_name = text(b, word(b, UPS_NAMES + 4 * k))
        description = text(b, word(b, UPS_DESCRIPTIONS + 4 * k))
        assert (vmu_name, description) == (f'UPS SAVE FILE {k + 1}', f'DEAD OR ALIVE2 / Ups Save File {k + 1}')
        if k:
            continue  # same icon; the first stands for all three
        hdr = bytearray(0x80)
        hdr[0:16] = vmu_name.encode('shift_jis').ljust(16, b' ')
        hdr[0x10:0x30] = description.encode('shift_jis').ljust(32, b' ')
        struct.pack_into('<HH', hdr, 0x40, 1, 15)
        hdr[0x60:0x80] = pal
        (folder / f'{name}.VMS').write_bytes(bytes(hdr) + frames[0])
        titles[f'{name}.VMS'] = 'Ups save file'
    (folder / 'save-icons.json').write_text(json.dumps(dict(
        **BASE, disc='/1ST_READ.BIN', titles=titles), ensure_ascii=False, indent=1) + '\n')
    print(f'Ups save icon (frame 0 alone) -> {folder}')

    scale = 4
    sheet = Image.new('RGB', (16 + len(screens) * (W * scale + 16), 40 + H * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Dead or Alive 2 (Japan): the VMU screens in 1ST_READ.BIN', fill='black')
    for k, (addr, slug, im) in enumerate(screens):
        x = 16 + k * (W * scale + 16)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, 40))
        draw.text((x, 44 + H * scale), f'{addr:#x}', fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
