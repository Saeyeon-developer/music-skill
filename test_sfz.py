"""Checks for SFZ scheduling, instrument choices and hybrid delivery."""
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np

import sfz_compare
import sample_cleanup
import shorts_mix
from musiclib import audio, files, model, native_sfz as sfz, perform, render, starter, shorts
from musiclib.builder import Song
from musiclib.played import Clock


class NativeInstruments(unittest.TestCase):
    def test_sample_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            (root/'sounds').mkdir()
            take=root/'sounds'/'one take.wav'
            take.write_bytes(b'audio')
            (root/'unused.wav').write_bytes(b'other')
            (root/'main.sfz').write_text('<control>\ndefault_path=sounds/\n#include "notes.sfz"')
            (root/'notes.sfz').write_text('<region> sample=one take.wav\n')
            self.assertEqual(sample_cleanup.references(root,'main.sfz'),{take})
            self.assertNotEqual(sfz.fingerprint(root),sfz.tree_digest(root,[take]))
            (root/'notes.sfz').write_text('<region> sample=missing.wav')
            with self.assertRaisesRegex(ValueError,'Missing sample'):
                sample_cleanup.references(root,'main.sfz')

    @unittest.skipUnless(os.environ.get('SHORTS_RENDER_TEST')=='1','uses local banks')
    def test_chamber_samples(self):
        song=Song('Chamber check',4,120,performance={'version':2})
        song.section('a',4)
        for key,spec in sfz.PRESETS.items():
            if not spec.bank.startswith('chamber_'):
                continue
            part=song.part(key,'harmony',engine='sfz',sfz=key)
            for bar,pitch in enumerate([spec.low,(spec.low+spec.high)//2,spec.high],1):
                part.note(bar,1,pitch,1.55,velocity=(40,75,110)[bar-1])
        self.assertEqual(len(song.project['tracks']),10)
        shorts.apply(song.project)
        model.validate(song.project)
        deps=sfz.dependencies(song.project['tracks'])
        with tempfile.TemporaryDirectory(dir=shorts_mix.ROOT) as tmp:
            for t in song.project['tracks']:
                with self.subTest(instrument=t['sfz']):
                    folder=Path(tmp)/t['id']
                    folder.mkdir()
                    wav=folder/'take.wav'
                    sfz.render(t,Clock(song.project),9*audio.RATE,deps[t['id']][0],folder,wav)
                    take=audio.read_wav(wav)[0].copy()
                    for at in (0,2,4):
                        sound=take[at*audio.RATE:(at+1)*audio.RATE]
                        self.assertGreater(audio.rms(sound),1e-6)

    def test_presets(self):
        with tempfile.TemporaryDirectory() as path:
            parts = ['i%d %s sfz:%s' % (i, 'drums' if p.drums else 'harmony', k)
                     for i,(k,p) in enumerate(sfz.PRESETS.items())]
            starter.start(path,'SFZ instruments',['a:2'],parts,shorts=True)
            song = model.load_project(Path(path)/'song.json')
            self.assertEqual({t['sfz'] for t in song['tracks']},set(sfz.PRESETS))
            self.assertEqual(model.validate(song)['warnings'],[])
            song['tracks'][0]['sfz'] = '../not-a-preset'
            with self.assertRaises(ValueError):
                model.validate(song)

    def test_cc_and_timing(self):
        s=Song('events',2,tempo=[[0,120],[4,60]])
        s.section('a',2)
        t=s.part('strings','rhythm',engine='sfz',sfz='emily',
                 performance={'cc':[[0,11,80]],'bend':[[4,1]]})
        t.note(2,2,61,1,90)
        events=sfz.events(t.track,Clock(s.project))
        self.assertIn([0,0,11,80],events)
        self.assertIn([96000,1,683],events)
        self.assertIn([144000,3,61,90],events)
        self.assertIn([192000,2,61,0],events)
        self.assertEqual(events[-1],[288000,0,64,0])
        with self.assertRaises(ValueError):
            s.part('kit','drums',engine='sfz',sfz='swirly').note(1,1,37,.2)

    def test_balance(self):
        p=sfz_compare.cue(True).project
        self.assertEqual(model.validate(p)['warnings'],[])
        played, report=perform.effective(p)
        self.assertIn('guitar',report['applied'])
        self.assertTrue(any(c==64 and v>0 for _,c,v in played['tracks'][0]['performance']['cc']))
        self.assertEqual([t['mix'] for t in p['tracks']],
                         [t['mix'] for t in sfz_compare.cue(False).project['tracks']])

    def test_acoustic_strings(self):
        s=Song('Acoustic',2,120,performance={'version':2})
        s.section('a',2)
        for name in ('steel','nylon','finger'):
            part=s.part(name,'rhythm',engine='sfz',sfz=name)
            chord=[48,52,55,60,64]
            part.chord(1,1,chord,1,velocity=72)
            part.chord(1,3,[60,64,67],1,velocity=64)
            keys=list(sfz.guitar_keys(part.track).values())
            self.assertEqual(len(set(k//21 for k in keys[5:])),3)
            tuning=[40,45,50,55,59,64]
            self.assertEqual([tuning[k//21]+k%21 for k in keys],chord+[60,64,67])
            self.assertEqual([n['pitch'] for n in part.track['notes']][:5],chord)
            part.chord(2,1,[40,41,42],1,velocity=61)
            with self.assertRaisesRegex(ValueError,'voicing'):
                sfz.guitar_keys(part.track)

    def test_percussion(self):
        s=Song('Motion',2,120,performance={'version':2})
        s.section('a',2)
        shaker=s.part('motion','drums',engine='sfz',sfz='handperc')
        shorts.shaker_bar(shaker,1,70)
        self.assertEqual([n['pitch'] for n in shaker.track['notes']],[70,71]*8)
        self.assertEqual(shaker.track['mix']['level_dbfs'],-35)
        with self.assertRaises(ValueError):
            shaker.note(2,1,36,.2)
        kit=s.part('kit','drums',engine='sfz',sfz='gogodze')
        with self.assertRaises(ValueError):
            kit.note(1,1,49,.2)
        kit.note(1,1,36,.2)
        shorts.apply(s.project)
        model.validate(s.project)

    @unittest.skipUnless(os.environ.get('SHORTS_RENDER_TEST')=='1','uses local banks')
    def test_hybrid_render_and_cache(self):
        with tempfile.TemporaryDirectory(dir=shorts_mix.ROOT) as tmp:
            root=Path(tmp)
            song=sfz_compare.cue(True)
            song.project['tracks'][1]=sfz_compare.cue(False).project['tracks'][1]
            song.save(root/'song.json')
            for name in ['first','again']:
                report=render.render(root/'song.json',root/name,sfz_compare.CONFIG,draft=True)
                self.assertEqual(report['cache_hits'],0 if name=='first' else 4)
                self.assertEqual(len(report['dependencies']['sfizz']),3)
                self.assertTrue(all(report['checks'].values()))
                for track in files.read_json(root/name/'stem_receipts.json'):
                    wav=root/name/track['processed_stem']
                    self.assertIsNone(audio.take_fault(wav,960000))
            self.assertEqual(model.file_hash(root/'first/master.wav'),model.file_hash(root/'again/master.wav'))


if __name__=='__main__':
    unittest.main()
