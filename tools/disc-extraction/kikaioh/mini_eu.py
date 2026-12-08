"""Extract Tech Romancer Mini, the English Kikaioh Mini, from the European disc.

    python3 mini_eu.py <ROMANCER.BIN> <out dir>

Tech Romancer (Europe) writes /GAME/ROMANCER.BIN to the memory card: the same
VMU program as Kikaioh Mini (see mini.py), its text in English (VMS
description ROMANCER MINI, TECH ROMANCER MINI after it), 63281 bytes. The
code up to the art is the same, at the same addresses; the art from 0x8B00 on
is laid out again for the English text, so its addresses differ from the
Japanese program's. Addresses below are offsets into this one.

Writes what mini.py doesn't, or what differs in English:
  ROMANCER.VMS     the program, as a VMU file image
  inbox/           a .png and sidecar per piece for `pnpm icons:import`:
                   the English screens and menus, and every minigame's
                   sprites (see sprites())
  contact-sheet.png
"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from mini import BASE, TICK_MS, bits, from_bytes, pointers, stack

HEADER = b'ROMANCER MINI'  # VMS description, at +0x200
SIZE = 63281
FILE = '/GAME/ROMANCER.BIN'

# The minigames' English names (the Japanese ones in brackets in the notes).
LOVE = ('love-and-punch', 'Love & Punches')
GATTAI = ('mugen-gattai', 'Phantasm Unit')
JANKEN = ('janken-fight', 'Rock-Paper-Scissors')
GAMES = [LOVE, GATTAI, JANKEN]  # the order of 0x1D, the selected minigame

# (stem, title, address, tags): 48x32 stills, drawn whole as in mini.py.
# CAPCOM (0x8CA2) and the minigames' result screens (0x4421, 0x44E1, 0x5ACA,
# 0x5B8A) are the Japanese program's pixels, already in the archive; the
# importer keeps them once.
SCREENS = [
    ('caution', 'Caution: change the battery', 0xA7F7, ['system']),  # 0x11A8
    ('capcom', 'Capcom logo', 0x8CA2, ['logo']),  # 0x121C, 0x1304
    ('copyright', 'Copyright (2000)', 0x8D62, ['letters']),  # 0x124A, 0x1319
    ('money', 'Money', 0x9CCA, ['menu']),  # 0xAF8D
    ('hiscore-' + LOVE[0], f'High score: {LOVE[1]}', 0x985A, ['menu', LOVE[0]]),  # 0xB0E6
    ('hiscore-' + GATTAI[0], f'High score: {GATTAI[1]}', 0x991A, ['menu', GATTAI[0]]),  # 0xB0CA
    ('hiscore-' + JANKEN[0], f'High score: {JANKEN[1]}', 0x99DA, ['menu', JANKEN[0]]),  # 0xB0B0
]
RULES = [(LOVE, 0x9E1A), (GATTAI, 0xA123), (JANKEN, 0xA36A)]  # 0x1D49
TITLE, TITLE_ROWS = 0x8BBE, 6  # 0x12B9, risen by 0x12CF as in mini.py
TITLE_HOLD_MS = 2000

# Menus. The main menu and its sub-menus are built by the same routines as in
# mini.py: 0x13FE clears the buffer, 0x1424 copies a 48x8 header to rows
# 0-7, 0x1451 rows 2-20 of a 40x24 item to rows 10-28, 0x1487 ORs the frame
# (0x8E52) over rows 8-31 and 0x14C6 puts the arrow in the last byte, picked
# by 0x3E & 0x18 (0x8ECA, 0x8EE2, 0x8EFA, 0x8ECA), one step every 7 ticks.
FRAME = 0x8E52
ARROW = [0x8ECA, 0x8EE2, 0x8EFA, 0x8ECA]
ARROW_TICKS = 7
MAIN = (0x8E22, [  # 0x1368; items by 0x1B
    ('play', 'Play game', 0x8F12),
    ('hiscores', 'Hi-scores', 0x8F8A),
    ('money', 'Earnings', 0x9002),
    ('sound', 'Sound', 0x907A),
])
# Hi-scores (0x15F6, header 0x982A) and Mini game (0x187A, header 0x916A)
# show the minigame picked by 0x1D, or the locked item (0x97B2) for one not
# yet opened (0x3D counts those open). Items, by 0x1D: 0x919A, 0x9212, 0x928A.
ITEMS = [0x919A, 0x9212, 0x928A]
LOCKED = 0x97B2
# Mini game swaps an open minigame's item with its picture every 91 ticks
# (0x1924: 0x1A counts 90 down; 0x24 picks), as the start menu does.
PICTURES = [0x964A, 0x96C2, 0x973A]
SWAP_TICKS = 91
# Sound (0x1770, header 0x9A9A): on (0x9ACA) or off (0x9B42), by 0x26.
SOUND = (0x9A9A, [('on', 'Sound on', 0x9ACA), ('off', 'Sound off', 0x9B42)])
# The start menu (0x1A44), after picking a minigame: 0x1A95 copies the
# minigame's item (40x24) to rows 0-23, 0x1ACA rows 0-4 of START (0x9D8A) or
# GUIDE (0x9DBA) to rows 24-28, 0x1AF7 ORs its frame (0x9C32, 40x19) over
# rows 13-31 and 0x1B36 its arrow (8x19) in the last byte of rows 13-31,
# picked by 0x3E & 0x18: 0x9C91, 0x9CB7, 0x9CA4, 0x9C91. 0x1BE6 swaps the
# item with its picture every 91 ticks.
START = [('start', 'Start', 0x9D8A), ('guide', 'Guide', 0x9DBA)]
START_FRAME = 0x9C32
START_ARROW = [0x9C91, 0x9CB7, 0x9CA4, 0x9C91]


def menu(prog, header, item, arrow):
    """The menu buffer as 0x1424, 0x1451, 0x1487 and 0x14C6 build it."""
    buf = bytearray(192)
    buf[0:48] = prog[header:header + 48]
    for r in range(19):
        src = item + 10 + 5 * r
        buf[60 + 6 * r:60 + 6 * r + 5] = prog[src:src + 5]
    for r in range(24):
        for c in range(5):
            buf[48 + 6 * r + c] |= prog[FRAME + 5 * r + c]
        buf[53 + 6 * r] = prog[arrow + r]
    return bytes(buf)


def start_menu(prog, item, label, arrow):
    """The start menu's buffer as 0x1A95, 0x1ACA, 0x1AF7 and 0x1B36 build it."""
    buf = bytearray(192)
    for r in range(24):
        buf[6 * r:6 * r + 5] = prog[item + 5 * r:item + 5 * r + 5]
    buf[144:174] = prog[label:label + 30]
    for r in range(19):
        for c in range(5):
            buf[78 + 6 * r + c] |= prog[START_FRAME + 5 * r + c]
        buf[83 + 6 * r] = prog[arrow + r]
    return bytes(buf)


