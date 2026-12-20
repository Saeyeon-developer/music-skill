"""Render one WAV for review. Move it only after the listener explicitly approves it."""
import argparse
import shutil
import sys
import wave
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.claude' / 'skills' / 'music-production' / 'scripts'))
from musiclib import files, midi, model, render, shorts, shorts_review, starter


def deliver(source, output, *, loop=False):
    project = deepcopy(model.load_project(source))
    warning = starter.behind_script(source)
    if warning:
        raise ValueError(warning)
    if loop:
        if project.get('loop', {}).get('start_bar', 0):
            raise ValueError('The score has an intro. Omit --loop to preserve it.')
        project.setdefault('loop', {'start_bar': 0})
    model.validate(project)
    clock = model.Clock(project)
    print(f"Score: {project['clock']['bars']} bars | about {clock.end:.1f} s before tempo shaping "
          f"+ {clock.tail:g} s render tail | {len(project['tracks'])} parts", flush=True)
    hints = list(shorts.check(project))
    for hint in hints:
        print('Shorts:', hint)
    output.mkdir(parents=True, exist_ok=False)
    score = output/'full.json'
    model.save_json(score, project, new=True)
    # Share the project's verified takes with studio.py round and earlier deliveries.
    report = render.render(score, output/'full', ROOT/'music-config.json', cache=output.parent/'cache')
    if report['status']!='TECHNICAL_PASS_AUDITION_PENDING' or not all(report['checks'].values()):
        raise ValueError('Full render checks failed. No candidate was published.')
    name = 'loop.wav' if 'loop' in project else 'master.wav'
    raw = output/'full'/name
    with wave.open(str(raw),'rb') as wav:
        frames,rate = wav.getnframes(),wav.getframerate()
        expected = report['loop']['end_sample'] if 'loop' in project else report['master']['frames']
        if frames!=expected or rate!=48000 or wav.getsampwidth()!=3 or wav.getnchannels()!=2:
            raise ValueError('Unexpected delivery WAV format or duration')
    review = shorts_review.review(project, output/'full', raw, report, hints)
    model.save_json(output/'review.json',review,new=True)
    print(f"Reused: {report['cache_hits']}/{report['stem_count']} takes, {report['stems_reused']} processed stems")
    print(f"Mix: {review['integrated_lufs']:.1f} LUFS | {review['true_peak_dbtp']:.1f} dBTP | "
          f"mono loss {review['mono']['loss_db']:.1f} dB | {output/'review.json'}")
    for span in review['mono']['attention'][:5]:
        print(f"Listen in mono at {span['start']:.2f}-{span['end']:.2f}s (loss up to {span['worst_loss_db']} dB)")
    for ident, result in review['attacks'].items():
        for hit in result['attention']:
            print(f"Listen to {ident} {hit['keys']} at {hit['seconds']:.3f}s, bar {hit['bar']} "
                  f"beat {hit['beat']} (+{hit['above_median_db']:.1f} dB vs similar hits)")
    filename = source.resolve().parent.name+'.wav'
    candidate = output/filename
    with raw.open('rb') as src, candidate.open('xb') as dst:
        shutil.copyfileobj(src,dst)
    model.save_json(output/'approval.json',dict(status='pending',filename=filename,
                    sha256=model.file_hash(candidate),frames=frames,rate=rate),new=True)
    print(f'Awaiting human approval | {frames/rate:.3f} s | {candidate}')
    return candidate


def approve(output, *, confirmed=False):
    if not confirmed:
        raise ValueError('Explicit human approval of this exact version is required.')
    base = ROOT/'projects'
    output = output.absolute()
    if (output.parent.parent!=base or not all(files.real_folder(p) for p in (base,output.parent,output))
            or '..' in output.parts):
        raise ValueError('Expected projects/<song>/<delivery> without links.')
    path = output/'approval.json'
    if not files.regular_file(path):
        raise ValueError('Missing approval record.')
    receipt = files.read_json(path)
    if receipt.get('status')!='pending' or receipt.get('filename')!=output.parent.name+'.wav':
        raise ValueError('This delivery is not pending for this song.')
    src = output/receipt['filename']
    if not files.regular_file(src) or model.file_hash(src)!=receipt['sha256']:
        raise ValueError('Candidate missing or changed. Render and review again.')
    collection = ROOT/'bgm-collection'
    collection.mkdir(exist_ok=True)
    if not files.real_folder(collection):
        raise ValueError('Invalid collection directory.')
    dst = collection/src.name
    if files.occupied(dst):
        raise FileExistsError(f'Already in collection: {dst}')
    files.publish_new(src,dst)
    receipt.update(status='approved',approved_at=datetime.now(timezone.utc).isoformat())
    model.save_json(path,receipt)
    print('Approved WAV',dst)
    return dst


if __name__ == '__main__':
    approving = sys.argv[1:2]==['approve']
    parser = argparse.ArgumentParser(description=__doc__)
    if approving:
        parser.add_argument('approve',choices=['approve'])
        parser.add_argument('output',type=Path)
        parser.add_argument('--confirmed',action='store_true',required=True,
                            help='Only after the listener explicitly approves the supplied version')
    else:
        parser.add_argument('source',type=Path)
        parser.add_argument('output',type=Path,help='projects/<song>/<new-delivery>')
        parser.add_argument('--loop',action='store_true',help='fold the tail to bar one')
    args = parser.parse_args()
    try:
        if approving:
            approve(args.output,confirmed=args.confirmed)
        else:
            deliver(args.source,args.output,loop=args.loop)
    except (ValueError,OSError,KeyError,wave.Error) as error:
        parser.exit(2,f'ERROR: {error}\n')
