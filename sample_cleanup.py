"""Audit the local studio. --apply retires only verified, explicitly selected files."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'.claude/skills/music-production/scripts'))
from musiclib import files, native_sfz as sfz

CONFIG = ROOT/'music-config.json'
BUILD = sfz.RUNTIME/'build'
RETIRED = {
    'piano_osiris': ('piano_osiris-b10.sf2','osiris'),
    'iowa_guitar': ('iowa_guitar-b8.sf2','nylon'),
    'bass_sneaky': ('bass_sneaky-b1.sf2','meatbass'),
    'guitar_shiny': ('guitar_shiny-b1.sf2','emily'),
}
AUDIO = {'.wav','.ogg','.flac'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def references(root, entry):
    """Static includes in the pinned banks. Reject unknown paths rather than guessing."""
    seen = set()
    base = root/entry
    def visit(path):
        path = path.resolve()
        require(path.is_relative_to(root) and files.regular_file(path), f'Bad mapping {path}')
        if path in seen:
            return ''
        seen.add(path)
        source = path.read_text(encoding='utf-8-sig')
        includes = re.findall(r'^\s*#include\s+"([^"]+)"',source,re.M)
        return source+'\n'+'\n'.join(visit(path.parent/s) for s in includes)

    text = visit(base)
    defaults = re.findall(r'^\s*default_path=(.*)',text,re.M)
    require(len(defaults)<=1, f'Check default_path: {entry}')
    parent = base.parent/(defaults[0].strip() if defaults else '')
    samples = set()
    for value in re.findall(r'\bsample\s*=\s*([^\r\n]+)',text):
        if value.strip()=='*silence':
            continue
        match = re.match(r'(.+?\.(?:wav|flac|ogg))(?=\s|$)',value,re.I)
        require(match, f'Unknown sample reference: {value}')
        path = (parent/match[1].replace(chr(92),'/')).resolve()
        require(path.is_relative_to(root) and files.regular_file(path), f'Missing sample {path}')
        samples.add(path)
    require(samples, f'Empty mapping: {entry}')
    return samples


def sfz_plan():
    manifest = files.read_json(sfz.SCRIPTS/'sfizz_banks.json')
    require(sfz.file_hash(sfz.DLL)==manifest['dll_sha256'],'Check sfizz installation')
    remove = []
    for name,bank in manifest['banks'].items():
        directory = bank['repo']+'-'+bank['revision']
        root = sfz.BANKS/directory
        require(root.parent==sfz.BANKS and root.resolve()==root, 'Unexpected bank path')
        installed = sfz.fingerprint(root)
        require(installed in (bank['tree_sha256'],bank.get('trimmed_sha256')),f'Unexpected files in {name}')
        used = set()
        for preset in sfz.PRESETS.values():
            if preset.bank==name:
                used.update(references(root,preset.patch))
        require(used, f'No registered presets: {name}')
        contents = set(files.tree(root))
        extras = {p for p in contents-used if p.suffix.lower() in AUDIO}
        if not extras:
            continue
        require(sfz.tree_digest(root,contents-extras)==bank.get('trimmed_sha256'),
                f'Unapproved change to the retained samples of {name}')
        archive = sfz.RUNTIME/'downloads'/(directory+'.zip')
        require(files.regular_file(archive) and sfz.file_hash(archive)==bank['archive_sha256'],
                f'Original archive unavailable: {archive.name}')
        with ZipFile(archive) as z:
            for path in sorted(extras):
                digest = sha256(z.read(path.relative_to(sfz.BANKS).as_posix())).hexdigest()
                require(sfz.file_hash(path)==digest,f'Archive mismatch: {path}')
                remove.append((path,digest))
        print(name,len(extras),sum(p.stat().st_size for p in extras))
    return remove


def soundfont_plan():
    config = files.read_json(CONFIG)
    fonts = config['soundfonts']
    lock = files.read_json(sfz.SCRIPTS.parent/'references/soundbank-lock.json')
    records = files.read_json(BUILD/'files.json')
    remove = []
    for name,(filename,replacement) in RETIRED.items():
        if name not in fonts:
            continue
        path = BUILD/filename
        bank = fonts[name]
        require(replacement in sfz.PRESETS and Path(bank['path']).resolve()==path,
                f'Check replacement and path for {name}')
        digest = lock['prebuilt']['lite']['builds'][name]['from_sha256']
        require(files.regular_file(path) and bank['sha256']==digest==sfz.file_hash(path),
                f'Unexpected SoundFont: {filename}')
        require(not any(Path(b['path']).resolve()==path for k,b in fonts.items() if k!=name),
                f'Another preset uses {filename}')
        for score in (ROOT/'projects').rglob('*.json'):
            require(name.encode() not in score.read_bytes(), f'{score} still refers to {name}')
        del fonts[name]
        records['files'].pop(filename,None)
        remove.append((path,digest))
        print(name,'-> sfz:'+replacement,path.stat().st_size)
    return remove,config,records


def clean(apply=False):
    for path in (sfz.RUNTIME,sfz.BANKS,BUILD,sfz.RUNTIME/'downloads'):
        require(files.real_folder(path) and path.resolve()==path,f'Missing or linked folder {path}')
    require(files.regular_file(CONFIG) and files.regular_file(BUILD/'files.json'),'Check local settings')
    before = sfz.file_hash(CONFIG),sfz.file_hash(BUILD/'files.json')
    fonts,config,records = soundfont_plan()
    samples = sfz_plan()
    targets = samples+fonts
    print('Files:',len(targets),'Bytes:',sum(p.stat().st_size for p,_ in targets))
    if not apply or not targets:
        return
    require(before==(sfz.file_hash(CONFIG),sfz.file_hash(BUILD/'files.json')),'Settings changed')
    if fonts:
        files.write_json(CONFIG,config)
        files.write_json(BUILD/'files.json',records)
    for path,digest in targets:
        require(path.resolve()==path and path.is_relative_to(sfz.RUNTIME) and files.regular_file(path)
                and sfz.file_hash(path)==digest, f'Changed since audit: {path}')
        path.unlink()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true',help='Apply the verified cleanup, otherwise just report')
    clean(**vars(parser.parse_args()))
