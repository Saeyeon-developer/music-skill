"""Shorts regression checks. Set SHORTS_RENDER_TEST=1 to exercise the installed banks."""
import os
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path

import shorts_mix as mix
from musiclib import model, shorts, starter, midi, files
from musiclib.builder import Song


def fixture(varied=True, meter=(4, 4)):
    song = Song('Timing test', 8, 120, meter=meter, performance={'version': 2})
    song.section('a', 4).section('b', 4)
    keys = song.part('keys', 'harmony', program=0, mix={'level_dbfs': -25})
    bass = song.part('bass', 'bass', program=33, mix={'level_dbfs': -24})
    lead = song.part('mallet', 'melody', program=12)
    shaker = song.part('shaker', 'drums', program=0, mix={'level_dbfs': -33})
    for bar in range(1, 9):
        for beat in range(1, meter[0]+1):
            keys.chord(bar, beat+.5, [60, 64, 67], .35, velocity=73)
            if not varied:
                for step in range(4):
                    shaker.note(bar, beat+step/4, 82, .2, velocity=72)
        bass.note(bar, 1, 36, 1.5)
        lead.note(bar, 1, 72, .5)
        lead.note(bar, 2, 76, .5)
        if varied:
            shorts.shaker_bar(shaker, bar, pitch=82)
    return song.project


class ShortsTests(unittest.TestCase):
    def test_expression(self):
        p = fixture()
        before = deepcopy(p)
        shorts.apply(p)
        self.assertEqual(model.validate(p)['warnings'], [])
        keys = p['tracks'][0]
        self.assertEqual(keys['notes'], before['tracks'][0]['notes'])
        notes = keys['performance']['notes']
        for i in range(0, len(keys['notes']), 3):
            chord = [notes[n['id']] for n in keys['notes'][i:i+3]]
            self.assertGreater(chord[-1]['velocity'], chord[1]['velocity'])
            self.assertGreater(len({v['timing_ms'] for v in chord}), 1)
            self.assertGreater(len({v['gate'] for v in chord}), 1)
        for keep in [None, p]:
            copy = deepcopy(before)
            shorts.apply(copy, keep=keep)
            self.assertEqual(p, copy)
        with self.assertRaisesRegex(ValueError, 'Already shaped'):
            shorts.apply(p)

    def test_grid_and_written_controls(self):
        p = fixture()
        keys, bass = p['tracks'][:2]
        for n, v in zip(keys['notes'], [55, 80, 60]):
            keys['performance']['notes'][n['id']].update(velocity=v, gate=.7)
        untouched = deepcopy(bass)
        shorts.apply(p, profiles={'bass': 'grid'})
        self.assertEqual(bass, untouched)
        self.assertGreater(keys['performance']['notes'][keys['notes'][1]['id']]['velocity'], 70)
        with self.assertRaises(ValueError):
            shorts.apply(fixture(), profiles={'missing': 'grid'})

    def test_checks(self):
        rigid = fixture(False)
        hints = list(shorts.check(rigid))
        self.assertTrue(any('shaker bars 1-8' in x for x in hints))
        self.assertTrue(any('32/32 uniform' in x for x in hints))
        for beats in [3, 4]:
            p = fixture(meter=(beats, 4))
            shorts.apply(p)
            model.validate(p)
            self.assertFalse(any('shaker bars' in x or 'uniform chords' in x for x in shorts.check(p)))
            self.assertEqual(len(p['tracks'][-1]['notes']), beats*32-8)

    def test_approval(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mix,'ROOT',Path(tmp)):
            out=Path(tmp)/'projects'/'test'/'delivery'
            out.mkdir(parents=True)
            src=out/'test.wav'
            src.write_bytes(b'original')
            rec=out/'approval.json'
            model.save_json(rec,dict(status='pending',filename=src.name,sha256=model.file_hash(src)))
            with self.assertRaises(ValueError):
                mix.approve(out)
            src.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                mix.approve(out,confirmed=True)
            src.write_bytes(b'original')
            dst=Path(tmp)/'bgm-collection'/'test.wav'
            dst.parent.mkdir()
            dst.write_bytes(b'other')
            with self.assertRaises(FileExistsError):
                mix.approve(out,confirmed=True)
            self.assertEqual(dst.read_bytes(),b'other')
            self.assertTrue(src.exists())
            dst.rename(dst.with_name('earlier.wav'))
            self.assertEqual(mix.approve(out,confirmed=True),dst)
            self.assertEqual(dst.read_bytes(),b'original')
            self.assertFalse(src.exists())
            self.assertEqual(files.read_json(rec)['status'],'approved')
            with self.assertRaises(ValueError):
                mix.approve(out,confirmed=True)

    def test_start(self):
        for enabled in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                starter.start(path, 'Template test', ['a:2'], ['keys harmony'], shorts=enabled)
                initial = model.load_project(path/'song.json')
                old_path = sys.path[:]
                try:
                    runpy.run_path(str(path/'compose.py'))
                finally:
                    sys.path[:] = old_path
                self.assertEqual(initial, model.load_project(path/'song.json'))
                note = next(iter(initial['tracks'][0]['performance']['notes'].values()))
                self.assertEqual('in' in note, enabled)

    @unittest.skipUnless(os.environ.get('SHORTS_RENDER_TEST') == '1', 'opt-in audio render')
    def test_render(self):
        with tempfile.TemporaryDirectory(dir=mix.ROOT) as tmp:
            path = Path(tmp)
            source = path/'song.json'
            p = fixture()
            shorts.apply(p)
            model.save_json(source, p, new=True)
            out = path/'delivery'
            candidate=mix.deliver(source,out,loop=True)
            self.assertEqual(list(out.glob('*.wav')),[candidate])
            self.assertEqual(files.read_json(out/'approval.json')['status'],'pending')
            self.assertFalse((out/'narration').exists())
            self.assertFalse([f for f in out.rglob('*') if f.suffix in {'.ogg','.mp3','.flac','.mp4'}])
            self.assertEqual(model.load_project(source), p)
            folder=out/'full'
            report = files.read_json(folder/'report.json')
            self.assertTrue(all(report['checks'].values()))
            self.assertTrue((folder/'loop.wav').is_file())
            self.assertTrue((folder/'effective.json').is_file())
            self.assertEqual(report['loop']['length_samples'], 16 * 48000)
            self.assertEqual(report['master']['clipped_samples'], 0)
            target = -14
            self.assertAlmostEqual(report['master']['integrated_lufs'], target, delta=.3)
            track = midi.read_own(folder/'composition.mid')['tracks'][1]['notes']
            self.assertGreater(len({n['velocity'] for n in track}), 1)
            with self.assertRaises(FileExistsError):
                mix.deliver(source, out)


if __name__ == '__main__':
    unittest.main()
