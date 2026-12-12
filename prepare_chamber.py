"""Write SFZ maps for the pinned samples downloaded by fetch_chamber.py."""
from collections import defaultdict
from functools import lru_cache
import re
import wave

import numpy as np

from fetch_chamber import BANKS, REPOS, folder


def sample_key(path):
    # These libraries label middle C as C3. MIDI 60 is C4 in the studio.
    match = re.search(r'_([A-G])(#?)(\d)_',path.stem)
    return 12*(int(match[3])+2)+'C D EF G A B'.index(match[1])+len(match[2])


@lru_cache(maxsize=None)
def measure(path, bowed, tune):
    with wave.open(str(path),'rb') as w:
        r = w.getframerate()
        width = w.getsampwidth()
        data = np.frombuffer(w.readframes(r*2),dtype=np.uint8).reshape(-1,width)
        x = np.pad(data,((0,0),(4-width,0))).view('<i4').reshape(-1,w.getnchannels()) / 2**31
    peak = np.abs(x).max(axis=1)
    # Retain the gradual bow attack. For plucks, remove the recorder pre-roll.
    start = max(0,int(np.argmax(peak > (.09 if bowed else .045)*peak.max())) - round((.085 if bowed else .004)*r))
    level = 20*np.log10(peak.max())
    cents = 0
    if tune:
        # Local peak about the intended fundamental avoids locking to a louder overtone.
        signal = x[start:start+round(.55*r),0]
        size = 131072
        center = 440*2**((sample_key(path)-69)/12)*size/r
        lo,hi = int(center*.95),int(center*1.05)
        spectrum = abs(np.fft.rfft(signal*np.hanning(len(signal)),n=size))
        found = lo+int(np.argmax(spectrum[lo:hi]))
        if found in (lo,hi-1):
            raise ValueError(f'Pitch check: {path.name}')
        cents = round(float(1200*np.log2(center/found)))
    return start,level,cents


def layer(path):
    if 'Kalimba' in str(path):
        return 1
    v = re.search(r'_v(\d+)(?:_|$)',path.stem)
    if v:
        return int(v[1])
    return next(i for i,key in enumerate(('soft','med','loud'),1) if key in path.name)


def regions(base, source, low, high, *, bowed=False, gain=0, release=.24):
    levels = defaultdict(lambda:defaultdict(list))
    tune = 'Kalimba' in source or 'Glockenspiel' in source
    for path in sorted((base/source).glob('*.wav')):
        key = sample_key(path)
        if 'Kalimba' in source and key<51:
            continue  # Strong inharmonic tines and an indistinct fundamental
        levels[layer(path)][key].append(path)
    # Crossfade adjacent dynamics without retriggering on held notes.
    blends = {1:[''],2:['xfout_lovel=60 xfout_hivel=92','xfin_lovel=60 xfin_hivel=92'],
              3:['xfout_lovel=40 xfout_hivel=60',
                 'xfin_lovel=40 xfin_hivel=60 xfout_lovel=82 xfout_hivel=102',
                 'xfin_lovel=82 xfin_hivel=102']}
    for j,(_,notes) in enumerate(sorted(levels.items())):
        ranges = defaultdict(list)
        for key in range(low,high+1):
            root = min(notes,key=lambda p:(abs(key-p),p))
            ranges[root].append(key)
        for root,keys in ranges.items():
            takes = notes[root]
            yield (f'<group> lokey={keys[0]} hikey={keys[-1]} pitch_keycenter={root} '
                   f'seq_length={len(takes)} ampeg_release={release} {blends[len(levels)][j]}'.rstrip())
            for pos,path in enumerate(takes,1):
                start,db,cents = measure(path,bowed,tune)
                target = -13 - 4*(len(levels)-j-1)
                volume = np.clip(.78*(target-db),-19,19)+gain
                yield (f'<region> seq_position={pos} offset={start} tune={cents} volume={volume:.1f} '
                       f'sample={path.relative_to(base).as_posix()}')


def write(base,name,*groups,bowed=False):
    attack = .04 if bowed else .002
    lines = [f'<global> loop_mode=no_loop ampeg_attack={attack} amp_veltrack=72']
    for group in groups:
        lines.extend(group)
    (base/(name+'.sfz')).write_bytes(('\n'.join(lines)+'\n').encode())


def build():
    mallets = BANKS/folder('VCSL')
    marimba,glock,kalimba = REPOS['VCSL'][1]
    write(mallets,'marimba',regions(mallets,marimba,41,96,release=.19))
    write(mallets,'glock',regions(mallets,glock,79,108,release=.55))
    write(mallets,'kalimba',regions(mallets,kalimba,51,97,release=.32))
    # A constructed box-like voice. Kalimba provides the attack, glock the ring.
    write(mallets,'tine_box',regions(mallets,kalimba,76,97,release=.13),
          regions(mallets,glock,76,97,gain=-8,release=.49))
    strings = BANKS/folder('VSCO-2-CE')
    for directory in REPOS['VSCO-2-CE'][1]:
        name = directory.split('/')[1].split()[0].lower()
        low,high = {'violin':(55,86),'viola':(48,86),'cello':(36,77)}[name]
        bowed = 'sus' in directory
        write(strings,name if bowed else name+'_pizz',
              regions(strings,directory,low,high,bowed=bowed,release=.35 if bowed else .2),bowed=bowed)


if __name__=='__main__':
    build()
