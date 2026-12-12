"""Local Shorts tools for authored songs. Only used by start --shorts or explicit calls."""
from collections import defaultdict
from itertools import groupby

from . import blocks, expression
from .played import Clock, performed

# Role defaults still supply phrase arches and articulation. Values in ms and percent.
PROFILES = {
    'grid': None,              # Leave authored notes alone, including their manual offsets.
    'role': {},
    'keys': dict(timing_sd=4, short_sd=1.5, spread=4, lead=6, gate_sd=.022),
    'stabs': dict(timing_sd=2, short_sd=1, spread=2, lead=3, gate_sd=.025),
    'guitar': dict(timing_sd=4, short_sd=1.5, spread=0, lead=0, gate_sd=.025),
    'mallet': dict(timing_sd=4, short_sd=2, vel_pct=4, gate_sd=.02),
    'bowed': dict(timing_sd=4, short_sd=2, vel_pct=3, gate_sd=.014, spread=6),
    'pizz': dict(timing_sd=3, short_sd=1.5, vel_pct=4, gate_sd=.025, spread=3),
    'bass': dict(timing_sd=2, short_sd=1, feel=3, vel_pct=3, gate_sd=.025),
    'kit': dict(timing_sd=1.2, short_sd=.7, vel_pct=2, cymbal_cycle=3),
    'shaker': dict(timing_sd=3, short_sd=1.2, vel_pct=4, cymbal_cycle=0),
}


def _profile(track):
    name = track['id'].split('_')[0]
    role = track['role']
    if role == 'effect' or track.get('reverse') or name == 'kick':
        return 'grid'
    if track['engine'] == 'sfz':
        from .native_sfz import preset
        return preset(track['sfz']).profile
    if name in ('shaker', 'sizzle', 'toothbrush', 'tambourine'):
        return 'shaker'
    if track.get('drums') or role == 'drums':
        return 'grid' if track['engine'] == 'drum_synth' else 'kit'
    if role == 'bass':
        return 'bass'
    if name in ('guitar', 'uke', 'ukulele') or track.get('strings'):
        return 'guitar'
    if name in ('marimba', 'kalimba', 'vibes', 'glock', 'mallet'):
        return 'mallet'
    if name in ('piano', 'keys', 'rhodes'):
        return 'keys'
    if name in ('stab', 'stabs'):
        return 'stabs'
    return 'role'


def _voice(track, preset):
    """Give a flat chord a top voice and release the inside fingers sooner."""
    groups = defaultdict(list)
    notes = track['performance']['notes']
    for n in track['notes']:
        groups[round(n['on'], 6)].append(n)
    for group in groups.values():
        if len(group) < 2:
            continue
        values = [notes[n['id']] for n in sorted(group, key=lambda n: n['pitch'])]
        if len({v['velocity'] for v in values}) == 1:
            # Leave a clear spread so the v2 piano voicing rule needn't boost it again.
            top, inside = (5, -5) if preset == 'keys' else (3, -3)
            for i, v in enumerate(values):
                delta = top if i == len(values)-1 else (-2 if i == 0 and len(values)>2 else inside)
                v['velocity'] = max(1, min(127, v['velocity'] + delta))
        if all('gate' not in v for v in values):
            for i, v in enumerate(values[:-1]):
                v['gate'] = .975 if i == 0 else .945


def _pulse(track, clock):
    """Accent only a plain, evenly repeated single note. Keep written inflections."""
    perf = track['performance']['notes']
    groups = defaultdict(list)
    for note in track['notes']:
        groups[round(note['on'], 6)].append(note)
    run = []

    def finish():
        if len(run) < 4:
            return
        values = [perf[n['id']] for n in run]
        if len({v['velocity'] for v in values}) != 1 or any(
                'gate' in v or 'timing_ms' in v or n.get('articulation') for n,v in zip(run,values)):
            return
        for n, v in zip(run, values):
            bar, beat = clock.split(n['on'])
            beats, unit = clock.meter_of(bar)
            # Group 6/8, 9/8 and 12/8 by dotted quarters.
            pulse = 12/unit if unit == 8 and beats in (6,9,12) else 4/unit
            step = round(beat/pulse, 5)
            delta = 4 if step == 0 else (1 if step.is_integer() else -3)
            v['velocity'] = max(1, min(127, v['velocity'] + delta))

    for _, notes in sorted(groups.items()):
        n = notes[0]
        if run:
            gap = n['on'] - run[-1]['on']
            if (len(notes) > 1 or n['pitch'] != run[-1]['pitch'] or gap > 1.000001
                    or n.get('phrase') != run[-1].get('phrase') or n['duration'] != run[-1]['duration']
                    or (len(run) > 1 and abs(gap - (run[-1]['on'] - run[-2]['on'])) > 1e-6)):
                finish()
                run = []
        if len(notes) == 1:
            run.append(n)
    finish()