def swapping(draw, item, picture, arrows):
    """Frames, one per arrow step, of a screen whose item swaps with its
    picture every SWAP_TICKS: 52 steps of 7 ticks bring both back to start."""
    assert SWAP_TICKS == 13 * ARROW_TICKS
    return [from_bytes(draw(picture if k // 13 % 2 else item, arrows[k % 4])) for k in range(52)]


def art(prog, a, w, h, masked=False, plane='image'):
    """w x h at a ('1', 0 = lit). Masked: each row is the mask's bytes then
    the image's; the mask (0 = opaque) is shown lit where the sprite is."""
    bpr = (w + 7) // 8
    step = 2 * bpr if masked else bpr
    im = Image.new('1', (w, h), 1)
    px = im.load()
    for y in range(h):
        row = prog[a + y * step:a + (y + 1) * step]
        data = row[bpr:] if masked and plane == 'image' else row[:bpr]
        for x in range(w):
            if (data[x // 8] >> (7 - x % 8) & 1) ^ (plane == 'mask'):
                px[x, y] = 0
    return im


def column(images):
    out = Image.new('1', (max(i.width for i in images), sum(i.height for i in images)), 1)
    y = 0
    for im in images:
        out.paste(im, (0, y))
        y += im.height
    return out


def table(prog, a, n):
    """n big-endian pointers at a."""
    return [prog[a + 2 * i] << 8 | prog[a + 2 * i + 1] for i in range(n)]


def size(w, h, masked=False):
    return (w + 7) // 8 * h * (2 if masked else 1)


def back_to_back(frames, n, what):
    assert all(b - a == n for a, b in zip(frames, frames[1:])), f'{what}: frames not back to back'


def shifted(prog, t, w, h):
    """A table of 8 copies of a masked sprite pre-shifted right 0-7 dots, for
    the game to pick by x & 7: checks copy k is copy 0 shifted k (the mask
    filled with 1s on the left), and returns copy 0's address."""
    bpr = (w + 7) // 8
    full = (1 << 8 * bpr) - 1

    def row(a, y, plane):
        r = prog[a + 2 * bpr * y:a + 2 * bpr * (y + 1)]
        return int.from_bytes(r[bpr:] if plane == 'image' else r[:bpr], 'big')

    copies = table(prog, t, 8)
    for k, c in enumerate(copies):
        for y in range(h):
            i0, m0 = row(copies[0], y, 'image'), row(copies[0], y, 'mask')
            assert row(c, y, 'image') == i0 >> k and i0 & ((1 << k) - 1) == 0, f'{t:#x}: copy {k}'
            assert row(c, y, 'mask') == m0 >> k | (full ^ full >> k), f'{t:#x}: copy {k} mask'
    return copies[0]


def sprites(prog):
    """(stem, title, image, tags, address, glyph height or None) for each
    minigame's art: one sprite per stored bitmap or set of same-size frames,
    the frames one under the next in the game's order. Masked sprites come
    with a "-mask" sprite. Every pointer table is checked against the bytes.

    The games draw into the work RAM buffer with 0xA8D1 (copy), 0xA904 (OR),
    0xA939 (AND), parameters as mini.py's 0xA8F7 (whose English address this
    is), and 0xA9A6 reads entry ACC of the pointer table at [0x8B:0x8A].
    Phantasm Unit and Love & Punches have routines of their own (see each).
    """
    out = []

    def add(stem, title, frames, w, h, tags, masked=False, glyphs=True):
        im = column([art(prog, a, w, h, masked) for a in frames])
        gh = h if glyphs and len(frames) > 1 else None
        out.append((stem, title, im, tags, frames[0], gh))
        if masked:
            mask = column([art(prog, a, w, h, True, 'mask') for a in frames])
            out.append((stem + '-mask', title + ' (mask)', mask, tags, frames[0], gh))

    # Rock-Paper-Scissors (Janken Fight!), run from 0x7FD2.
    key, name = JANKEN
    rps = ['minigame', key]
    add('rps-cursor', f'{name}: cursor', [0x4C16], 8, 8, rps)  # 0xA9C1
    hands = table(prog, 0x49F0, 4)  # 0xAE4A: rock, scissors, paper, super
    back_to_back(hands, size(24, 32), 'hands')
    add('rps-hands', f'{name}: hands', hands, 24, 32, rps + ['hands'])
    names = table(prog, 0x49F8, 8)  # 0xA9F6: the opponents list
    back_to_back(names, size(32, 8), 'names')
    add('rps-names', f"{name}: fighters' names", names, 32, 8, rps + ['letters'])
    count = table(prog, 0x4A96, 4)  # 0xAB48, ORed: 0xAC counts down
    back_to_back(count, size(16, 8), 'countdown')
    add('rps-countdown', f'{name}: countdown', count, 16, 8, rps + ['digits'])
    stages = table(prog, 0x4A6E, 20)  # 0xAB13 by 0x9E, after the VS plate
    back_to_back([0x4EDE] + stages, size(24, 10), 'stages')
    add('rps-vs-plate', f'{name}: VS plate', [0x4EDE], 24, 10, rps)
    add('rps-stages', f'{name}: stage numbers', stages, 24, 10, rps + ['digits'])
    add('rps-vs', f'{name}: vs', [0x5154], 16, 10, rps)  # 0xAAFA, ORed
    labels = table(prog, 0x4A08, 3)  # 0xAE2D by 0xAD: won, lost, the end
    back_to_back(labels, size(48, 7), 'labels')
    add('rps-banners', f'{name}: WIN!, LOSE and GAME OVER', labels, 48, 7, rps + ['banner'])
    for stem, what, t in (('win', 'won', 0x4A4E), ('lose', 'lost', 0x4A5E)):  # 0xADC7, 0xAE07 by 0x8D
        f = table(prog, t, 8)
        back_to_back(f, size(32, 32), what)
        # the eighth fighter's is a whole screen (see SCREENS_RPS)
        add(f'rps-{stem}', f'{name}: fighters who {what}', f[:7], 32, 32, rps + ['character'])
    add('rps-continue', f'{name}: continue or exit', [0x5A66], 40, 20, rps + ['letters'])  # 0xAE7D
    for side, ta, tb in (('left', 0x4A0E, 0x4A1E), ('right', 0x4A2E, 0x4A3E)):
        # 0xAAA4: two frames a fighter, toggled every 4 ticks (0xAF65)
        f = [v for pair in zip(table(prog, ta, 8), table(prog, tb, 8)) for v in pair]
        back_to_back(f, size(24, 32), 'standing')
        add(f'rps-standing-{side}', f'{name}: fighters standing ({side})', f, 24, 32, rps + ['character'])
    # Poses by 0xC3/0xC4 (0xABD1). The attack is 40 wide for fighters 1, 2,
    # 4, 5 and 7 (0xAC7C, 0xAD6B), 32 for the rest; each left copy is
    # stored before its right one.
    wide = {1, 2, 4, 5, 7}
    left, right = table(prog, 0x4AC6, 8), table(prog, 0x4AF6, 8)
    a = left[0]
    for c in range(8):
        w = 40 if c in wide else 32
        assert left[c] == a and right[c] == a + size(w, 32), 'attack poses'
        a += 2 * size(w, 32)
    for side, t in (('left', left), ('right', right)):
        for w in (32, 40):
            cs = [c for c in range(8) if (c in wide) == (w == 40)]
            add(f'rps-attack-{side}-{w}', f'{name}: attacks ({side}, {w} wide)', [t[c] for c in cs], w, 32,
                rps + ['character'])
    left, right = table(prog, 0x4AD6, 8), table(prog, 0x4B06, 8)
    assert all(right[c] == left[c] + 128 for c in range(8)), 'guard poses'
    add('rps-guard-left', f'{name}: guards (left)', left, 32, 32, rps + ['character'])
    add('rps-guard-right', f'{name}: guards (right)', right, 32, 32, rps + ['character'])
    left, right = table(prog, 0x4AE6, 8), table(prog, 0x4B16, 8)
    assert all(left[c] == right[c] + 96 for c in range(8)) and left[7] + 96 == 0x7F8A, 'dazed poses'
    add('rps-dazed-left', f'{name}: dazed (left)', left, 24, 32, rps + ['character'])
    add('rps-dazed-right', f'{name}: dazed (right)', right, 24, 32, rps + ['character'])
    # Stars over a dazed fighter (0xAC23): its mask is a bitmap of its own,
    # 0x7F9A ANDed, then 0x7F8A ORed.
    out.append(('rps-stars', f'{name}: stars', art(prog, 0x7F8A, 16, 8), rps, 0x7F8A, None))
    mask = art(prog, 0x7F9A, 16, 8).point(lambda v: 255 - v)
    out.append(('rps-stars-mask', f'{name}: stars (mask)', mask, rps, 0x7F9A, None))
    digits = table(prog, 0x4A9E, 10)  # 0xAEED: dark on lit, two to three bytes
    back_to_back(digits, size(16, 8), 'inverted digits')
    add('rps-score-digits', f'{name}: score digits', digits, 16, 8, rps + ['font', 'digits'])
    digits = table(prog, 0x4AB2, 10)  # 0xAF0D, over G GET!! (0x5ACA)
    back_to_back(digits, size(8, 8), 'digits')
    add('rps-digits', f'{name}: digits', digits, 8, 8, rps + ['font', 'digits'])

    # Phantasm Unit (Mugen Gattai!!), run from 0x1D79. 0x2C91 builds each
    # frame in a buffer of its own, 8 bytes a row (the screen is bytes 1-6
    # of rows 8-39), with masked blits of its own (0x2AB2, 0x2AF9, 0x2B4F).
    key, name = GATTAI
    pu = ['minigame', key]
    # The walls, read from the bottom up (row (0x94 - r) & 63): kept as stored.
    add('pu-walls', f'{name}: walls', [0x2C11], 16, 64, pu)
    add('pu-explosion', f'{name}: explosion', [shifted(prog, 0x30C1, 24, 16)], 24, 16, pu, masked=True)
    add('pu-ship', f'{name}: ship', [shifted(prog, 0x33D1, 24, 8)], 24, 8, pu, masked=True)
    add('pu-partner', f'{name}: partner', [shifted(prog, 0x3561, 24, 8)], 24, 8, pu, masked=True)
    # Six objects, picked by their type byte (0xB4 on) and its bit 7.
    objects = [shifted(prog, t, 16, 7) for t in (0x3BA1, 0x3AB1, 0x39C1, 0x38D1, 0x37E1, 0x36F1)]
    add('pu-objects', f'{name}: objects', objects, 16, 7, pu, masked=True)
    # Timer digits, 4x5 in a nibble: 0x2E92 ORs the tens, 0x2E64 copies the ones.
    add('pu-timer-tens', f'{name}: timer tens', [0x3009 + 5 * d for d in range(10)], 8, 5, pu + ['font', 'digits'])
    add('pu-timer-ones', f'{name}: timer ones', [0x303B + 5 * d for d in range(10)], 8, 5, pu + ['font', 'digits'])
    # Banners, copied by 0x2F1B to rows 13-19.
    for stem, title, a in (('lives-2', 'two lives', 0x306D), ('lives-1', 'one life', 0x3097),
                           ('time-over', 'TIME OVER', 0x45A1), ('start', 'START', 0x8B6A),
                           ('game-over', 'GAME OVER', 0x8B94)):
        add(f'pu-{stem}', f'{name}: {title}', [a], 48, 7, pu + ['banner'])
    stages = table(prog, 0x8A8E, 5)  # 0x2ED1 by the stage, 0x80
    back_to_back(stages, size(48, 7), 'stage banners')
    add('pu-stages', f'{name}: STAGE 1-5', stages, 48, 7, pu + ['banner'])
    # The stage clear's frames as stored (see SCREENS_PU for what's shown):
    # back to back in reverse, rows 26-31 never drawn from them, 7 of them
    # still carrying a Japanese シンクロ率 there.
    clear = table(prog, 0x3C91, 8)
    assert clear == [0x41E1 - 192 * i for i in range(8)], 'stage clear frames'
    add('pu-stage-clear', f'{name}: stage clear (as stored)', clear, 48, 32, pu, glyphs=False)
    add('pu-gauge', f'{name}: sync gauge', [0x45CB + 12 * i for i in range(12)], 16, 6, pu + ['digits'])  # 0x2018
    add('pu-result-digits-left', f'{name}: result digits (left)', [0x465B + 6 * d for d in range(10)], 8, 6,
        pu + ['font', 'digits'])  # 0x253B
    add('pu-result-digits-right', f'{name}: result digits (right)', [0x4697 + 6 * d for d in range(10)], 8, 6,
        pu + ['font', 'digits'])  # 0x2543
    add('pu-total-digits', f'{name}: total digits', [0x46D3 + 8 * d for d in range(10)], 8, 8,
        pu + ['font', 'digits'])  # 0x2584, over TOTAL (0x44E1)
    add('pu-block', f'{name}: block', [0x26D3], 8, 8, pu)  # 0x269F, round the screen's edge by 0x25DB

    # Love & Punches, run from 0xB193: two 24x32 windows straight on the
    # LCD (0xB4BF right, 0xB5A3 left). 0xBBBD picks one of 5 groups of 6
    # sequences (0xBBFD), lists of frames ended by 0; entry 8 is the face to
    # hit. Each group's faces: 7 and 7 frames either side of a strip (24x92)
    # whose rows 0-31 are the blank face every sequence starts and ends on
    # and rows 32-63 the face to hit, which two sequences scroll through 4
    # rows a tick; then two sets of 5.
    key, name = LOVE
    lp = ['minigame', key, 'portrait']
    w16 = lambda a: prog[a] << 8 | prog[a + 1]  # noqa: E731
    for g in range(5):
        seqs = []
        for s in range(6):
            sp, seq = w16(0xBBFD + 16 * g + 2 * s), []
            while w16(sp):
                seq.append(w16(sp))
                sp += 2
            seqs.append(seq)
        s0, s1, s2, s3, s4, s5 = seqs
        blank, hit = s0[0], s0[8]
        a7, b7, c5, d5 = s0[1:8], s0[9:16], s4[2:7], s5[2:7]
        assert s0[16] == blank and s1 == [blank] + s0[15:8:-1] + [hit] + s0[7:0:-1] + [blank], g
        assert s2 == [blank + 12 * k for k in range(16)] + [blank] and s3 == [blank] + s2[15:0:-1] + [blank], g
        assert hit == blank + 96 and a7[-1] + 96 == blank and blank + 276 == b7[0], g
        assert s4 == [blank] * 2 + c5 + [hit] * 3 + c5[::-1] + [blank] * 2, g
        assert s5 == [blank] * 2 + d5 + [hit] * 3 + d5[::-1] + [blank] * 2, g
        for f in (a7, b7, c5 + d5):
            back_to_back(f, 96, f'group {g}')
        assert b7[-1] + 96 == c5[0], g
        add(f'lp-{g + 1}-strip', f'{name}: face {g + 1}, strip', [blank], 24, 92, lp)
        add(f'lp-{g + 1}', f'{name}: face {g + 1}', a7 + b7 + c5 + d5, 24, 32, lp)
    # 0xB85F: Kiss is right for the first face, PUNCH for the others (0xB872).
    add('lp-reactions', f'{name}: KISS and PUNCH', [0xF2E9, 0xF349], 24, 32, ['minigame', key])
    for stem, title, a in (('get-ready', 'GET READY', 0xF3A9), ('go', 'GO!', 0xF3F1), ('time-over', 'TIME OVER', 0xF439)):
        add(f'lp-{stem}', f'{name}: {title}', [a], 48, 12, ['minigame', key, 'banner'])  # 0xB687, rows 10-21
    lpd = ['minigame', key, 'font', 'digits']
    add('lp-timer-tens', f'{name}: timer tens', [0xF601 + 8 * d for d in range(4)], 8, 8, lpd)  # 0xB7B9
    add('lp-timer-ones', f'{name}: timer ones', [0xF621 + 8 * d for d in range(10)], 8, 8, lpd)
    add('lp-score-digits', f'{name}: score digits', [0xF671 + 8 * d for d in range(11)], 8, 8, lpd)  # 0xB764
    # 0-9, blank, + and -, 4x8 in the low nibble (0xB6C6)
    add('lp-popup-digits', f'{name}: score popup digits', [0xF6C9 + 8 * d for d in range(13)], 8, 8, lpd)

    # Shared: the small digits, 4x5 in a nibble, right half (table 0x7FBE)
    # then left (0x7FAA): the money screen, the high scores and the
    # Rock-Paper-Scissors fighters' list.
    right, left = table(prog, 0x7FBE, 10), table(prog, 0x7FAA, 10)
    back_to_back(right + left, 6, 'small digits')
    add('small-digits-right', 'Small digits (right)', right, 8, 6, ['minigame', 'font', 'digits'])
    add('small-digits-left', 'Small digits (left)', left, 8, 6, ['minigame', 'font', 'digits'])
    # Never drawn: nothing loads or points at these.
    unused = ['minigame', 'unused']
    add('unused-digits', 'Digits', [0x88E2 + 8 * d for d in range(10)], 8, 8, unused + ['font', 'digits'])
    # 0x8932-0x8A8D, also in the Japanese program: a menu header and box,
    # a larger explosion, READY. They fill it exactly.
    assert 0x8932 + size(48, 8) + size(48, 24) + size(24, 18, True) + size(48, 8) == 0x8A8E
    add('unused-menu-header', 'Menu header (Japanese)', [0x8932], 48, 8, unused + ['menu'])
    add('unused-menu-box', 'Menu box', [0x8962], 48, 24, unused + ['menu'])
    add('unused-explosion', 'Explosion (larger)', [0x89F2], 24, 18, unused, masked=True)
    add('unused-ready', 'READY', [0x8A5E], 48, 8, unused + ['banner'])
    return out


# Whole screens the minigames draw (0xAE1B, 0xB687): the eighth
# Rock-Paper-Scissors fighter's win and loss (0x4A4E[7], 0x4A5E[7]) and Love &
# Punches' results (0xB288, 0xB2E2), digits written over them.
SCREENS_RPS = [
    ('rps-win-8', f'{JANKEN[1]}: the eighth fighter won', 0x4A4E, ['minigame', JANKEN[0], 'character']),
    ('rps-lose-8', f'{JANKEN[1]}: the eighth fighter lost', 0x4A5E, ['minigame', JANKEN[0], 'character']),
]
SCREENS_LP = [
    ('lp-total', f'{LOVE[1]}: total', 0xF481, ['minigame', LOVE[0]]),
    ('lp-result', f'{LOVE[1]}: result', 0xF541, ['minigame', LOVE[0]]),
]
# Phantasm Unit's stage clear: 0x2034 shows the 8 frames of table 0x3C91 a
# tick each, 0x20FB sending their top 26 rows and the bottom 6 from 0x3D3D
# (SYNC); then 0x2098 and 0x20AF swap 0x42A1 and 0x4361 every 8 ticks, the
# bottom 6 rows from 0x433D.
CLEAR_HOLD_MS = 1000  # for playback: the swapping follows


def stage_clear(prog):
    def screen(a, bottom):
        return from_bytes(prog[a:a + 156] + prog[bottom:bottom + 36])

    anim = [screen(a, 0x3D3D) for a in table(prog, 0x3C91, 8)]
    blink = [screen(a, 0x433D) for a in (0x42A1, 0x4361)]
    return anim, blink


def main(src, out):
    b = Path(src).read_bytes()
    assert b[0x200:0x200 + len(HEADER)] == HEADER and b[0] == 0x21 and len(b) >= SIZE, 'not Tech Romancer Mini'
    prog = b[:SIZE]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'ROMANCER.VMS').write_bytes(prog)
    inbox = out / 'inbox'
    if inbox.exists():
        shutil.rmtree(inbox)
    inbox.mkdir()

    pieces = []  # (stem, image, meta)

    def piece(stem, title, im, tags, **extra):
        meta = dict(title=title, **BASE, tags=['minigame'] + tags, **extra)
        pieces.append((stem, im, meta))

    frames = [from_bytes(prog[TITLE + 6 * r:TITLE + 6 * r + 192]) for r in range(TITLE_ROWS + 1)]
    piece('title', 'Tech Romancer Mini title screen', stack(frames), ['logo'],
          frameDelaysMs=[TICK_MS] * TITLE_ROWS + [TITLE_HOLD_MS])
    for stem, title, addr, tags in SCREENS:
        piece(stem, title, bits(prog, addr, 48, 32), tags)
    for (key, name), t in RULES:
        pages, end = pointers(prog, t)
        assert pages == [end + 192 * k for k in range(len(pages))], f'{name}: pages not back to back'
        for k, a in enumerate(pages):
            piece(f'rules-{key}-{k + 1}', f'{name} rules ({k + 1}/{len(pages)})', bits(prog, a, 48, 32),
                  ['letters', key])

    arrow_ms = ARROW_TICKS * TICK_MS

    def arrows(stem, title, header, item, tags):
        frames = [from_bytes(menu(prog, header, item, a)) for a in ARROW]
        piece(stem, title, stack(frames), ['menu'] + tags, frameDelayMs=arrow_ms)

    header, items = MAIN
    for stem, title, item in items:
        arrows(f'menu-{stem}', f'Menu: {title}', header, item, [])
    for (key, name), item in zip(GAMES, ITEMS):
        arrows(f'menu-hiscores-{key}', f'Hi-scores menu: {name}', 0x982A, item, [key])
    arrows('menu-hiscores-locked', 'Hi-scores menu: locked', 0x982A, LOCKED, [])
    for (key, name), item, pic in zip(GAMES, ITEMS, PICTURES):
        frames = swapping(lambda i, a: menu(prog, 0x916A, i, a), item, pic, ARROW)
        piece(f'menu-minigame-{key}', f'Mini game menu: {name}', stack(frames), ['menu', key],
              frameDelayMs=arrow_ms)
    arrows('menu-minigame-locked', 'Mini game menu: locked', 0x916A, LOCKED, [])
    header, items = SOUND
    for stem, title, item in items:
        arrows(f'menu-sound-{stem}', f'Sound menu: {title}', header, item, [])
    for (key, name), item, pic in zip(GAMES, ITEMS, PICTURES):
        for stem, title, label in START:
            frames = swapping(lambda i, a: start_menu(prog, i, label, a), item, pic, START_ARROW)
            piece(f'start-{key}-{stem}', f'{name}: {title.lower()}', stack(frames), ['menu', key],
                  frameDelayMs=arrow_ms)

    for stem, title, t, tags in SCREENS_RPS:
        a = table(prog, t, 8)[7]
        assert a == table(prog, t, 8)[6] + size(32, 32), title
        pieces.append((stem, bits(prog, a, 48, 32), dict(title=title, **BASE, tags=tags)))
    for stem, title, a, tags in SCREENS_LP:
        pieces.append((stem, bits(prog, a, 48, 32), dict(title=title, **BASE, tags=tags)))
    anim, blink = stage_clear(prog)
    piece('pu-stage-clear', f'{GATTAI[1]}: stage clear', stack(anim), [GATTAI[0]],
          frameDelaysMs=[TICK_MS] * 7 + [CLEAR_HOLD_MS])
    piece('pu-g-get', f'{GATTAI[1]}: G GET!!', stack(blink), [GATTAI[0]], frameDelayMs=8 * TICK_MS)
    for stem, title, im, tags, addr, gh in sprites(prog):
        meta = dict(title=title, **BASE, tags=tags, sprite=True, source={'file': FILE, 'offset': addr})
        if gh:
            meta['glyphs'] = {'height': gh}
        pieces.append((f'sprite-{stem}', im, meta))

    stems = [p[0] for p in pieces]
    assert len(stems) == len(set(stems)), 'two pieces share a file name'
    for stem, im, meta in pieces:
        im.save(inbox / f'tech-romancer-mini-{stem}.png')
        (inbox / f'tech-romancer-mini-{stem}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(len(pieces), 'pieces ->', inbox)

    S, pad, cols = 3, 12, 6
    cw, chh = 48 * S + pad, 32 * S + pad + 14
    rows = (len(pieces) + cols - 1) // cols
    cs = Image.new('RGB', (cols * cw + pad, rows * chh + pad), '#f5f2e9')
    d = ImageDraw.Draw(cs)
    for n, (stem, im, _) in enumerate(pieces):
        x, y = pad + n % cols * cw, pad + n // cols * chh
        d.text((x, y), stem[:24], fill='black')
        first = im.crop((0, 0, 48, 32)).convert('RGB')
        cs.paste(first.resize((48 * S, 32 * S), Image.NEAREST), (x, y + 14))
    cs.save(out / 'contact-sheet.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
