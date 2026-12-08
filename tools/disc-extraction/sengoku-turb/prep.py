"""Turn vmu.py's and modules.py's output into input for `pnpm icons:import`.

    python3 prep.py <out dir from vmu.py and modules.py> <inbox dir>

Writes one PNG and sidecar per screen. A VMChan screen both sets show alike
is imported once, as "VMChan: …"; one that differs is "VMChan 1: …" or
"VMChan 2: …".
"""
import json
import shutil
import sys
from pathlib import Path

# Released in Japan alone.
BASE = dict(game='Sengoku Turb: Fanfan I Love Me Dunce-doublentendre',
            publisher='NEC Home Electronics', year=1999, region='ntsc-j')
PET = ['minigame', 'character']
BKTB = 'Bakutotsu Turb'
MODULES = {
    'logo': dict(title='Logo', tags=['logo']),
    'bktb-title': dict(title=f'{BKTB}: title', tags=['logo']),
    'bktb-new-save': dict(title=f'{BKTB}: new save', tags=['memory-card']),
    'bktb-save-found': dict(title=f'{BKTB}: save found', tags=['memory-card']),
    'zero-title': dict(title='Sengoku Turb', tags=['logo']),
    'camera-title': dict(title='Sengoku Cameraman', tags=['logo']),
    'camera-gallery': dict(title='Gallery mode', tags=['menu']),
    'loading': dict(title='Loading', tags=['memory-card']),
    'saving': dict(title='Saving', tags=['memory-card']),
    'ok': dict(title='OK', tags=['memory-card']),
    'ng': dict(title='NG', tags=['memory-card']),
    'game-over': dict(title='Game over', tags=['status']),
    'selecting': dict(title='Selecting', tags=['menu']),
    'sen-mode-1': dict(title='Sen mode 1', tags=['status']),
    'sen-mode-2': dict(title='Sen mode 2', tags=['status']),
    'sen-mode-3': dict(title='Sen mode 3', tags=['status']),
    'jin-mode-1': dict(title='Jin mode 1', tags=['status']),
    'jin-mode-2': dict(title='Jin mode 2', tags=['status']),
    'race-face': dict(title='Race: face', tags=['portrait']),
}


def meta_for(m, shared):
    name = m['name']
    if m['kind'] == 'modules':
        meta = dict(MODULES[name])
        if m['unused']:
            meta['unused'] = True
    elif name == 'battery':
        meta = dict(title='Replace the battery', tags=['minigame', 'status'])
    elif name == 'dot-title':
        meta = dict(title='Dot I Love Me: title', tags=['minigame', 'logo'])
    elif name.startswith('dot-picture-'):
        meta = dict(title=f'Dot I Love Me: picture {m["picture"]:02d}', tags=['minigame'])
    else:
        who = 'VMChan' if shared else f'VMChan {m["set"]}'
        if name.endswith('-title'):
            meta = dict(title=f'{who}: title', tags=['minigame', 'logo'])
        elif m['stage'] == 1:
            meta = dict(title=f'{who}: stage 1', tags=PET)
        elif m.get('special'):
            meta = dict(title=f'{who}: stage {m["stage"]}, ready to change', tags=PET)
        else:
            meta = dict(title=f'{who}: stage {m["stage"]}, form {m["form"]}', tags=PET)
    if 'delay' in m:
        meta['frameDelayMs'] = m['delay']
    if 'delays' in m:
        meta['frameDelaysMs'] = m['delays']
    if 'poster' in m:
        meta['posterFrame'] = m['poster']
    return dict(**meta, **BASE)


def main(out, inbox):
    out, inbox = Path(out), Path(inbox)
    if inbox.exists():
        shutil.rmtree(inbox)
    inbox.mkdir(parents=True)
    manifest = json.loads((out / 'manifest.json').read_text())
    if (out / 'modules.json').exists():
        manifest += json.loads((out / 'modules.json').read_text())
    png = lambda m: out / m['kind'] / f'{m["name"]}.png'
    n = 0
    for m in manifest:
        shared = False
        if m['name'].startswith('vmchan'):
            other = m['name'].replace(f'vmchan{m["set"]}', f'vmchan{3 - m["set"]}')
            shared = png(m).read_bytes() == (out / 'screens' / f'{other}.png').read_bytes()
            if shared and m['set'] == 2:
                continue
        stem = f'stfid-{m["name"]}'
        shutil.copy(png(m), inbox / f'{stem}.png')
        (inbox / f'{stem}.json').write_text(
            json.dumps(meta_for(m, shared), ensure_ascii=False, indent=1))
        n += 1
    print(n, 'screens to import ->', inbox)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
