"""Pull Cosmic Smash's one VMU screen and its save icon out of its program.

    python3 vmu.py <folder with 1ST_READ.BIN and APP.NIB> <out dir>

Writes <out>/inbox/ (the screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`), <out>/saves/ (the score save's header rebuilt the way the
game builds it, with its save-icons.json, for `pnpm saveicons:import`) and
<out>/contact-sheet.png.

Redump `Cosmic Smash (Japan)` (HDR-0176 V1.000). 1ST_READ.BIN loads at
0x8C010000. Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/cosmic-smash.md.
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LOAD = 0x8C010000
W, H = 48, 32
GAME = dict(game='Cosmic Smash', publisher='Sega', year=2001)

# SHOW_LOGO (0x8C03BD36) asks whether a VMU is in port A's first slot; the
# first time one is, it sends LOGO through SEND in mode 3 (a byte a dot, bit 3
# lit, stored as shown) and sets SENT, which it clears when the VMU goes. The
# main loop (MAIN_CALL) calls it, through 0x8C03ABDA, on every pass.
SHOW_LOGO, SEND, LOGO, SENT = 0x8C03BD36, 0x8C0135AC, 0x8C0C08D8, 0x8C0C0F08
MODE3 = 0x8C01ACEA
MAIN_CALL, TAIL = 0x8C03EF44, 0x8C03ABDA

# The save set-up (0x8C03D668) fills the header of COSMIC_SMASH: the file
# menu's name and description, the palette and one frame, 180 bytes of scores.
CARD_NAME = 0x8C09FCDC
VMS_NAME, DESC = 0x8C0C0F64, 0x8C0C0F75
PALETTE, FRAME = 0x8C0C0F90, 0x8C0C0FB0


def off(a):
    return a - LOAD


def at(b, a, n):
    return b[off(a):off(a) + n]


def word16(b, a):
    return b[off(a)] | b[off(a) + 1] << 8


def literal_loads(b, value, load=LOAD):
    out = []
    for o in range(0, len(b) - 1, 2):
        w = b[o] | b[o + 1] << 8
        if w >> 12 == 0xD:
            lit = (o & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(load + o)
    return out


def cstr(b, a):
    s = b[off(a):]
    return s[:s.index(0)]


def check_program(b, app):
    assert b'pdLcd Ver 2.00' in b
    # mode 3: for each byte, `tst #8,r0` and set the dot's bit, the rows as stored
    assert at(b, MODE3, 2) == bytes.fromhex('1391') and at(b, MODE3 + 16, 2) == bytes.fromhex('08c8')
    # the only caller of SEND: port 1 (r4), LOGO (r5), mode 3 (r6)
    assert literal_loads(b, SEND) == [0x8C03BD50]
    assert at(b, 0x8C03BD52, 8) == bytes.fromhex('03e6 7ed5 0b43 01e4')
    assert literal_loads(b, LOGO) == [0x8C03BD54]
    assert literal_loads(b, SENT) == [0x8C03BD40]
    assert set(at(b, LOGO, W * H)) == {0, 8}
    assert literal_loads(b, SHOW_LOGO) == [TAIL + 6]
    assert literal_loads(b, TAIL) == [MAIN_CALL]
    # the game's other program refers to none of it
    for v in (SEND, SHOW_LOGO, LOGO):
        assert struct.pack('<I', v) not in app
    # the save header: names copied, palette at +68, frame at +72, 1 frame
    assert literal_loads(b, VMS_NAME) == [0x8C03D66E] and literal_loads(b, DESC) == [0x8C03D67A]
    assert literal_loads(b, PALETTE) == [0x8C03D6C6] and literal_loads(b, FRAME) == [0x8C03D6CC]
    assert at(b, 0x8C03D6CE, 2) == bytes.fromhex('01e4')                 # mov #1,r4
    assert at(b, 0x8C03D6D6, 8) == bytes.fromhex('4ce0 450e 4ee0 450e')  # +76, +78
    assert literal_loads(b, CARD_NAME)[1] == 0x8C03DD2E


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b, (src / 'APP.NIB').read_bytes())

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    logo = Image.new('1', (W, H), 1)
    logo.putdata([0 if v & 8 else 1 for v in at(b, LOGO, W * H)])
    logo.save(inbox / 'cosmic-smash-logo.png')
    (inbox / 'cosmic-smash-logo.json').write_text(json.dumps(
        dict(title='Cosmic Smash logo', **GAME, tags=['logo']), ensure_ascii=False, indent=1) + '\n')
    print(f'{LOGO:#x} -> cosmic-smash-logo')

    saves = out / 'saves'
    shutil.rmtree(saves, ignore_errors=True)
    saves.mkdir(parents=True)
    hdr = bytearray(0x80)
    hdr[0:16] = cstr(b, VMS_NAME).ljust(16, b' ')[:16]
    hdr[0x10:0x30] = cstr(b, DESC).ljust(32, b' ')[:32]
    struct.pack_into('<HH', hdr, 0x40, 1, 1)
    hdr[0x60:0x80] = at(b, PALETTE, 32)
    card = cstr(b, CARD_NAME).decode()
    file = f'{card}.VMS'
    (saves / file).write_bytes(bytes(hdr) + at(b, FRAME, 512))
    (saves / 'save-icons.json').write_text(json.dumps(
        dict(**GAME, disc='/1ST_READ.BIN', titles={file: 'Score data'}), ensure_ascii=False, indent=1))
    print(f'save {card}: {cstr(b, VMS_NAME).decode()!r} / {cstr(b, DESC).decode("shift_jis")!r}, '
          f'palette {PALETTE:#x}, frame {FRAME:#x}')

    pal = [int.from_bytes(at(b, PALETTE + 2 * i, 2), 'little') for i in range(16)]
    icon = Image.new('RGB', (32, 32))
    px = [n for v in at(b, FRAME, 512) for n in (v >> 4, v & 15)]
    icon.putdata([tuple(((pal[i] >> s) & 15) * 17 for s in (8, 4, 0)) for i in px])
    scale = 4
    sheet = Image.new('RGB', (16 + W * scale + 16 + 32 * scale + 16, 40 + H * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Cosmic Smash (Japan): 1ST_READ.BIN', fill='black')
    sheet.paste(logo.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (16, 40))
    draw.text((16, 44 + H * scale), 'VMU screen', fill='black')
    x = 32 + W * scale
    sheet.paste(icon.resize((32 * scale, 32 * scale), Image.NEAREST), (x, 40))
    draw.text((x, 44 + H * scale), 'Save icon', fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
