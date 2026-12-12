"""Same eight bars on two acoustic palettes. Only the sound sources change."""
import argparse
from pathlib import Path
import shutil
import tempfile

import numpy as np

from shorts_mix import ROOT, render, midi, shorts
from musiclib import audio, compare
from musiclib.builder import Song

CONFIG = ROOT / 'music-config.json'
# Tuple order is baseline, SFZ. The paired patches share these pitches.
PAIRS = {
    'keys': ('vcsl 0:0', 'osiris'),
    'guitar': ('guitar_shiny 0:25', 'emily'),
    'bass': ('bass_sneaky 0:32', 'meatbass'),
    'brushes': ('default 128:40', 'swirly'),
}


def cue(native):
    song = Song('Window Seat', 8, 120, config=CONFIG, loop={'start_bar': 0},
                performance={'version': 2})
    song.section('call', 4, 'Piano picks up the guitar phrase')
    song.section('answer', 4, 'A higher answer drops back into the first chord')
    song.project['mix']['target_lufs'] = -16
    def part(name, role, level, **mix):
        old, new = PAIRS[name]
        args = dict(engine='sfz', sfz=new) if native else dict(instrument=old)
        return song.part(name, role, **args, mix={'level_dbfs':level,'pan':0,'width':1,'lowpass':18000,**mix},
                         performance={'swing': {'unit': .5, 'ratio': .58}})
    keys = part('keys','melody',-22.5,highpass=115,width=.67,pan=-.08,reverb_db=-16)
    guitar = part('guitar','rhythm',-26,highpass=118,lowpass=8000,pan=.23,reverb_db=-18)
    bass = part('bass','bass',-24,highpass=29,lowpass=3800,reverb_db=-29)
    kit = part('brushes','drums',-30,highpass=44,lowpass=9800,width=.58,reverb_db=-23)
    # One pulse for both sets. Rootless guitar grips leave room for the bass.
    changes = [
        ('Dmaj7',[54,61,64],38,45), ('Bm7',[50,57,61],35,42),
        ('Em7',[55,62,66],40,35), ('A7',[55,61,66],33,40),
        ('F#m7',[57,64,68],42,37), ('B7',[57,63,68],35,42),
        ('Em7',[55,62,66],40,35), ('A7',[55,61,66],33,40)]
    theme = [
        [(1,69,.72,78),(2,73,.5,73),(2.5,76,1.22,83),(4,74,.52,66)],
        [(1.5,73,.5,68),(2,71,.83,72),(3.5,66,.86,62)],
        [(1,67,.5,71),(1.5,71,.5,67),(2,74,1.32,79),(3.5,76,.5,72),(4,78,.62,76)],
        [(1,76,.85,71),(2.5,73,.5,65),(3,69,.74,61)],
        [(1,69,.72,71),(2,73,.5,77),(2.5,76,.94,79),(3.5,78,.5,75),(4,81,.73,85)],
        [(1,80,.84,77),(2.5,78,.5,67),(3,75,.88,72),(4.5,73,.46,68)],
        [(1,71,.8,75),(2,67,.5,64),(2.5,69,.5,69),(3,71,1.05,75)],
        [(1.5,73,.5,71),(2,76,.67,75),(3,71,.5,65),(3.5,69,.5,62),(4,64,.68,56)]]
    comp = [[1.5,3.5],[1,2.5,4],[1.5,3],[1,3.5,4.5],[1.5,3],[1,2,3.5],[1.5,4],[1,2.5]]
    for b, (chord, grip, root, fifth) in enumerate(changes,1):
        song.harmony(b,1,chord)
        for beat, pitch, length, velocity in theme[b-1]:
            keys.note(b,beat,pitch,length,velocity,phrase=f'line{(b+1)//2}')
        for i, beat in enumerate(comp[b-1]):
            guitar.chord(b,beat,grip,.68 if i==0 else .36,velocity=(69,60,53)[i])
        if b in (2,4,7,8):
            guitar.note(b,4.5 if b!=4 else 4,grip[1]+7,.35,58)
        bass.note(b,1,root,1.49,77)
        bass.note(b,3,fifth,.83 if b%2==0 else 1.26,67)
        if b%2==0:
            bass.note(b,4,changes[b%8][2]-1,.76,58)
        for beat, key, strength in [(1,36,51),(2,38,73),(3,36,44),(4,38,65)]:
            if (b,beat) not in [(4,3),(8,4)]:
                kit.note(b,beat,key,.38,strength)
        for beat in [1.5,2.5,3.5,4.5]:
            if b in (4,8) and beat>3:
                continue
            kit.note(b,beat,42,.23,58 if beat in (1.5,3.5) else 49)
        if b in (3,6):
            kit.note(b,3.5,39,.17,44)
    shorts.apply(song.project)
    return song


def note_events(folder):
    d = midi.read_own(folder/'composition.mid')
    return {t['name']: t['notes'] for t in d['tracks'] if t['notes']}


def stem_clips(out):
    """Compare four bars per take without changing the rendered stems."""
    cfg = audio.load_config(CONFIG)
    dest = out / 'instruments'
    dest.mkdir(exist_ok=False)
    rate = audio.RATE
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        for instrument in PAIRS:
            pair = []
            for take in ('A', 'B'):
                label = f'{instrument}_{take}'
                stem = out / take / 'stems' / f'{instrument}.wav'
                part = audio.read_wav(stem)[0][:8 * rate].astype(np.float64)
                fade = int(.03 * rate)
                part[-fade:] *= np.linspace(1, 0, fade)[:, None]
                path = work / f'{label}.wav'
                audio.write_wav(path, part.astype(np.float32))
                level = audio.measure(cfg, path, work, label)['integrated_lufs']
                pair.append(part * 10 ** ((-18 - level) / 20))
            gap = np.zeros((int(.8 * rate), pair[0].shape[1]))
            clip = np.concatenate([pair[0], gap, pair[1]])
            clip *= min(1., .85 / np.max(np.abs(clip)))
            audio.write_wav(dest / f'{instrument}.wav', clip.astype(np.float32))


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    for name in ['A','B']:
        song = cue(name=='B')
        source = out / f'{name}.json'
        song.save(source)
        folder = out/name
        report = render.render(source,folder,CONFIG)
        print(name,report['status'],report['loop']['integrated_lufs'],report['performance']['applied'],flush=True)
        shutil.copyfile(folder/'loop.wav',out/f'{name}.wav')
    if note_events(out/'A') != note_events(out/'B'):
        raise ValueError('Performance changed across the two palettes')
    result = compare.compare(out/'A',out/'B')
    print(compare.clip(audio.load_config(CONFIG),result,out/'A-B.mp3',seconds=16))
    stem_clips(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    run(parser.parse_args().output)
