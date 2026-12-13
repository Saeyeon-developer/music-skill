"""Render eight bars with the new acoustic presets for a quick listening check."""
import argparse
from pathlib import Path

from shorts_mix import ROOT, render, shorts
from musiclib.builder import Song

CONFIG = ROOT / 'music-config.json'


def cue():
    song = Song('Paper Kite', 8, 120, config=CONFIG, loop={'start_bar':0}, performance={'version':2})
    song.section('pick',4,'Nylon guitar picks a line over sparse piano answers')
    song.section('lift',4,'Steel guitar takes the offbeats, piano carries the line')
    song.project['mix']['target_lufs'] = -16
    def part(name,role,instrument,**mix):
        return song.part(name,role,engine='sfz',sfz=instrument,mix=mix)
    finger = part('finger','melody','finger',level_dbfs=-22,pan=.07,highpass=104)
    steel = part('steel','rhythm','steel',level_dbfs=-28,pan=.22,highpass=125)
    keys = part('keys','melody','meta_piano',level_dbfs=-23,highpass=105,pan=-.12)
    bass = part('bass','bass','meatbass')
    kit = part('kit','drums','gogodze',level_dbfs=-31)
    perc = part('shaker','drums','handperc',level_dbfs=-36)
    changes = [
        ('G',43,[55,59,62,67]),('D/F#',42,[54,57,62,66]),
        ('Em7',40,[52,55,59,62]),('Cmaj7',36,[52,55,59,64]),
        ('G',43,[50,55,59,67]),('Bm7',35,[54,57,62,66]),
        ('Cmaj7',36,[52,55,59,64]),('D7',38,[54,57,60,62])]
    melody = [
        [(1,55,1),(1.5,59,.44),(2,62,.72),(3,67,.8),(4,66,.46),(4.5,62,.42)],
        [(1,57,.68),(2,62,.4),(2.5,66,1.1),(4,64,.65)],
        [(1,55,.87),(1.5,59,.5),(2,62,.7),(3,67,.42),(3.5,71,1.12)],
        [(1,67,.64),(2,64,1.38),(4.5,62,.43)],
        [(1,71,.69),(2,74,.43),(2.5,79,.89),(4,78,.4),(4.5,74,.38)],
        [(1,71,.6),(2,69,.44),(2.5,74,1.25),(4,71,.71)],
        [(1,72,.64),(2,76,.43),(2.5,79,.72),(3.5,76,.45),(4,72,.58)],
        [(1,69,.67),(2,74,.45),(2.5,72,.62),(3.5,69,.41),(4,66,.58)]]
    for b,(symbol,root,shape) in enumerate(changes,1):
        song.harmony(b,1,symbol)
        lead = finger if b<=4 else keys
        for i,(beat,pitch,duration) in enumerate(melody[b-1]):
            lead.note(b,beat,pitch,duration,(76,63,71,81,65,59)[i],phrase=f'p{(b+1)//2}')
        if b<=4:
            keys.chord(b,2.5 if b%2 else 1,shape[:3],1.15,velocity=49)
        else:
            for beat in ([1,2.5,4] if b in (5,7) else [1.5,3]):
                steel.chord(b,beat,shape,.68 if beat<3 else .39,velocity=63 if beat==1 else 54)
        bass.note(b,1,root,1.65,70)
        if b!=4:
            bass.note(b,3,root+7 if b not in (2,8) else 38,1.06,60)
        if b>=3:
            kit.note(b,1,36,.25,66)
            kit.note(b,2,37,.21,56)
            if b not in (4,8):
                kit.note(b,3.5 if b==6 else 3,36,.23,55)
                kit.note(b,4,38,.24,54)
            else:
                kit.note(b,3.5,45,.2,46)
            if b>=5:
                for beat in (1.5,2.5,3.5):
                    kit.note(b,beat,42,.16,47 if beat!=2.5 else 53)
        if b in (2,3,5,6,7):
            shorts.shaker_bar(perc,b,70,velocity=59)
        if b in (4,8):
            perc.note(b,2.5,60,.2,55)
            perc.note(b,3,61,.25,63)
    shorts.apply(song.project)
    return song


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    out = parser.parse_args().output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    cue().save(out/'song.json')
    report = render.render(out/'song.json',out/'full',CONFIG)
    print(report['status'],report['loop']['integrated_lufs'],report['performance']['applied'])
