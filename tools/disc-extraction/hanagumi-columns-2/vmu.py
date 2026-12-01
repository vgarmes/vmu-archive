"""Pull Hanagumi Taisen Columns 2's VMU screens out of SYSCG.RQL, and its
downloadable puzzle save.

    python3 vmu.py <folder with the disc's files> <out dir>

The folder holds /1ST_READ.BIN, /SYSCG.RQL and /DPWWW/HANA2PZL.VMS and .VMI,
copied out with ../common/disc.py. Writes <out>/inbox/ (each screen or
animation as a PNG, frames stacked, dark = lit, with its sidecar, for
`pnpm icons:import`), <out>/saves/ (the puzzle save and its save-icons.json,
for `pnpm saveicons:import`) and <out>/contact-sheet.png.

Redump `Sakura Taisen - Hanagumi Taisen Columns 2 (Japan)`. 1ST_READ.BIN loads
at 0x8C010000. Before writing anything it checks, in the program and the
files, the facts the entries rest on. See
content/games/hanagumi-taisen-columns-2.md.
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
SCREEN = W * H // 8  # 1 bit a dot, high bit leftmost, rows top down, 1 lit
BASE = dict(game='hanagumi-taisen-columns-2', publisher='Sega', year=2000, region='ntsc-j')

# The VMU code (0x8C034908) loads five files from SYSCG.RQL, one per layer, and
# keeps them at 0x8C302A7C. Their names sit at NAMES, after the archive's.
NAMES = 0x8C193820
LAYERS = ['LOGO.VMD', 'HANABIRA.VMD', 'FACE.VMD', 'GAMEMESS.VMD', 'SAVEINFO.VMD']

# pdLcd 1.04: the library's write (byte a dot, turned for the VMU) is loaded
# once, by the game's send (0x8C149CDA), which hands it the 1536-byte buffer
# the layer code draws into.
LCD_WRITE, LCD_WRITE_LOAD = 0x8C1B920C, 0x8C149D0C
# The layer setter (port, layer, frame, countdown) and the tick that counts
# each layer down. Layer 1, the petals, reloads its countdown from the period
# it was set with and steps its frame modulo 6; any other layer switches off
# when its countdown runs out (-1: never). Only the highest layer that's on is
# drawn. The petals are started with period 8 at PETALS (both ports), so each
# frame is held 9 ticks; at a tick a frame (60 Hz) that's 150 ms.
SET_LAYER, PETALS, PERIOD = 0x8C034D84, (0x8C084112, 0x8C08413A), 8
TICK_MS = 1000 * (PERIOD + 1) // 60

FACES = ['Sakura', 'Sumire', 'Maria', 'Kanna', 'Iris', 'Kohran', 'Orihime', 'Reni',
         'Yoneda', 'Kayama', 'Teigeki Sannin Musume', 'Kaede']
# The cast as COLUMNS.INI lists it (after its six magic types), in this order.
CAST = ['さくら', 'すみれ', 'マリア', 'カンナ', 'アイリス', '紅蘭', '織姫', 'レニ',
        '米田', '加山', '帝劇三人娘', 'かえで']
GAMEMESS = [('Win', '勝ち'), ('Lose', '負け'), ('Success', '成功'), ('Failure', '失敗'),
            ('Game over', 'ゲームオーバー')]
SAVEINFO = ['Saving', 'Saved', 'Save failed', 'Loading', 'Loaded', 'Load failed']


def at(b, addr, n):
    return b[addr - LOAD:addr - LOAD + n]


def literal_loads(b, value):
    out = []
    for off in range(0, len(b) - 1, 2):
        w = b[off] | b[off + 1] << 8
        if w >> 12 == 0xD:
            lit = (off & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + off)
    return out


def check_program(b):
    assert b'pdLcd Ver 1.04 Build:Apr 26 1999 16:55:25' in b
    assert literal_loads(b, LCD_WRITE) == [LCD_WRITE_LOAD]
    names = at(b, NAMES, 0x50).split(b'\0')
    assert [n.decode() for n in names if n] == ['SYSCG.RQL'] + LAYERS
    for call in PETALS:
        # mov #1,r5 (layer); mov #0,r6 (frame); ...; mov #8,r7 (period)
        assert literal_loads(b, SET_LAYER).count(call) == 1
        assert at(b, call - 8, 4) == bytes.fromhex('01e5 00e6')
        assert at(b, call + 4, 2) == bytes([PERIOD, 0xE7])
    # the tick: `mov #6,r5` is the petals' frame count it steps modulo
    assert at(b, 0x8C034EC8, 2) == bytes.fromhex('06e5')


def rql(path):
    """Tenky's archive: u32 2, u32 count, a copyright; 32-byte entries (name,
    first sector, sectors, a stamp); data from the first 2048-byte sector after
    the entries."""
    b = path.read_bytes()
    kind, count = struct.unpack_from('<II', b, 0)
    assert kind == 2 and b[8:32].rstrip(b'\0') == b'Copyright by TENKY 1999'
    base = (32 + 32 * count + 2047) // 2048 * 2048
    files = {}
    for i in range(count):
        o = 32 + 32 * i
        name = b[o:o + 20].split(b'\0')[0].decode('ascii')
        sector, sectors = struct.unpack_from('<II', b, o + 20)
        files[name] = b[base + sector * 2048: base + (sector + sectors) * 2048]
    assert base + max(len(v) for v in files.values()) <= len(b)
    return files


def vmd(raw):
    """TEND, the payload's size, two words; at 0x20 the payload: a 192-byte
    block holding the screen count (the rest zero), then the screens."""
    assert raw[:4] == b'TEND'
    size = struct.unpack_from('<I', raw, 4)[0]
    count = struct.unpack_from('<I', raw, 0x20)[0]
    assert size == SCREEN * (count + 1)
    assert not any(raw[0x24:0x20 + SCREEN])
    assert not any(raw[0x20 + size:])  # only padding to the sector follows
    return [raw[0x20 + SCREEN * (k + 1):0x20 + SCREEN * (k + 2)] for k in range(count)]


def image(frames):
    im = Image.new('1', (W, H * len(frames)), 1)
    im.putdata([0 if f[(y * W + x) // 8] >> (7 - x % 8) & 1 else 1
                for f in frames for y in range(H) for x in range(W)])
    return im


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
    files = rql(src / 'SYSCG.RQL')
    layers = {name: vmd(files[name]) for name in LAYERS}
    assert [len(layers[n]) for n in LAYERS] == [1, 6, 12, 5, 6]
    ini = (src / 'COLUMNS.INI').read_bytes().decode('shift_jis')
    sections = [line[1:-1] for line in ini.splitlines() if line.startswith('[')]
    assert sections[6:] == CAST

    pieces = [('logo', 'Logo', ['logo'], layers['LOGO.VMD'], {})]
    pieces.append(('falling-petals', 'Falling petals', [], layers['HANABIRA.VMD'],
                   dict(frameDelayMs=TICK_MS)))
    pieces += [(f'face-{k:02d}', name, ['portrait', 'character'], [f], {})
               for k, (name, f) in enumerate(zip(FACES, layers['FACE.VMD']))]
    pieces += [(f'message-{k}', title, ['status'], [f], {})
               for k, ((title, _), f) in enumerate(zip(GAMEMESS, layers['GAMEMESS.VMD']))]
    pieces += [(f'save-info-{k}', title, ['memory-card'], [f], {})
               for k, (title, f) in enumerate(zip(SAVEINFO, layers['SAVEINFO.VMD']))]

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    sheet_items = []
    for slug, title, tags, frames, extra in pieces:
        im = image(frames)
        im.save(inbox / f'{slug}.png')
        meta = dict(title=title, **BASE, tags=tags, **extra)
        (inbox / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
        sheet_items.append((title, im.crop((0, 0, W, H))))
        print(f'{slug}: {title}, {len(frames)} frame(s)')

    # The puzzle file the game's web page offered: a data save, its icon in
    # its header like any save's.
    vms = (src / 'DPWWW/HANA2PZL.VMS').read_bytes()
    assert vms[:16] == b'PUZZLE DATA     '
    saves = out / 'saves'
    shutil.rmtree(saves, ignore_errors=True)
    saves.mkdir(parents=True)
    for ext in ('VMS', 'VMI'):
        shutil.copy(src / f'DPWWW/HANA2PZL.{ext}', saves / f'HANA2PZL.{ext}')
    (saves / 'save-icons.json').write_text(json.dumps(dict(
        game=BASE['game'], region='ntsc-j', disc='/DPWWW/HANA2PZL.VMS',
        titles={'HANA2PZL.VMS': 'Puzzle data'}), ensure_ascii=False, indent=1) + '\n')

    # The save icons are TEND files in SYSCG.RQL: at 0x60 the frame count, at
    # 0x80 the palette, then the frames. The program names ICON00.VMA beside
    # the system save's names and ICON01.VMA beside the puzzle file's.
    assert b.find(b'ICON00.VMA') > 0 and b.find(b'ICON01.VMA') > 0
    system = json.loads((REPO / 'content/save-icons/hanagumi-taisen-columns-2/system-file.json').read_text())
    icon = files['ICON00.VMA']
    count = struct.unpack_from('<H', icon, 0x60)[0]
    assert count == len(system['frames']) == 3
    assert palette(icon[0x80:0xA0]) == system['palette']
    assert [icon[0xA0 + 512 * k:0xA0 + 512 * (k + 1)].hex() for k in range(count)] == system['frames']
    print("the archive's System file icon is ICON00.VMA, its palette and all three frames")
    puzzle = files['ICON01.VMA']
    assert struct.unpack_from('<H', puzzle, 0x60)[0] == 1
    assert puzzle[0x80:0xA0] != vms[0x60:0x80]  # not the downloaded file's icon
    print('ICON01.VMA, the icon of the puzzle files the game makes, is not imported (no save to read it from)')

    scale, cols = 3, 8
    rows = (len(sheet_items) + cols - 1) // cols
    sheet = Image.new('RGB', (16 + cols * (W * scale + 12), 40 + rows * (H * scale + 28)), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Hanagumi Taisen Columns 2 (Japan): SYSCG.RQL\'s VMU screens', fill='black')
    for k, (title, im) in enumerate(sheet_items):
        x, y = 16 + (k % cols) * (W * scale + 12), 40 + (k // cols) * (H * scale + 28)
        sheet.paste(im.convert('RGB').resize((W * scale, H * scale), Image.NEAREST), (x, y))
        draw.text((x, y + H * scale + 4), title, fill='black')
    sheet.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
