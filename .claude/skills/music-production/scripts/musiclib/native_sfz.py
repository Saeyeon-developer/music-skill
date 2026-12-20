"""Project-local SFZ instruments. Scores select IDs only. No paths or programs in songs."""
from dataclasses import dataclass
from itertools import combinations, groupby
import hashlib
from pathlib import Path
import sys

from . import audio, files
from .codekey import code_digest
from .played import TPQ, bend_events, cc_events, file_hash, performed, save_json

SCRIPTS = Path(__file__).resolve().parents[1]
HOST = SCRIPTS / 'sfizz_host.py'
RUNTIME = SCRIPTS.parents[3] / '.runtime'
DLL = RUNTIME / 'sfizz-1.2.3/bin/Release/sfizz.dll'
BANKS = RUNTIME / 'sfz'


@dataclass(frozen=True)
class Instrument:
    bank: str
    patch: str
    name: str
    program: int
    low: int
    high: int
    profile: str
    wheel: int = 2
    controls: tuple = ()
    keys: tuple = ()

    @property
    def drums(self):
        return self.profile in ('kit','shaker')


PRESETS = {
    'swirly': Instrument('swirly','Programs/Basic_kit.sfz','Swirly Drums',40,36,64,'kit',
                         keys=(36,38,39,40,41,42,44,45,46,47,49,51,54,60,61,62,63,64)),
    'osiris': Instrument('osiris','Programs/01-natural.sfz','Osiris Piano',0,21,108,'keys',
                         controls=((100,18),(101,116),(102,32))),
    'emily': Instrument('emily','emily_basic.sfz','Emily Guitar',27,33,89,'guitar',12),
    'emily_clean': Instrument('emily','emily_clean.sfz','Emily Guitar Clean',27,33,89,'guitar',12),
    'meatbass': Instrument('meatbass','Programs/04_pizz.sfz','Meatbass Pizzicato',32,12,65,'bass',12,
                           controls=((106,22),)),
    'meatbass_arco': Instrument('meatbass','Programs/02_arco_3vel.sfz','Meatbass Arco',43,21,59,'role',12),
    'nylon': Instrument('meta','systems/instruments/meta-nylon-guitar/studio-nylon.sfz','Meta Nylon Guitar',24,40,83,'guitar'),
    'finger': Instrument('meta','systems/instruments/meta-nylon-guitar/studio-finger.sfz','Meta Finger Guitar',24,40,83,'guitar'),
    'steel': Instrument('meta','systems/instruments/meta-steel-guitar/studio-steel.sfz','Meta Steel Guitar',25,40,84,'guitar'),
    'meta_piano': Instrument('meta','systems/instruments/meta-piano/studio-piano.sfz','Meta Piano',0,21,108,'keys'),
    'rhodes': Instrument('rhodes','jRhodes3d-mono.sfz','jRhodes3d Mono',4,21,108,'keys'),
    'gogodze': Instrument('gogodze','Programs/Kit.sfz','Gogodze Phu II',0,36,46,'kit',
                          controls=((4,105),(105,67),(110,112),(111,26)),keys=(36,37,38,40,41,42,43,44,45,46)),
    'handperc': Instrument('vcsl_perc','studio-percussion.sfz','VCSL Hand Percussion',0,54,75,'shaker',
                           keys=(54,55,56,60,61,62,63,64,65,66,69,70,71,72,73,74,75)),
    'marimba': Instrument('chamber_vcsl','marimba.sfz','VCSL Marimba',12,41,96,'mallet'),
    'kalimba': Instrument('chamber_vcsl','kalimba.sfz','VCSL Kalimba Tanzania',108,51,97,'mallet'),
    'glock': Instrument('chamber_vcsl','glock.sfz','VCSL Glockenspiel',9,79,108,'mallet'),
    'tine_box': Instrument('chamber_vcsl','tine_box.sfz','Kalimba + Glockenspiel',10,76,97,'mallet'),
}

for section, program, low, high in [('violin',40,55,86),('viola',41,48,86),('cello',42,36,77)]:
    for suffix, profile in [('', 'bowed'),('_pizz','pizz')]:
        key = section+suffix
        PRESETS[key] = Instrument('chamber_vsco-2-ce',key+'.sfz','VSCO '+key.replace('_',' ').title(),
                                  45 if suffix else program,low,high,profile)


def preset(key):
    if not isinstance(key, str) or key not in PRESETS:
        raise ValueError(f'Unknown SFZ instrument {key!r}. Available: {", ".join(PRESETS)}')
    return PRESETS[key]


def mix_defaults(spec):
    # Starter balance for short cues. A level, send or filter set by the author wins.
    if spec.profile in ('bowed','pizz'):
        section = spec.patch.split('.')[0].split('_')[0]
        pan,hp = {'violin':(-.24,158),'viola':(.09,110),'cello':(.21,51)}[section]
        return dict(level_dbfs=-28 if spec.profile=='bowed' else -29,highpass=hp,pan=pan,
                    width=.6,reverb_db=-18)
    presets = {
        'mallet': dict(level_dbfs=-31 if spec.program in (9,10) else -27,
                       highpass=82 if spec.program==12 else 155,lowpass=9800,width=.6,reverb_db=-19),
        'kit': dict(level_dbfs=-30, highpass=39, lowpass=9800, width=.64, reverb_db=-25),
        'shaker': dict(level_dbfs=-35, highpass=98, lowpass=9500, width=.58, pan=-.18, reverb_db=-25),
        'bass': dict(level_dbfs=-25, highpass=27, lowpass=5200, reverb_db=-28),
        'guitar': dict(level_dbfs=-26, highpass=84, lowpass=9300, pan=.17, reverb_db=-19),
        'keys': dict(level_dbfs=-24, highpass=48, width=.62, pan=-.10, reverb_db=-18),
    }
    return presets.get(spec.profile, {})


