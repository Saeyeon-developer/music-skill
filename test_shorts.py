"""Shorts regression checks. Set SHORTS_RENDER_TEST=1 to exercise the installed banks."""
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
import numpy as np
from unittest.mock import patch
from copy import deepcopy
from contextlib import redirect_stdout
from pathlib import Path

import shorts_mix as mix
from musiclib import audio, model, shorts, shorts_review, starter, midi, files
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
    def test_render_code_keys(self):
        from musiclib import codekey, render

        code = codekey.digest_of(b'def play(x): return x * 2\n')
        self.assertEqual(code, codekey.digest_of(
            b'# volume\r\ndef play(x):\r\n    """Gain."""\r\n    return x*2\r\n'))
        self.assertNotEqual(code, codekey.digest_of(b'def play(x): return x * 3\n'))
        modules = render.module_closure(render.SYNTHESIS)
        self.assertIn('rawtake.py', modules)
        self.assertNotIn('render.py', modules)
        self.assertNotIn('native_sfz.py', modules)

    def test_decoder_and_amp_keys(self):
        from musiclib import amp, layered, render

        cfg = {'fluidsynth': {'sha256': 'player'}, 'ffmpeg': {'sha256': 'decoder'}}
        font = {'sha256': 'bank', 'path': 'bank.sf3'}
        song = fixture()
        track = song['tracks'][0]
        self.assertNotIn('decoder', render.take_programs(cfg, track, font))
        with patch.object(layered, 'decodes', return_value=True):
            self.assertEqual(render.take_programs(cfg, track, font)['decoder'], 'decoder')
        self.assertEqual(render.take_programs({}, {'engine': 'sfz'}, None), {})
        track['mix']['amp'] = {'voice': 'crunch'}
        with patch.object(audio, 'soundfont_for', return_value=('demo', font)), \
                patch.object(amp, 'bank_gain_db', side_effect=[0, 3]):
            def stem():
                return render.stem_identity(song, track, 'take', 'raw', 48000, 'code', cfg)
            self.assertNotEqual(stem(), stem())

    def test_loop_ignores_noise_pitch(self):
        from musiclib import loop

        song = Song('Sweep', 4, 120)
        song.section('a', 4)
        song.part('fall', 'texture', engine='synth', synth={'preset': 'downlifter'}).note(1, 1, 60, 1)
        song.project['loop'] = {'start_bar': 0}
        model.validate(song.project)
        seam = loop.seam(song.project, model.Clock(song.project))
        self.assertEqual(seam['timbre']['entering'], ['fall'])
        self.assertEqual(seam['pitch']['after'], [])

    def test_profile_output_includes_sections(self):
        import studio

        with tempfile.TemporaryDirectory() as tmp:
            source, report = Path(tmp)/'song.json', Path(tmp)/'profile.json'
            model.save_json(source, fixture())
            args = studio.build_parser().parse_args(['profile', str(source), '--output', str(report)])
            with redirect_stdout(io.StringIO()) as captured:
                studio.main(args)
            brief = json.loads(captured.getvalue())['sections']
            full = files.read_json(report)
            self.assertEqual([s['section'] for s in brief], ['a', 'b'])
            self.assertEqual(sum(s['notes'] for s in full['sections']), full['notes'])
            for summary, section in zip(brief, full['sections']):
                self.assertEqual(summary['notes_per_bar'], section['notes'] / section['bars'])
                self.assertEqual(summary['phrases'], section['melody']['phrases'])

    def test_pulse_and_breath(self):
        song = Song('Pulse',4,120,performance={'version':2})
        song.section('a',4)
        p = song.part('mallet','melody',program=12)
        for b in range(1,5):
            for i in range(8):
                p.note(b,1+i/2,64,.5,velocity=72)
        self.assertTrue(any('no half-beat rest' in h for h in shorts.check(song.project)))
        notes = p.track['performance']['notes']
        clock = model.Clock(song.project)
        flat = deepcopy(song.project)
        for field,val in [('velocity',65),('timing_ms',1),('gate',.85)]:
            copy = deepcopy(p.track)
            next(iter(copy['performance']['notes'].values()))[field] = val
            before = deepcopy(copy)
            shorts._pulse(copy,clock)
            self.assertEqual(copy,before)
        shorts._pulse(p.track,clock)
        self.assertEqual([v['velocity'] for v in notes.values()][:4],[76,69,73,69])
        del notes[p.track['notes'].pop(7)['id']]
        self.assertFalse(any('no half-beat rest' in h for h in shorts.check(song.project)))
        copy = deepcopy(flat)
        shorts.apply(copy,profiles={'mallet':'grid'})
        self.assertEqual(flat,copy)
        first = deepcopy(flat)
        shorts.apply(first)
        shorts.apply(flat,keep=first)
        self.assertEqual(flat,first)

    def test_listening_cues(self):
        n = audio.RATE
        data = np.zeros((n*2,2),dtype=np.float32)
        data[:n*2//5] = .1
        self.assertEqual(shorts_review.mono_check(data),dict(loss_db=0,attention=[]))
        data[n*2//5:n*6//5] = [.1,-.1]
        span, = shorts_review.mono_check(data)['attention']
        self.assertEqual((span['start'],span['end']),(.4,1.2))
        data[:] = 0
        events = []
        for i in range(10):
            events.append(dict(on=i*.4,start_seconds=i*.2,pitch=70+i%2))
            data[i*n//5:i*n//5+200] = .3 if i%2 or i==6 else .08
        hits = shorts_review.attacks(data,events,model.Clock(fixture()))
        hit, = hits['attention']
        self.assertEqual((hit['seconds'],hit['keys'],hit['bar']),(1.2,[70],1))
        self.assertGreater(hit['above_median_db'],10)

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
    def test_natural_tail_and_draft_reuse(self):
        with tempfile.TemporaryDirectory(dir=mix.ROOT) as tmp:
            path = Path(tmp)
            song = Song('Natural ending',4,120,performance={'version':2})
            song.section('a',4)
            part = song.part('mallet','melody',engine='sfz',sfz='marimba')
            for bar in range(1,5):
                for i in range(8):
                    part.note(bar,1+i/2,60,.4,velocity=65)
            shorts.apply(song.project)
            source = path/'song.json'
            song.save(source)
            mix.render.render(source,path/'r1'/'render',mix.ROOT/'music-config.json',
                              cache=path/'cache',draft=True)
            out = path/'delivery-01'
            candidate = mix.deliver(source,out)
            report = files.read_json(out/'full'/'report.json')
            self.assertEqual(report['cache_hits'],1)
            self.assertEqual(report['stems_reused'],1)
            self.assertFalse((out/'cache').exists())
            review = files.read_json(out/'review.json')
            self.assertIsNotNone(review['attacks']['mallet']['strongest'])
            self.assertGreater(review['seconds'],12)
            self.assertEqual(review['seconds'],audio.read_wav(candidate)[1]['seconds'])
            self.assertEqual(model.load_project(source),model.load_project(out/'full.json'))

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
            review = files.read_json(out/'review.json')
            self.assertEqual(review['seconds'],16)
            self.assertIsNotNone(review['attacks']['shaker']['strongest'])
            self.assertFalse((out/'narration').exists())
            self.assertFalse([f for f in out.rglob('*') if f.suffix in {'.ogg','.mp3','.flac','.mp4'}])
            self.assertEqual(model.load_project(source), p)
            folder=out/'full'
            report = files.read_json(folder/'report.json')
            self.assertEqual(review['integrated_lufs'],report['loop']['integrated_lufs'])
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
