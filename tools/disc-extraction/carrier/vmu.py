"""Pull Carrier's VMU screens and the heart monitor's labels out of its program,
and check its save icon.

    python3 vmu.py <folder with 1ST_READ.BIN and ICONDATA.BIN> <out dir>

Writes <out>/inbox/ (each screen as a PNG, dark = lit, with its sidecar, for
`pnpm icons:import`; the ones the game never shows marked unused; the title
replacing the archive's, which had its dots inverted; the heart monitor's
loops, redrawn by re-running its update), <out>/sprites/ (the monitor's three
labels, to import after the inbox, since they name its screens) and
<out>/contact-sheet.png. The save icon is already in the
archive: the script checks ICONDATA.BIN holds it, and writes nothing for it.

Redump `Carrier (Europe) (En,Fr,De,Es)` (T-44901D-50 V1.001). 1ST_READ.BIN
loads at 0x8C010000. Before writing anything it checks, in the program, the
facts the entries rest on. See content/games/carrier.md.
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
SCREEN = W * H  # a byte a dot, 15 lit and 0 not, bottom row first
BASE = dict(game='carrier', publisher='Jaleco', year=2000)

# DRAW (screen number in r4) copies TABLE[n] into the buffer at BUFFER and
# sends it through SEND in mode 1, which sets a dot where the byte has bit 3
# and lays the rows out so the VMU shows the buffer's last row on top.
DRAW, TABLE, TABLE_LOAD = 0x8C0B2258, 0x8C2804F4, 0x8C0B226E
SCREENS = 0x8C27D4F4
SEND, MODE1 = 0x8C291850, 0x8C2CBE8A
# Each row is shifted sideways by AMP * sin(PHASE + row * 2048); only DRAW
# reads the two shorts, and nothing writes them, so the shift is always 0.
PHASE, AMP = 0x8C27D4F0, 0x8C27D4F2
SLOTS = [0, 1, 2, 3, 4, 5, 6, 6, 6, 6, 7]  # TABLE's 11 entries, as screens
ENTRIES = {  # by screen: slug, title, tags, extra sidecar fields
    0: ('carrier-game-mode', 'Game mode', ['menu'], {}),
    1: ('carrier-octagon', 'Octagon', ['unidentified'], {}),
    2: ('carrier-title-screen', 'Title screen', ['logo'], {'replaces': 'carrier-title-screen'}),
    3: ('carrier-jaleco-logo', 'Jaleco logo', ['logo'], {}),
    4: ('carrier-loading', 'Loading', ['status'], {}),
    5: ('carrier-safe', 'Safe', ['status'], {}),
    6: ('carrier-danger', 'Danger', ['status'], {}),
}
BLANK = 7
# Every call of DRAW and the table slot it passes, in the delay slot or just
# before.
CALLS = {
    0x8C010C9A: 10, 0x8C01249A: 2, 0x8C01EBE2: 4, 0x8C020240: 3, 0x8C02052C: 3,
    0x8C0209D2: 10, 0x8C0334F0: 10, 0x8C04333C: 4, 0x8C04335E: 4, 0x8C043378: 4,
    0x8C055C64: 4,
}
DRAW_LOADS = [0x8C010C96, 0x8C012492, 0x8C01EBDE, 0x8C02023C, 0x8C020528, 0x8C0209CE,
              0x8C0334EC, 0x8C043326, 0x8C055C62]

# The memory card code (0x8C099BAE) sends one of four screens, by a state
# byte, to the VMU of the slot in use, through SEND in mode 1.
CARD = 0x8C24702E
CARD_ENTRIES = [  # in memory order: slug, title, the state that shows it
    ('carrier-access', 'Access', 1),
    ('carrier-ok', 'OK', 2),
    ('carrier-error', 'Error', 3),
    (None, None, 0),  # blank, also sent to every port at 0x8C09CF3E
]
CARD_LOADS = {0x8C24702E: [0x8C099C06], 0x8C24762E: [0x8C099C1E], 0x8C247C2E: [0x8C099C36],
              0x8C24822E: [0x8C099BCC, 0x8C09CF28]}

# The heart monitor (one object at 0x8C57F9CC): each update clears its buffer,
# copies a 48x11 label from LABELS[i] into rows 21-31 (the top of the screen),
# and draws a trace from the 48 signed bytes at BEAT.
LABELS, BEAT = 0x8C281600, 0x8C0C32A4
LABEL_W, LABEL_H = 48, 11
LABEL_ENTRIES = [  # by index: slug, title, the colour the game sets with it
    ('carrier-monitor-safe', 'Monitor label: SAFE', 0x7F0ABF0A),
    ('carrier-monitor-danger', 'Monitor label: DANGER', 0x7FBF0A0A),
    ('carrier-monitor-object', 'Monitor label: OBJECT', 0x7FBFBF00),
]
# The three calls that pick a label: (call, index, the colour stored after it)
LABEL_CALLS = [(0x8C03D160, 0, 0x7F0ABF0A), (0x8C03D0AC, 1, 0x7FBF0A0A), (0x8C03D104, 2, 0x7FBFBF00)]

# The monitor's set-up (INIT, called once, from INIT_CALL, with a top level of
# 100) and its update (UPDATE, given the player's level each time). The
# routines that would change what INIT sets (speed, width, gain, a timed
# change of speed, a fade) are never called, so these values hold for good.
INIT, INIT_CALL, UPDATE = 0x8C0BBC78, 0x8C01F9B4, 0x8C0BBF38
COLUMNS = 8       # +1560: columns drawn each update
STEP = 10         # +1564: added to the phase each update, times 1.0
PHASE_END = 768   # the phase goes back to 0 when it reaches this
TOP_LEVEL = 100   # +1566: the level at which the trace is full height
CENTRE, CENTRE_LABELLED = 16, 10  # +1578: the trace's row, counted up from the bottom
LABELLED_SCALE = (21.0, 32.0)     # with a label, the trace is scaled by 21/32
LOOP = -(-PHASE_END // STEP)      # 77 updates
TICK_MS = 1000 / 60  # one update a game loop, assumed 60 Hz (not measured)
MONITOR = [  # slug, title, label index (None: no label), level, tags
    ('carrier-heart-monitor', 'Heart monitor', None, TOP_LEVEL, ['status']),
    ('carrier-heart-monitor-safe', 'Heart monitor: SAFE', 0, TOP_LEVEL, ['status']),
    ('carrier-heart-monitor-danger', 'Heart monitor: DANGER', 1, TOP_LEVEL, ['status']),
    ('carrier-heart-monitor-object', 'Heart monitor: OBJECT', 2, TOP_LEVEL, ['status']),
    ('carrier-heart-monitor-low-level', 'Heart monitor, low level', None, 10, ['status']),
]


def off(addr):
    return addr - LOAD


def at(b, addr, n):
    return b[off(addr):off(addr) + n]


def word16(b, addr):
    return b[off(addr)] | b[off(addr) + 1] << 8


def long(b, addr):
    return struct.unpack_from('<I', b, off(addr))[0]


def literal_loads(b, value):
    out = []
    for o in range(0, len(b) - 1, 2):
        w = b[o] | b[o + 1] << 8
        if w >> 12 == 0xD:
            lit = (o & ~3) + 4 + (w & 0xFF) * 4
            if lit + 4 <= len(b) and struct.unpack_from('<I', b, lit)[0] == value:
                out.append(LOAD + o)
    return out


def r4_before(b, call):
    """The `mov #n,r4` nearest before a call, or in its delay slot."""
    r4 = None
    for j in range(call - 16, call + 4, 2):
        y = word16(b, j)
        if y >> 8 == 0xE4:
            r4 = y & 0xFF
    return r4


def is_jsr(b, addr):
    return word16(b, addr) & 0xF0FF == 0x400B


def check_program(b):
    assert b'pdLcd Ver 1.04' in b
    assert literal_loads(b, TABLE) == [TABLE_LOAD]
    assert [long(b, TABLE + 4 * k) for k in range(11)] == [SCREENS + SCREEN * n for n in SLOTS]
    assert literal_loads(b, DRAW) == DRAW_LOADS
    for call, n in CALLS.items():
        assert is_jsr(b, call), hex(call)
        assert r4_before(b, call) == n, (hex(call), r4_before(b, call))
    # DRAW ends by jumping to SEND with r4 = 1 (mode) and r6 = 1
    assert literal_loads(b, SEND)[2] == 0x8C0B230C
    # mode 1: for each byte, `tst #8,r0` and set the dot's bit
    assert at(b, MODE1, 2) == bytes.fromhex('20e2') and at(b, MODE1 + 14, 2) == bytes.fromhex('08c8')
    # the wobble's shorts: 0, and read only by DRAW
    assert at(b, PHASE, 4) == bytes(4)
    assert literal_loads(b, PHASE) == [0x8C0B226A] and literal_loads(b, AMP) == [0x8C0B2280]
    assert set(at(b, SCREENS, 8 * SCREEN)) == {0, 15}
    assert set(at(b, SCREENS + BLANK * SCREEN, SCREEN)) == {0}
    for addr, loads in CARD_LOADS.items():
        assert literal_loads(b, addr) == loads, hex(addr)
    assert set(at(b, CARD, 4 * SCREEN)) == {0, 15}
    assert set(at(b, CARD + 3 * SCREEN, SCREEN)) == {0}
    labels = [long(b, LABELS + 4 * k) for k in range(3)]
    assert labels == [BEAT + 48 + LABEL_W * LABEL_H * k for k in range(3)]
    assert set(at(b, labels[0], 3 * LABEL_W * LABEL_H)) == {0, 15}
    for call, n, colour in LABEL_CALLS:
        assert is_jsr(b, call) and r4_before(b, call) == n
        # the colour is a literal stored at +56 of the scanner's state
        assert any(long(b, (j & ~3) + 4 + (word16(b, j) & 0xFF) * 4) == colour
                   for j in range(call + 4, call + 12, 2) if word16(b, j) >> 12 == 0xD)
    check_monitor(b)


def check_monitor(b):
    f32 = lambda a: struct.unpack('<f', at(b, a, 4))[0]
    # the set-up, called once with 100 (`mov #100,r4` in the delay slot)
    assert literal_loads(b, 0x8C0BBB78) == [0x8C01F9AE] and word16(b, INIT_CALL + 2) == 0xE464
    assert at(b, INIT + 0x22, 2) == bytes.fromhex('08e3')     # mov #8,r3   -> +1560
    assert at(b, INIT + 0x42, 2) == bytes.fromhex('0ae3')     # mov #10,r3  -> +1564
    assert at(b, INIT + 0x46, 2) == bytes.fromhex('10e3')     # mov #16,r3  -> +1578
    assert at(b, INIT + 0x54, 2) == bytes.fromhex('20e2')     # mov #32,r2  -> +1576
    assert f32(0x8C0BBDD8) == 1.0 and f32(0x8C0C3D54) == 1.0  # gain, speed factor
    assert (f32(0x8C0BC034), f32(0x8C0BC038)) == LABELLED_SCALE
    assert word16(b, 0x8C0BC186) == PHASE_END
    # the label call puts the trace at row 10, taking it away at row 16
    assert at(b, 0x8C0BBEB6, 2) == bytes.fromhex('0ae3') and at(b, 0x8C0BBEE6, 2) == bytes.fromhex('10e2')
    # none of the wrappers that change the speed, width or fade is called
    for w in (0x8C0BBB88, 0x8C0BBB94, 0x8C0BBBA0, 0x8C0BBBAC, 0x8C0BBBB8, 0x8C0BBBBE,
              0x8C0BBBC4, 0x8C0BBBEE, 0x8C0BBC02, 0x8C0BBC12, 0x8C0BBC2E):
        assert struct.pack('<I', w) not in b, hex(w)
    # the update is the only user of the beat
    assert literal_loads(b, BEAT) == [0x8C0BBFDE]


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def monitor_frames(b, label, level):
    """Re-run the update (0x8C0BBF38) once per phase until it loops."""
    beat = [v - 256 if v > 127 else v for v in at(b, BEAT, 48)]
    level = TOP_LEVEL if level > TOP_LEVEL else 0 if level < 0 else max(level, 10)
    scale = f32(f32(1.0 * level) / TOP_LEVEL)
    centre = CENTRE if label is None else CENTRE_LABELLED
    if label is not None:
        scale = f32(f32(scale * LABELLED_SCALE[0]) / LABELLED_SCALE[1])
    strip = at(b, long(b, LABELS + 4 * label), LABEL_W * LABEL_H) if label is not None else None
    frames, phase = [], 0
    for _ in range(LOOP):
        buf = bytearray(SCREEN)

        def put(x, y, v):  # 0x8C0BBDE4 (v = 8) and 0x8C0BBE18 (v = 0)
            if 0 <= x < W and 0 <= y <= 32:
                buf[y * W + x] = v

        if strip:
            buf[21 * W:] = strip
        x = phase >> 4
        prev = saved = None  # r13, and the word the code keeps at @(4,r15)
        for n in range(COLUMNS):
            y = centre + int(beat[x] * scale)  # ftrc: towards 0
            put(x, y, 8)
            if n == 0:
                prev = saved = y
            else:
                step = 1 if y >= prev else -1
                if saved == prev and abs(y - prev) >= 2:
                    put(x - 1, prev, 0)
                    prev += step
                saved = prev
                while prev != y:
                    put(x - 1, prev, 8)
                    prev += step
            x = x + 1 if x + 1 < W else 0
        frames.append(bytes(buf))
        phase += STEP
        if phase >= PHASE_END:
            phase = 0
    return frames


def screen_image(raw, h=H):
    """Bottom row first, as the VMU shows it after mode 1."""
    im = Image.new('1', (W, h), 1)
    rows = [raw[y * W:(y + 1) * W] for y in range(h)][::-1]
    im.putdata([0 if v & 8 else 1 for row in rows for v in row])
    return im


def write(inbox, slug, im, meta):
    im.save(inbox / f'{slug}.png')
    (inbox / f'{slug}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')


def main(src, out):
    src, out = Path(src), Path(out)
    b = (src / '1ST_READ.BIN').read_bytes()
    check_program(b)
    shown = {SLOTS[n] for n in CALLS.values()}
    assert shown == {2, 3, 4, BLANK}

    inbox = out / 'inbox'
    shutil.rmtree(inbox, ignore_errors=True)
    inbox.mkdir(parents=True)
    sheet_items = []
    for n, (slug, title, tags, extra) in ENTRIES.items():
        im = screen_image(at(b, SCREENS + SCREEN * n, SCREEN))
        meta = dict(title=title, **BASE, tags=tags, **({} if n in shown else {'unused': True}), **extra)
        write(inbox, slug, im, meta)
        sheet_items.append((title, im))
        print(f'{SCREENS + SCREEN * n:#x} -> {slug}' + ('' if n in shown else ' (never shown)'))

    title = json.loads((REPO / 'content/icons/carrier-title-screen.json').read_text())
    disc = screen_image(at(b, SCREENS + 2 * SCREEN, SCREEN))
    bits = ''.join('1' if v == 0 else '0' for v in disc.getdata())
    old = bin(int(title['frames'][0], 16))[2:].zfill(W * H)
    if old == bits:
        print("the archive's title screen is the disc's")
    else:
        assert old == ''.join('1' if c == '0' else '0' for c in bits)
        print("the archive's title screen is the disc's, every dot inverted")

    for k, (slug, name, state) in enumerate(CARD_ENTRIES):
        if slug is None:
            continue
        im = screen_image(at(b, CARD + SCREEN * k, SCREEN))
        write(inbox, slug, im, dict(title=name, **BASE, tags=['memory-card']))
        sheet_items.append((name, im))
        print(f'{CARD + SCREEN * k:#x} -> {slug} (state {state})')

    for slug, name, label, level, tags in MONITOR:
        frames = monitor_frames(b, label, level)
        # one frame per update; back-to-back copies merged into one longer frame
        merged, ticks = [], []
        for k, f in enumerate(frames):
            if merged and merged[-1] == f:
                ticks[-1] += 1
            else:
                merged.append(f)
                ticks.append(1)
        bounds = [sum(ticks[:k]) for k in range(len(ticks) + 1)]
        delays = [round(bounds[k + 1] * TICK_MS) - round(bounds[k] * TICK_MS) for k in range(len(ticks))]
        poster = next(k for k in range(len(ticks)) if bounds[k] * STEP >> 4 >= 9)  # the spike in view
        im = Image.new('1', (W, H * len(merged)), 1)
        for k, f in enumerate(merged):
            im.paste(screen_image(f), (0, H * k))
        meta = dict(title=name, **BASE, tags=tags, frameDelaysMs=delays, posterFrame=poster)
        write(inbox, slug, im, meta)
        sheet_items.append((name, screen_image(merged[poster])))
        print(f'heart monitor, label {label}, level {level} -> {slug} '
              f'({LOOP} updates, {len(merged)} frames)')

    # The labels go in their own folder, imported after the screens they're drawn on.
    sprites = out / 'sprites'
    shutil.rmtree(sprites, ignore_errors=True)
    sprites.mkdir(parents=True)
    for k, (slug, name, _) in enumerate(LABEL_ENTRIES):
        addr = BEAT + 48 + LABEL_W * LABEL_H * k
        im = screen_image(at(b, addr, LABEL_W * LABEL_H), LABEL_H)
        screen = next(s for s, _, label, *_ in MONITOR if label == k)
        meta = dict(title=name, **BASE, sprite=True,
                    source=dict(file='/1ST_READ.BIN', offset=off(addr)),
                    drawnAt=[dict(screen=screen, x=0, y=0)])
        write(sprites, slug, im, meta)
        sheet_items.append((name.split(': ')[1], im))
        print(f'{addr:#x} -> {slug} (sprite, on {screen})')

    icon = json.loads((REPO / 'content/save-icons/carrier/save-file.json').read_text())
    raw = (src / 'ICONDATA.BIN').read_bytes()
    assert len(raw) == 32 + 3 * 512
    assert icon['palette'] == palette(raw[:32])
    assert icon['frames'] == [raw[32 + 512 * k:32 + 512 * (k + 1)].hex() for k in range(3)]
    print("ICONDATA.BIN is the archive's save-file.json, palette and all three frames")

    scale, cols = 4, 5
    rows = (len(sheet_items) + cols - 1) // cols
    cell_h = H * scale + 32
    sheet = Image.new('RGB', (16 + cols * (W * scale + 16), 40 + rows * cell_h), '#f5f2e9')
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), 'Carrier (Europe): the VMU art in 1ST_READ.BIN', fill='black')
    for k, (name, im) in enumerate(sheet_items):
        x, y = 16 + (k % cols) * (W * scale + 16), 40 + (k // cols) * cell_h
        sheet.paste(im.convert('RGB').resize((W * scale, im.height * scale), Image.NEAREST), (x, y))
        draw.text((x, y + im.height * scale + 4), name, fill='black')
    sheet.save(out / 'contact-sheet.png')


def palette(raw):
    out = []
    for i in range(16):
        v = int.from_bytes(raw[2 * i:2 * i + 2], 'little')
        a, r, g, bl = (v >> 12) & 15, (v >> 8) & 15, (v >> 4) & 15, v & 15
        out.append('#' + ''.join(f'{n * 17:02x}' for n in (r, g, bl, a)))
    return out


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
