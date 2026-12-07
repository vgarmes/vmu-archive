"""Pull Gunbird 2's VMU screens out of its program, and check its save icon.

    python3 vmu.py <folder with 1ST_READ.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`) and <out>/contact-sheet.png. The fourth screen, blank and
never shown, isn't written. The save icon is already in the archive: the
script checks the program holds it, and writes nothing for it.

Redump `Gunbird 2 (Europe)` (T-7018D-50 V1.000). 1ST_READ.BIN loads at
0x8C010000. Before writing anything it checks, in the program, the facts the
entries rest on. See content/games/gunbird-2.md.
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
SCREEN = W * H  # a byte a dot, 0x0F lit and 0 not, stored as shown
BASE = dict(game='gunbird-2', publisher='Capcom', year=2000)

# POLL (0x8C025BA6), the memory card routine, copies the four screens from
# SCREENS onto its stack (6144 bytes, at r15+12) and, at SEND, hands screen
# number NUMBER to pdLcd 1.04's write (LCD_WRITE) for VMU 1, with flag 3.
POLL, SCREENS, SCREENS_LOAD = 0x8C025BA6, 0x8C07E098, 0x8C025BB0
LCD_WRITE, SEND = 0x8C09171C, 0x8C026240
# STATE is 0 (send NUMBER), 1 (the logo is up) or 2 (OK or NG is up: count
# COUNT down a pass at a time, then go back to the logo).
STATE, NUMBER, COUNT = 0x8C169B13, 0x8C26C83C, 0x8C26C83D
ENTRIES = [  # by screen number: slug, title, tags
    ('gunbird-2-logo', 'Gunbird 2 logo', ['logo']),
    ('gunbird-2-ok', 'OK', ['memory-card']),
    ('gunbird-2-ng', 'NG', ['memory-card']),
    None,  # blank, never set
]
# Every store to NUMBER and the value it stores; the other two loads of it
# (0x8C026194, 0x8C026228) read it.
STORES = {
    0x8C02626C: 0, 0x8C0262A8: 0,  # the countdown ran out; no VMU ready
    0x8C028C86: 2, 0x8C028CA4: 0,  # ERROR: NG, unless the card was taken out
    0x8C0292DA: 0,                 # the save, when its card changed
    0x8C0297EC: 1,                 # the save went through
    0x8C0299C2: 1,                 # the load went through
    0x8C0513FC: 0,                 # set-up
}
READS = [0x8C026194, 0x8C026228]
SAVE, LOAD_FILE, ERROR = 0x8C0293C8, 0x8C029840, 0x8C028C60

# The save's header (built in SAVE at 0x8C029596): the VMU name and
# description, or two others when the flag at 0x8C1A0DC0 is set, then the
# palette at PALETTE and 3 frames from FRAMES at speed 4.
CARD_NAME = 0x8C07F8C8
NAMES = (0x8C07F8D8, 0x8C07F8EC)
OTHER_NAMES = (0x8C07F910, 0x8C07F924)
PALETTE, FRAMES = 0x8C0892E8, 0x8C089308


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


def bsr_callers(b, target):
    out = []
    for off in range(0, len(b) - 1, 2):
        w = b[off] | b[off + 1] << 8
        if w >> 12 == 0xB:
            d = w & 0xFFF
            if LOAD + off + 4 + (d - 0x1000 if d & 0x800 else d) * 2 == target:
                out.append(LOAD + off)
    return out


def stored(b, load):
    """What the `mov.b Rm,@Rn` after a `mov.l` of the address stores: the
    `mov #imm,Rm` just before the load. None for a read (`mov.b @Rn,Rm`)."""
    n = word16(b, load) >> 8 & 15
    nxt = word16(b, load + 2)
    if nxt & 0xF00F == 0x6000 and nxt >> 4 & 15 == n:
        return None
    assert nxt & 0xF00F == 0x2000 and nxt >> 8 & 15 == n, hex(load)
    m = nxt >> 4 & 15
    prev = word16(b, load - 2)
    assert prev >> 8 == 0xE0 | m, hex(load)
    return prev & 0xFF


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    # the write's table sits beside the library's version string
    assert literal_loads(b, 0x8C109748)[0] - LCD_WRITE < 0x40
    assert b.find(b'pdLcd Ver 1.04') + LOAD - 0x8C109748 in range(-0x100, 0)
    assert literal_loads(b, SCREENS) == [SCREENS_LOAD]
    assert literal_loads(b, POLL)  # called from the game's loops
    # POLL copies 6144 bytes of screens to r15+12 (`mov.w` of 6144 into r0)
    assert at(b, SCREENS_LOAD - 4, 4) == bytes.fromhex('f361 0c71')
    assert at(b, SCREENS_LOAD + 2, 2) == bytes.fromhex('4690')
    assert struct.unpack_from('<h', b, 0x8C025C42 - LOAD)[0] == 4 * SCREEN
    # the only load of the write: VMU 1 (r4), flag 3 (r6), r15+12 + NUMBER*1536 (r5)
    assert literal_loads(b, LCD_WRITE) == [SEND]
    assert at(b, 0x8C026226, 26) == bytes.fromhex(
        '03e6 16d3 3065 5c65 5362 0045 2c35 1845 0045 f361 0c71 1c35 01e4')
    # state 0: number 0 -> state 1, anything else -> state 2, then send
    assert at(b, 0x8C026198, 10) == bytes.fromhex('0820 418b 01e2 18d0 2020')
    assert at(b, 0x8C026220, 6) == bytes.fromhex('02e2 17d0 2020')
    # state 2: count COUNT down, then state 0 and number 0
    assert at(b, 0x8C02624E, 4) == bytes.fromhex('0288 0e8b')
    assert at(b, 0x8C02625C, 2) == bytes.fromhex('ff71')
    # no VMU ready in slot 1 (bit 2 of its status clear): back to the logo
    assert at(b, 0x8C02617C, 12) == bytes.fromhex('01e4 66b2 0900 022f 04c8 018b')
    loads = literal_loads(b, NUMBER)
    assert sorted(loads) == sorted(list(STORES) + READS), [hex(a) for a in loads]
    for a in READS:
        assert stored(b, a) is None
    for a, n in STORES.items():
        assert stored(b, a) == n, (hex(a), stored(b, a))
    # each OK or NG holds for 60 passes
    for a in (0x8C028C86, 0x8C0297EC, 0x8C0299C2):
        mov = word16(b, a + 4)  # `mov #60,Rm`, stored to COUNT next
        assert mov >> 12 == 0xE and mov & 0xFF == 60, hex(a)
    assert sorted(literal_loads(b, COUNT)) == [0x8C026252, 0x8C028C8C, 0x8C0297F2, 0x8C0299C8]
    # NG comes from ERROR, which the save and the load call; OK from each's end
    callers = bsr_callers(b, ERROR)
    assert len(callers) == 10 and all(SAVE < c < LOAD_FILE + 0x400 for c in callers)
    assert SAVE < 0x8C0297EC < LOAD_FILE < 0x8C0299C2
    assert literal_loads(b, CARD_NAME) == [0x8C029424, 0x8C029688, 0x8C029894, 0x8C029916]
    for a in range(4):
        assert set(at(b, SCREENS + SCREEN * a, SCREEN)) == ({0} if a == 3 else {0, 15})


def palette(raw):
    out = []
    for i in range(16):
        v = int.from_bytes(raw[2 * i:2 * i + 2], 'little')
        a, r, g, bl = (v >> 12) & 15, (v >> 8) & 15, (v >> 4) & 15, v & 15
        out.append('#' + ''.join(f'{n * 17:02x}' for n in (r, g, bl, a)))
    return out


def cstr(b, a):
    s = b[a - LOAD:]
    return s[:s.index(0)]


def check_save_icon(b):
    icon = json.loads((REPO / 'content/save-icons/gunbird-2/main-backup.json').read_text())
    # palette and frames stored in the header, 3 frames (+116), speed 4 (+118)
    assert literal_loads(b, PALETTE) == [0x8C029606] and literal_loads(b, FRAMES) == [0x8C02960C]
    assert at(b, 0x8C029612, 12) == bytes.fromhex('03e3 74e0 350f 04e2 76e0 250f')
    assert literal_loads(b, NAMES[0]) == [0x8C029596] and literal_loads(b, NAMES[1]) == [0x8C0295A2]
    assert literal_loads(b, OTHER_NAMES[0]) == [0x8C0295E0]
    assert literal_loads(b, OTHER_NAMES[1]) == [0x8C0295EC]
    assert icon['palette'] == palette(at(b, PALETTE, 32))
    assert icon['frames'] == [at(b, FRAMES + 512 * k, 512).hex() for k in range(3)]
    assert icon['animationSpeed'] == 4
    assert icon['vmuName'] == cstr(b, NAMES[0]).decode()
    assert icon['description'] == cstr(b, NAMES[1]).decode().rstrip()
    print(f"the archive's main-backup.json is the save's icon, all three frames; "
          f"the card file here is {cstr(b, CARD_NAME).decode()}, the other names "
          f"{cstr(b, OTHER_NAMES[0]).decode().rstrip()!r} / "
          f"{cstr(b, OTHER_NAMES[1]).decode('shift_jis').rstrip(chr(0x3000))!r}")


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)
    shown = set(STORES.values())
    assert shown == {0, 1, 2}  # never 3, the blank screen

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    screens = []
    for n, entry in enumerate(ENTRIES):
        if entry is None:
            print(f'{SCREENS + SCREEN * n:#x}: blank, never shown, not kept')
            continue
        slug, title, tags = entry
        raw = at(b, SCREENS + SCREEN * n, SCREEN)
        im = Image.new('1', (W, H), 1)
        im.putdata([0 if v else 1 for v in raw])
        im.save(inbox / f'{slug}.png')
        meta = dict(title=title, **BASE, tags=tags)
        (inbox / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
        screens.append((title, im))
        print(f'{SCREENS + SCREEN * n:#x} -> {slug}')

    check_save_icon(b)

    scale = 4
    sheet = Image.new('RGB', (16 + 3 * (W * scale + 16), 40 + H * scale + 32), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Gunbird 2 (Europe): the VMU screens in 1ST_READ.BIN', fill='black')
    for k, (title, im) in enumerate(screens):
        x = 16 + k * (W * scale + 16)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, 40))
        draw.text((x, 44 + H * scale), title, fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