def apply(project, profiles=None, keep=None, seed=None):
    """Once per newly written score. Automatic expression never adds or deletes notes."""
    if (project.get('performance') or {}).get('version') != 2:
        raise ValueError('Shorts needs performance version 2')
    tracks = project['tracks']
    profiles = profiles or {}
    unknown = set(profiles) - {t['id'] for t in tracks}
    if unknown:
        raise ValueError(f'Unknown Shorts tracks: {sorted(unknown)}')
    selected = {t['id']: profiles.get(t['id'], _profile(t)) for t in tracks}
    for t in tracks:
        if selected[t['id']] not in PROFILES:
            raise ValueError(f"Choose a profile for {t['id']} from {list(PROFILES)}")
        if any('in' in v for v in t['performance']['notes'].values()):
            raise ValueError('Already shaped. Start from authored notes and use only one expression pass.')
    clock = Clock(project)
    for t in tracks:
        preset = selected[t['id']]
        if preset in ('keys', 'stabs') and not t.get('drums'):
            _voice(t, preset)
        if preset in ('keys', 'stabs', 'guitar', 'mallet', 'bass', 'pizz') and not t.get('drums'):
            _pulse(t, clock)
    return expression.apply(project, {k: PROFILES[p] for k, p in selected.items()},
                            seed=blocks.seed(project['title']) if seed is None else seed,
                            drift='time', keep=keep)


def shaker_bar(part, bar, pitch, velocity=72, phase=None):
    """Write one bar of straight sixteenths. phase is the 1-based bar in the phrase."""
    part.song._place(bar, 1)
    beats, unit = part.song._meter(bar)
    if unit != 4 or beats < 2:
        raise ValueError('shaker_bar expects 2/4, 3/4, 4/4 or a longer quarter-note meter')
    if not isinstance(velocity, int) or not 1 <= velocity <= 127:
        raise ValueError('velocity must be 1..127')
    pos = ((bar if phase is None else phase) - 1) % 8
    count = beats * 4
    # Omit a weak return, answer with a shorter stroke, clear the last beat for a pickup.
    rests = ((), (1,), (), (3, 1), (), (5,), (2,), (4, 3, 2))[pos]
    lift = (0, -3, 2, -4, 1, 3, 5, -5)[pos]
    for i in range(count):
        if count - i in rests:
            continue
        v = velocity + (0, -17, 9, -14)[i % 4] + lift
        if i == 0:
            v += 4
        if pos == 7 and i == count - 1:
            v += 12
        alternate = part.track.get('sfz')=='handperc' and pitch in (55,70,72,74)
        key = pitch + (i % 2) if alternate else pitch
        part.note(bar, 1 + i / 4, key, .20, velocity=max(1, min(127, v)))


def _lines(track):
    """Group notes separated by less than half a quarter-note beat."""
    start = end = None
    for n in sorted(track['notes'], key=lambda n: n['on']):
        if end is None or n['on'] - end >= .5 - 1e-6:
            if start is not None:
                yield start, end
            start = n['on']
        end = max(end or 0, n['on'] + n['duration'])
    if start is not None:
        yield start, end


def check(project):
    """Advisory only. Rhythm is compared on the written grid, before performance drift."""
    clock = Clock(project)
    for t in project['tracks']:
        if not t['notes'] or t['role'] == 'effect':
            continue
        ident = t['id']
        if t['role'] in ('melody', 'countermelody') and not t.get('drums'):
            for start, end in _lines(t):
                first, last = clock.bar_index(start), clock.bar_index(end-1e-6)
                if end - start >= clock.bar_beat(first+4) - clock.bar_beat(first) - 1e-6:
                    yield (f'{ident} bars {first+1}-{last+1}: no half-beat rest in the written line. '
                           'Consider a breath at a phrase ending if the line crowds the background.')
        bars = defaultdict(set)
        played = {n['id']: n for n in performed(t, clock)}
        chords = defaultdict(list)
        for n in t['notes']:
            bar, beat = clock.place(n['on'])
            bars[bar].add(round(beat, 5))
            chords[round(n['on'], 6)].append(played[n['id']])
        def pattern(bar):
            return clock.meter_of(bar-1), sorted(bars.get(bar, ()))
        for (_, rhythm), group in groupby(range(1, project['clock']['bars'] + 1), pattern):
            run = list(group)
            if len(run) >= 8 and len(rhythm) >= 4:
                yield (f'{ident} bars {run[0]}-{run[-1]}: same {len(rhythm)} attack positions. '
                       'Try a rest or pickup at a phrase boundary if the repetition is unintended.')
        if not t.get('drums'):
            groups = [g for g in chords.values() if len(g) >= 3]
            flat = sum(len({(n['tick'], n['end_tick'], n['velocity']) for n in g}) == 1 for g in groups)
            if flat >= 4 and flat >= .8 * len(groups):
                yield f'{ident}: {flat}/{len(groups)} uniform chords before render defaults. Check voicing or strum.'
        if len(played) >= 16 and len({n['velocity'] for n in played.values()}) == 1:
            yield f'{ident}: constant velocity. Check accents if this instrument responds to velocity.'
