"""Reproducible 8-bar A/B for the local performance settings, with the same banks and faders."""
import argparse
from pathlib import Path
import shutil
import tempfile

from shorts_mix import ROOT, model, render, shorts
from musiclib import audio, compare
from musiclib.builder import Song

CONFIG = ROOT / 'music-config.json'


def exercise(varied):
    song = Song('Shorts performance check', 8, 120, config=CONFIG, performance={'version': 2},
                loop={'start_bar': 0})
    song.section('call', 4).section('reply', 4)
    song.project['mix']['target_lufs'] = -16
    keys = song.part('keys', 'harmony', 'vcsl 0:0', mix={'level_dbfs': -27, 'pan': -.17, 'highpass': 95})
    bass = song.part('bass', 'bass', 'bass_finger 0:0', program=33, mix={'level_dbfs': -24, 'reverb_db': -32})
    lead = song.part('marimba', 'melody', 'vcsl 0:12', mix={'level_dbfs': -24, 'pan': .12})
    shaker = song.part('shaker', 'drums', 'vcsl_world 128:25', mix={'level_dbfs': -33, 'pan': .22})
    kit = song.part('kit', 'drums', 'vcsl_world 128:25', mix={'level_dbfs': -28, 'reverb_db': -25})
    chords = [('Cmaj7', 36, 43, [55, 59, 64]), ('Am7', 33, 40, [55, 60, 64]),
              ('Dm7', 38, 33, [57, 60, 65]), ('G7', 43, 38, [55, 59, 65])]
    motif = [
        [(1,76,.5), (1.75,79,.25), (2.5,81,.5), (3,79,1)],
        [(1.5,76,.5), (2,72,.5), (2.75,71,.25), (3,69,1)],
        [(1,74,.5), (1.75,77,.25), (2.5,81,.5), (3,84,.75)],
        [(1,83,.75), (2,79,.5), (2.5,74,.75)],
        [(1,76,.5), (1.75,79,.25), (2.5,81,.5), (3,79,.5), (4,83,.5)],
        [(1,84,.75), (2.5,79,.5), (3,76,.5), (3.75,72,.25)],
        [(1,74,.5), (1.75,77,.25), (2.5,81,.5), (3,77,.75)],
        [(1,74,.5), (2,71,.5), (2.5,67,.75), (4.5,74,.25)],
    ]
    for bar, line in enumerate(motif, 1):
        chord, root, fifth, voicing = chords[(bar-1) % 4]
        song.harmony(bar, 1, chord)
        for beat in (1.5, 2.5, 3.5, 4.5):
            if varied and (bar, beat) in {(2, 4.5), (4, 3.5), (6, 2.5), (8, 4.5)}:
                continue
            keys.chord(bar, beat, voicing, .36, velocity=68 if beat in (1.5, 3.5) else 60)
        for i, (beat, pitch, length) in enumerate(line):
            lead.note(bar, beat, pitch, length, velocity=(80, 70, 77, 74, 68)[i], phrase=f'm{(bar+1)//2}')
        bass.note(bar, 1, root, 1.35, velocity=82)
        bass.note(bar, 3, fifth, .75, velocity=73)
        for beat, pitch, vel in [(1,41,84), (2,42,71), (3,41,77), (4,42,66)]:
            kit.note(bar, beat, pitch, .3, velocity=vel)
        if varied:
            shorts.shaker_bar(shaker, bar, 71)
        else:
            for step in range(16):
                shaker.note(bar, 1 + step/4, 71, .2, velocity=(72,55,81,58)[step%4])
    if varied:
        shorts.apply(song.project)
    return song


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        work = Path(tmp)
        for name in ['A', 'B']:
            song = exercise(name == 'B')
            source = out / f'{name}.json'
            song.save(source)
            folder = work / name
            report = render.render(source, folder, CONFIG, draft=True)
            print(name, report['status'], report['loop']['integrated_lufs'], report['loop']['true_peak_dbtp'])
            for file, suffix in [('loop.wav', '.wav'), ('composition.mid', '.mid')]:
                shutil.copyfile(folder / file, out / (name + suffix))
        result = compare.compare(work/'A', work/'B')
        clip = compare.clip(audio.load_config(CONFIG), result, out/'A-B.mp3', seconds=16)
        print(clip)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory')
    run(parser.parse_args().output)
