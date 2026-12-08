"""Pull the screens Sengoku Turb: Fanfan I Love Me Dunce-doublentendre's own
modules send to the VMU while you play.

    python3 modules.py <files dir> <out dir>

<files dir> holds /1ST_READ.BIN, BKTB.BIN, CAMERA.BIN, RACE.BIN, USERDOT.BIN,
VMCHAN.BIN, ZERO.BIN and /USERDOT/DAT/DOTILOVE._VM as copied by `disc.py`.
Writes modules/<name>.png (dark = lit) and modules.json, what each is (read
by prep.py). Run after vmu.py: same <out dir>.

Every module loads at 0x8C010000 and links Sega's pdLcd. Its screens are
48x32 at a byte a dot, stored as shown, and sent whole with the library's
write (flag 3, which turns them 180° as the LCD takes them); a dot is lit when
bit 3 is set (bytes 15 in 1ST_READ and BKTB, 8 in the rest). None animates:
each stays until the next is sent. See content/games/
sengoku-turb-fanfan-i-love-me-dunce-doublentendre.md.
"""
import json
import sys
from pathlib import Path

from PIL import Image

LOAD = 0x8C010000
W, H = 48, 32
SIZE = W * H

# module: (table address, screens). CAMERA's send returns for an index above
# 11 (0x8C057858), so its 13th screen, though asked for, is never sent.
TABLES = {
    '1ST_READ': (0x8C0153B4, 1),
    'BKTB': (0x8C028738, 3),
    'ZERO': (0x8C083830, 12),
    'CAMERA': (0x8C071AD4, 13),
    'RACE': (0x8C048948, 1),
    'USERDOT': (0x8C019A20, 40),
    'VMCHAN': (0x8C01937C, 4),
}
UNUSED = {('CAMERA', 12)}

# What each screen is, by module and index. CAMERA and ZERO share their
# screens but the title (2); USERDOT and VMCHAN reuse their save, OK and NG.
NAMES = {
    ('1ST_READ', 0): 'logo',
    ('BKTB', 0): 'bktb-title', ('BKTB', 1): 'bktb-new-save', ('BKTB', 2): 'bktb-save-found',
    ('ZERO', 0): 'loading', ('ZERO', 1): 'saving', ('ZERO', 2): 'zero-title',
    ('ZERO', 3): 'game-over', ('ZERO', 4): 'sen-mode-1', ('ZERO', 5): 'jin-mode-1',
    ('ZERO', 6): 'jin-mode-2', ('ZERO', 7): 'sen-mode-2', ('ZERO', 8): 'ok', ('ZERO', 9): 'ng',
    ('ZERO', 10): 'selecting', ('ZERO', 11): 'sen-mode-3',
    ('CAMERA', 2): 'camera-title', ('CAMERA', 12): 'camera-gallery',
    ('RACE', 0): 'race-face',
}


def main(files, out):
    files, out = Path(files), Path(out)
    (out / 'modules').mkdir(parents=True, exist_ok=True)
    dot = (files / 'USERDOT/DAT/DOTILOVE._VM').read_bytes()
    seen, manifest = {}, []
    for mod, (addr, count) in TABLES.items():
        b = (files / f'{mod}.BIN').read_bytes()
        for i in range(count):
            o = addr - LOAD + i * SIZE
            raw = b[o:o + SIZE]
            assert set(raw) <= {0, 8, 15}, (mod, i)
            bits = tuple(1 if v else 0 for v in raw)
            where = f'{addr + i * SIZE:#010x}'
            if not any(bits):
                print(f'{mod} #{i} {where}: blank, not kept')
                continue
            if bits in seen:
                print(f'{mod} #{i} {where}: same as {seen[bits]}')
                continue
            if mod == 'USERDOT' and 1 <= i <= 36:
                # The gallery shows the picture you're on: Dot I Love Me's, dot for dot.
                a = 0x1824 + 192 * (i - 1)
                assert bits == tuple(dot[a + y * 6 + x // 8] >> (7 - x % 8) & 1
                                     for y in range(H) for x in range(W))
                print(f'{mod} #{i} {where}: Dot I Love Me picture {i:02d}')
                continue
            name = NAMES[mod, i]
            seen[bits] = f'{mod} #{i}'
            img = Image.new('1', (W, H), 1)
            for k, v in enumerate(bits):
                if v:
                    img.putpixel((k % W, k // W), 0)
            img.save(out / 'modules' / f'{name}.png')
            manifest.append(dict(name=name, kind='modules', source=f'/{mod}.BIN',
                                 index=i, address=where, unused=(mod, i) in UNUSED))
    assert len(manifest) == len(NAMES)
    (out / 'modules.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(len(manifest), 'screens ->', out)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
