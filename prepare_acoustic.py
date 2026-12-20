"""Build local sfizz mappings in the three installed CC0 banks, without changing originals."""
from pathlib import Path
import re
import wave
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

BANKS = Path(__file__).resolve().parent / '.runtime/sfz'
META = BANKS / 'Meta-open-sound-514c926efecdb3c7812bf00eedf8e5c8d61dd681/systems/instruments'
VCSL = BANKS / 'VCSL-c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'


def guitar(kind, style=None):
    folder = META / f'meta-{kind}-guitar'
    source = (folder / (folder.name+'.sfz')).read_text(encoding='utf8')
    header, auto, *channels = source.split('<master>')
    # sfizz receives a single channel. Pack the six per-string maps into 126 internal
    # keys. Scores and exported MIDI keep concert pitches. Let note-offs damp nylon.
    header = re.sub(r'^sw_\w+=\d+$', '', header, flags=re.M)
    lines = [header.replace('loop_mode=one_shot','loop_mode=no_loop\nampeg_release=0.18')]
    for i, (base, channel) in enumerate(zip((40,45,50,55,59,64),channels,strict=True)):
        for group in channel.split('<group>')[1:]:
            if style and f'sw_last={style} ' not in group:
                continue
            group = re.sub(r'sw_last=\d+ ', '', group)
            group = group.replace('lokey=47 hikey=47 pitch_keycenter=46','key=47 transpose=1')
            def remap(match):
                fret = int(match[1])-base
                if not 0 <= fret <= 20:
                    raise ValueError(match[0])
                return f'key={21*i+fret}'
            lines.append('<group>'+re.sub(r'\bkey=(\d+)',remap,group))
    name = 'finger' if style==25 else kind
    (folder / f'studio-{name}.sfz').write_bytes('\n'.join(lines).encode())


def alignment(path):
    # Balance different mic levels across takes. Keep a short lead-in and some
    # variation in level. The repeated samples are never edited or overwritten.
    with wave.open(str(path),'rb') as w:
        width = w.getsampwidth()
        data = np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,width)
        signal = np.pad(data,((0,0),(4-width,0))).view('<i4').reshape(-1,w.getnchannels()) / 2**31
        rate = w.getframerate()
    peak = np.abs(signal).max(axis=1)
    start = max(0,int(np.argmax(peak > .1*peak.max())) - round(.005*rate))
    win = min(round(.075*rate),len(peak))
    energy = np.cumsum(np.r_[0.,peak**2])
    db = 10*np.log10((energy[win:]-energy[:-win]).max()/win)
    return start, db


def percussion():
    samples = sorted(VCSL.rglob('*.wav'))
    keys = {
        54:'tamb3_rr', 55:'tambourine_down', 56:'tambourine_up',
        60:'BongoH_Hit1', 61:'BongoL_Hit1', 62:'Quinto_HitN', 63:'Conga_HitN',
        64:'Tumba_HitN', 65:'BongoH_HitMuted', 66:'BongoL_HitMuted',
        69:'Cabasa1_Rub', 70:'Mid_ShakerLowFaster_Down', 71:'Mid_ShakerLowFaster_Up',
        72:'Mid_ShakerHighFaster_Down', 73:'Mid_ShakerHighFaster_Up',
        74:'LShaker_Shake1D', 75:'LShaker_Shake1U',
    }
    lines = ['<global> loop_mode=one_shot amp_veltrack=70 ampeg_attack=0.001']
    for key, prefix in keys.items():
        layers = {}
        for path in samples:
            if path.name.startswith(prefix):
                match = re.search(r'_v(\d+)_',path.name)
                layer = int(match[1]) if match else 1
                if key==64 and layer==1:  # nearly silent tap
                    continue
                layers.setdefault(layer,[]).append(path)
        splits = {1:[0,127],2:[0,78,127],3:[0,54,93,127]}[len(layers)]
        for j, (_, takes) in enumerate(sorted(layers.items())):
            lines.append(f'<group> key={key} lovel={splits[j]+1} hivel={splits[j+1]} seq_length={len(takes)}')
            for pos,path in enumerate(takes,1):
                start,db = alignment(path)
                target = -23 - (len(layers)-1-j)*3
                gain = np.clip((target-db)*.87,-18,18)
                lines.append(f'<region> seq_position={pos} offset={start} volume={gain:.2f} sample={path.relative_to(VCSL).as_posix()}')
    (VCSL/'studio-percussion.sfz').write_bytes(('\n'.join(lines)+'\n').encode())


def piano():
    # The bundled sfizz reads Vorbis guitars but cannot decode the Opus piano.
    from shorts_mix import ROOT
    from musiclib import audio
    cfg = audio.load_config(ROOT / 'music-config.json')
    audio.verify_tool(cfg,'ffmpeg')
    folder = META / 'meta-piano'
    dest = folder / 'pcm'
    dest.mkdir(exist_ok=True)
    def decode(path):
        target = dest / path.with_suffix('.wav').name
        if not target.exists():
            subprocess.run([cfg['ffmpeg']['path'],'-v','error','-nostdin','-n','-i',str(path),
                            '-map_metadata','-1','-bitexact','-c:a','pcm_s24le',str(target)],check=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(decode,folder.glob('ogg/*.ogg')))
    source = (folder / 'meta-piano.sfz').read_text(encoding='utf8')
    (folder / 'studio-piano.sfz').write_bytes(source.replace('ogg/','pcm/').replace('.ogg','.wav').encode())


if __name__=='__main__':
    guitar('steel')
    guitar('nylon',24)
    guitar('nylon',25)
    percussion()
    piano()
