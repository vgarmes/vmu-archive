"""Pull the three VMU programs off Sengoku Turb: Fanfan I Love Me
Dunce-doublentendre's disc: VMChan SET1 and SET2 (VMちゃん, a pet) and Dot I
Love Me (ドットアイラブミー, a picture gallery).

    python3 vmu.py <files dir> <out dir>

<files dir> holds /VMCHAN/DAT/VMC_SET1._VM, VMC_SET2._VM and
/USERDOT/DAT/DOTILOVE._VM as copied by `disc.py`. Writes:
- screens/<name>.png, frames stacked top to bottom (dark = lit, as
  `pnpm icons:import` reads it);
- manifest.json, what each one is and where it came from (read by prep.py);
- saves/*.VMS and saves/save-icons.json: the programs as they sit on the disc,
  for `pnpm saveicons:import`;
- contact-sheet.png.

Redump `Sengoku Turb - Fanfan I Love Me Dunce-doublentendre (Japan)`. See
content/games/sengoku-turb-fanfan-i-love-me-dunce-doublentendre.md.
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 48, 32
ROW = W // 8

# Every screen is sent in two halves: the code sets TRH:TRL with
# `mov #0,acc / add #lo / st trl / mov #0,acc / add #hi / st trh` and calls a
# routine that copies 96 bytes (16 rows, 1 bit a dot, high bit first, 1 = lit)
# into one XRAM bank. The top half's routine comes first, then the bottom's,
# 96 bytes on.
LOAD = re.compile(rb'\x23\x00\x00\x81(.)\x13\x04\x23\x00\x00\x81(.)\x13\x05\x20(..)', re.S)

# The base timer interrupt (vector 0x1B) runs the BIOS's clock handler, then
# the program's own counter. Assuming the BIOS's half-second tick:
TICK = 500
FLIP = 3 * TICK      # VMChan's 0x2B8D flips the pet's frame every 3 ticks
CREDIT = 4 * TICK    # each copyright screen waits for 4 ticks
TITLE = 60 * TICK    # the title waits 60 ticks for A+B, then the credits again

VMCHAN = {1: '/VMCHAN/DAT/VMC_SET1._VM', 2: '/VMCHAN/DAT/VMC_SET2._VM'}
DOT = '/USERDOT/DAT/DOTILOVE._VM'
# Screens VMChan's code shows, in code order (0x10A9 on): the baby, the baby
# raised, then stages 2, 3 and 4 (each its special pair, then forms 1-9 as
# 0x2ABA numbers them), the same 27 forms raised 2 rows (pressing A), and the
# no battery, two copyright and title screens.
STAGES = (2, 3, 4)
FORMS = 9


def screen(b, a):
    return [[b[a + y * ROW + x // 8] >> (7 - x % 8) & 1 for x in range(W)] for y in range(H)]


def loads(b):
    """(top half address, routine) for each screen the program shows, in code order."""
    halves = [(m.group(2)[0] << 8 | m.group(1)[0], int.from_bytes(m.group(3), 'big'))
              for m in LOAD.finditer(b)]
    top, bottom = halves[0][1], halves[1][1]
    shows = []
    for (a, r), (c, s) in zip(halves[::2], halves[1::2]):
        assert (r, s, c - a) == (top, bottom, 96), (hex(a), hex(c))
        shows.append(a)
    return shows


def main(files, out):
    files, out = Path(files), Path(out)
    if out.exists():
        shutil.rmtree(out)
    for d in ('screens', 'saves'):
        (out / d).mkdir(parents=True)
    manifest, sheet = [], []

    def emit(name, frames, source, offsets, **meta):
        img = Image.new('1', (W, H * len(frames)), 1)
        for k, f in enumerate(frames):
            for y in range(H):
                for x in range(W):
                    if f[y][x]:
                        img.putpixel((x, k * H + y), 0)
        img.save(out / 'screens' / f'{name}.png')
        manifest.append(dict(name=name, kind='screens', source=source,
                             offsets=[f'{o:#06x}' for o in offsets], frames=len(frames), **meta))
        sheet.append((name, img))

    def pet(b, a, c):
        return [screen(b, a), screen(b, c)]

    credits = {}
    for n, file in VMCHAN.items():
        b = (files / file.lstrip('/')).read_bytes()
        assert b[0x200:0x210] == f'VMChan SET{n}     '.encode()
        s = loads(b)
        assert len(s) == 4 + 3 * 2 * (1 + FORMS) + 3 * 2 * FORMS + 4
        baby, rest = s[:4], s[4:]
        assert baby[2:] == [baby[0] + 12, baby[1] + 12]
        emit(f'vmchan{n}-stage-1', pet(b, *baby[:2]), file, baby[:2], delay=FLIP, set=n, stage=1)
        main_family, rest = rest[:60], rest[60:]
        raised, rest = rest[:54], rest[54:]
        forms = []
        for i, stage in enumerate(STAGES):
            block = main_family[20 * i:20 * (i + 1)]
            emit(f'vmchan{n}-stage-{stage}-special', pet(b, *block[:2]), file, block[:2],
                 delay=FLIP, set=n, stage=stage, special=True)
            for f in range(FORMS):
                pair = block[2 + 2 * f:4 + 2 * f]
                forms += pair
                emit(f'vmchan{n}-stage-{stage}-form-{f + 1}', pet(b, *pair), file, pair,
                     delay=FLIP, set=n, stage=stage, form=f + 1)
        # Pressing A shows the current frame from 2 rows further on: the pet
        # hops. Each picture is stored 34 rows tall, its last 2 rows empty,
        # so the raised view adds nothing the archive's frames lack.
        assert raised == [a + 12 for a in forms]
        for a in forms + baby[:2]:
            assert not any(b[a + 192:a + 204])
        battery, nec, qnep, title = rest
        emit('battery', [screen(b, battery)], file, [battery], shared=True)
        credits[n] = (b, nec, qnep)
        emit(f'vmchan{n}-title', [screen(b, nec), screen(b, qnep), screen(b, title)], file,
             [nec, qnep, title], delays=[CREDIT, CREDIT, TITLE], poster=2, set=n)
        (out / 'saves' / f'{Path(file).name}.VMS').write_bytes(b)

    b = (files / DOT.lstrip('/')).read_bytes()
    assert b[0x200:0x210] == b'Dot I love Me   '
    s = loads(b)
    pictures, (battery, nec, qnep, title) = s[:36], s[36:]
    # A steps 0x013 through 1-36 and back to 1; each value shows one picture,
    # held until the next press.
    assert pictures == [pictures[0] + 192 * k for k in range(36)]
    for k, a in enumerate(pictures):
        emit(f'dot-picture-{k + 1:02d}', [screen(b, a)], DOT, [a], picture=k + 1)
    emit('battery', [screen(b, battery)], DOT, [battery], shared=True)
    emit('dot-title', [screen(b, nec), screen(b, qnep), screen(b, title)], DOT,
         [nec, qnep, title], delays=[CREDIT, CREDIT, TITLE], poster=2)
    (out / 'saves' / f'{Path(DOT).name}.VMS').write_bytes(b)

    # The low battery and copyright screens are the same in all three.
    for n, (vb, nec2, qnep2) in credits.items():
        assert screen(vb, nec2) == screen(b, nec) and screen(vb, qnep2) == screen(b, qnep)
    battery_entries = [m for m in manifest if m['name'] == 'battery']
    assert len(battery_entries) == 3
    for m in battery_entries[1:]:
        manifest.remove(m)
    sheet = [(n, im) for i, (n, im) in enumerate(sheet)
             if n != 'battery' or i == next(j for j, x in enumerate(sheet) if x[0] == 'battery')]

    (out / 'saves' / 'save-icons.json').write_text(json.dumps(dict(
        game='Sengoku Turb: Fanfan I Love Me Dunce-doublentendre', publisher='NEC Home Electronics',
        year=1999, region='ntsc-j', disc=VMCHAN[1],
        titles={'VMC_SET1._VM.VMS': 'VMChan', 'DOTILOVE._VM.VMS': 'Dot I Love Me'}),
        ensure_ascii=False, indent=1))
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1))

    scale, cols = 2, 10
    cell_w, cell_h = W * scale + 12, H * scale + 24
    rows = (len(sheet) + cols - 1) // cols
    img = Image.new('RGB', (cols * cell_w + 16, rows * cell_h + 50), '#f5f2e9')
    d = ImageDraw.Draw(img)
    d.text((8, 8), 'Sengoku Turb F.I.D.: VMC_SET1/2._VM and DOTILOVE._VM (first frames)', fill='black')
    for i, (name, im) in enumerate(sheet):
        x, y = 8 + (i % cols) * cell_w, 30 + (i // cols) * cell_h
        d.text((x, y), name.replace('vmchan', 'vm'), fill='black')
        first = im.crop((0, 0, W, H)).convert('RGB').resize((W * scale, H * scale), Image.NEAREST)
        img.paste(first, (x, y + 12))
    img.save(out / 'contact-sheet.png')
    print(len(manifest), 'screens ->', out)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
