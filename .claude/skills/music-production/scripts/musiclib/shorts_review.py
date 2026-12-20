"""Listening cues for Shorts. Read the delivery mix and played stems without changing them."""
from collections import defaultdict
from math import log10
from statistics import median

import numpy as np

from . import audio, files, native_sfz
from .played import Clock


def _db(amplitude):
    return 20*log10(max(float(amplitude), 1e-9))


def mono_check(data):
    """Compare the equal-weight downmix with mean channel power in 400 ms blocks."""
    block = round(.4 * audio.RATE)
    spans = []
    stereo = mono = 0.
    for i in range(0, len(data), block):
        x = data[i:i+block].astype(np.float64)
        power = float(np.sum(x*x)) / 2
        folded = float(np.sum(x.mean(axis=1)**2))
        stereo += power
        mono += folded
        if power < len(x)*1e-5 or folded > power*.25:
            continue
        loss = round(10*log10(power/max(folded, 1e-18)), 1)
        if spans and spans[-1]['end'] == i/audio.RATE:
            spans[-1]['worst_loss_db'] = max(spans[-1]['worst_loss_db'], loss)
            spans[-1]['end'] = (i+len(x))/audio.RATE
        else:
            spans.append(dict(start=i/audio.RATE, end=(i+len(x))/audio.RATE, worst_loss_db=loss))
    return dict(loss_db=round(10*log10(max(stereo,1e-18)/max(mono,1e-18)),1), attention=spans)


def attacks(data, events, clock):
    """Compare like hits on one processed stem. Group near-simultaneous hits to avoid false attributions."""
    groups = []
    for e in sorted(events, key=lambda e:e['start_seconds']):
        if not groups or e['start_seconds']-groups[-1][0]['start_seconds'] > .012:
            groups.append([])
        groups[-1].append(e)
    by_keys = defaultdict(list)
    for i, group in enumerate(groups):
        e = group[0]
        start = round(e['start_seconds']*audio.RATE)
        stop = start + round(.05*audio.RATE)
        if i+1 < len(groups):
            stop = min(stop, round(groups[i+1][0]['start_seconds']*audio.RATE))
        x = data[start:stop]
        if len(x) < .012*audio.RATE:
            continue
        peak = float(np.max(np.abs(x)))
        if peak < 1e-5:
            continue
        keys = tuple(sorted(n.get('key',n['pitch']) for n in group))
        bar, beat = clock.place(e['on'])
        by_keys[keys].append(dict(seconds=round(e['start_seconds'],3), bar=bar, beat=round(beat,3),
                                  keys=list(keys), peak_dbfs=round(_db(peak),2)))
    hits = []
    for group in by_keys.values():
        if len(group) >= 5:
            typical = median(h['peak_dbfs'] for h in group)
            for h in group:
                delta = h['peak_dbfs'] - typical
                if delta >= 6 and h['peak_dbfs'] >= -40:
                    hits.append(dict(h, above_median_db=round(delta,2)))
    strongest = max((h for g in by_keys.values() for h in g), key=lambda h:h['peak_dbfs'], default=None)
    return dict(strongest=strongest, attention=sorted(hits, key=lambda h:-h['above_median_db'])[:5])


def review(project, folder, raw, report, hints):
    data, info = audio.read_wav(raw)
    metrics = report['loop' if 'loop' in project else 'master']
    result = dict(seconds=info['seconds'], integrated_lufs=metrics['integrated_lufs'],
                  true_peak_dbtp=metrics['true_peak_dbtp'], arrangement=hints,
                  mono=mono_check(data), attacks={})
    clock = Clock(project)
    if files.regular_file(folder/'effective.json'):
        parts = files.read_json(folder/'effective.json')
        events = {p['id']:p['events'] for p in parts['parts']}
        for t in project['tracks']:
            mallet = t['engine']=='sfz' and native_sfz.preset(t['sfz']).profile=='mallet'
            if t.get('reverse') or not (mallet or t.get('drums') or t['role'] in ('drums','accent')):
                continue
            stem, _ = audio.read_wav(folder/'stems'/(t['id']+'.wav'))
            result['attacks'][t['id']] = attacks(stem,events[t['id']],clock)
    return result
