"""Render the authored Shorts mix and voice-over bed into a fresh directory."""
import argparse
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.claude' / 'skills' / 'music-production' / 'scripts'))
from musiclib import midi, model, render, shorts, starter

# Track faders, in dB before effects. Master gain is set separately.
BED_CUTS = {'melody': 6, 'countermelody': 8, 'accent': 4, 'effect': 4}


def versions(project, *, loop=False, light_without=(), bed_lufs=-19):
    if not -30 <= bed_lufs <= -10:
        raise ValueError('Choose a narration target between -30 and -10 LUFS.')
    full = deepcopy(project)
    if loop:
        if full.get('loop', {}).get('start_bar', 0):
            raise ValueError('The score has an intro. Remove --loop to preserve its loop points.')
        full.setdefault('loop', {'start_bar': 0})
    bed = deepcopy(full)
    bed['mix']['target_lufs'] = min(bed['mix'].get('target_lufs', -16), bed_lufs)
    for track in bed['tracks']:
        mix = track['mix']
        mix['level_dbfs'] = max(-60, mix['level_dbfs'] - BED_CUTS.get(track['role'], 0))
    result = {'full': full, 'narration': bed}
    if light_without:
        light = deepcopy(full)
        omit = set(light_without)
        missing = omit - {t['id'] for t in light['tracks']}
        if missing:
            raise ValueError(f'Unknown tracks to remove: {sorted(missing)}')
        light['tracks'] = [t for t in light['tracks'] if t['id'] not in omit]
        if not light['tracks']:
            raise ValueError('Light needs at least one remaining track.')
        if light.get('loop', {}).get('layers'):
            raise ValueError('For layered loops, arrange the light score with its own layers.')
        result['light'] = light
    for variant in result.values():
        model.validate(variant)
    return result


def deliver(source, output, *, draft=False, **options):
    project = model.load_project(source)
    warning = starter.behind_script(source)
    if warning:
        print(warning, file=sys.stderr)
    for hint in shorts.check(project):
        print('Shorts:', hint)
    mixes = versions(project, **options)
    output.mkdir(parents=True, exist_ok=False)
    for name, mix in mixes.items():
        model.save_json(output / f'{name}.json', mix, new=True)
    for name in mixes:
        folder = output / name
        report = render.render(output / f'{name}.json', folder, ROOT / 'music-config.json', draft=draft)
        print(name, report['status'], folder / 'master.wav', flush=True)
        if 'loop' in mixes[name]:
            print('loop', folder / 'loop.wav')
        tempo = midi.read_own(folder / 'composition.mid')['tempos']
        if name == 'full':
            reference = tempo
        elif tempo != reference:
            raise ValueError(f'{name} tempo changed. Keep the lead or set a shared tempo map before syncing to video.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='authored song.json')
    parser.add_argument('output', type=Path, help='fresh folder, e.g. projects/cue/delivery-01')
    parser.add_argument('--draft', action='store_true', help='skip FLAC and final delivery checks')
    parser.add_argument('--loop', action='store_true', help='also fold the tail of a loop-ready arrangement to bar 1')
    parser.add_argument('--light-without', nargs='+', metavar='ID', help='also make a light mix omitting these parts')
    parser.add_argument('--bed-lufs', type=float, default=-19, help='narration master target, capped at the full target')
    args = parser.parse_args()
    try:
        deliver(**vars(args))
    except (ValueError, OSError) as error:
        parser.exit(2, f'ERROR: {error}\n')