def validate(t):
    inst = preset(t.get('sfz'))
    if bool(t.get('drums')) != inst.drums:
        raise ValueError(f"{t['id']}: SFZ preset and drums flag disagree")
    for n in t['notes']:
        k = n.get('pitch')
        if not isinstance(k, int) or not inst.low <= k <= inst.high or (inst.keys and k not in inst.keys):
            raise ValueError(f"{t['id']}: key {k} outside the {inst.name} mapping")
    if t.get('strings'):
        raise ValueError(f"{t['id']}: use ordinary chords for SFZ. Per-string processing needs a SoundFont.")
    guitar_keys(t)


def guitar_keys(track):
    """Map each written chord to distinct strings before performance offsets split it."""
    if track['sfz'] not in ('nylon','finger','steel'):
        return {}
    tuning = (40,45,50,55,59,64)
    limits = (20,)*6 if track['sfz']=='steel' else (19,18,18,18,18,19)
    result = {}
    ringing = [0.]*6
    onset = lambda n: round(n['on'],6)
    for beat, notes in groupby(sorted(track['notes'],key=onset),onset):
        chord = sorted(notes,key=lambda n:n['pitch'])
        options = []
        for strings in combinations(range(6),len(chord)):
            frets = [n['pitch']-tuning[i] for n,i in zip(chord,strings)]
            if any(f<0 or f>limits[i] for i,f in zip(strings,frets)):
                continue
            held = [f for f in frets if f] or [0]
            spread = max(held)-min(held)
            cost = sum(frets)+3*spread+12*sum(ringing[i]>beat+1e-6 for i in strings)
            options.append((cost,strings,frets))
        if not options:
            raise ValueError(f"{track['id']}: chord at beat {beat} needs separate guitar strings. Change its voicing.")
        _, strings, frets = min(options)
        for note,i,fret in zip(chord,strings,frets):
            result[note['id']] = 21*i+fret
            ringing[i] = beat+note['duration']
    return result


def fingerprint(root):
    # Include mappings, headers, licence, and sample bytes, even for nested #include chains.
    if not files.real_folder(root) or files.foreign(root):
        raise ValueError(f'Missing SFZ bank or linked files: {root}')
    return tree_digest(root, files.tree(root))


def tree_digest(root, paths):
    h = hashlib.sha256()
    for path in sorted(paths, key=lambda x: x.relative_to(root).as_posix()):
        h.update(path.relative_to(root).as_posix().encode() + b'\0' + bytes.fromhex(file_hash(path)))
    return h.hexdigest()


def dependencies(tracks):
    selected = [t for t in tracks if t['engine'] == 'sfz']
    if not selected:
        return {}
    manifest = files.read_json(SCRIPTS / 'sfizz_banks.json')
    if not files.regular_file(DLL) or file_hash(DLL) != manifest['dll_sha256']:
        raise ValueError('Missing or modified sfizz library. Check the local SFZ installation.')
    checked = {}
    result = {}
    for t in selected:
        inst = preset(t['sfz'])
        bank = manifest['banks'][inst.bank]
        root = BANKS / (bank['repo'] + '-' + bank['revision'])
        if inst.bank not in checked:
            if not files.real_folder(BANKS):
                raise ValueError('Missing or linked SFZ library')
            installed = fingerprint(root)
            if installed not in (bank['tree_sha256'],bank.get('trimmed_sha256')):
                raise ValueError(f"SFZ bank {inst.bank} does not match its manifest")
            checked[inst.bank] = installed
        data = dict(bank, tree_sha256=checked[inst.bank], preset=t['sfz'], mapping=inst.patch, version=manifest['version'],
                    dll=manifest['dll_sha256'], worker=code_digest(HOST), adapter=code_digest(__file__))
        result[t['id']] = (root / inst.patch, data)
    return result


def events(track, clock):
    # Send only authored controls plus preset defaults. Standard MIDI reset and RPN
    # messages would overwrite some SFZ microphone, release and noise controls.
    inst = preset(track['sfz'])
    at = lambda beat: round(clock.seconds(beat)*audio.RATE)
    result = [[0, 0, cc, v] for cc,v in inst.controls]
    result.extend([at(b), 0, cc, v] for b,cc,v in cc_events(track))
    perf = dict(track['performance'], bend_range=inst.wheel)
    result.extend([at(b), 1, value-8192] for b,value in bend_events(dict(track,performance=perf)))
    fingering = guitar_keys(track)
    for n in performed(track, clock):
        key = fingering.get(n['id'],n['pitch'])
        result.append([at(n['tick']/TPQ), 3, key, n['velocity']])
        result.append([at(n['end_tick']/TPQ), 2, key, 0])
    result.append([at(clock.total_beats), 0, 64, 0])
    return sorted(result, key=lambda e: (e[0],e[1]))


def render(track, clock, frames, instrument, folder, wav):
    schedule = folder / 'sfizz-events.json'
    save_json(schedule, {'frames': frames, 'events': events(track, clock)})
    audio.run([sys.executable, '-I', '-B', HOST, instrument, schedule, wav], folder, 'sfizz')
    fault = audio.take_fault(wav, frames)
    if fault:
        raise ValueError(f"Invalid SFZ take {track['id']}: {fault}")
