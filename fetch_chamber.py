"""Fetch only the pinned CC0 selections used by prepare_chamber.py. No external code."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
DOWNLOADS = ROOT/'.runtime/downloads'
BANKS = ROOT/'.runtime/sfz'
REPOS = {
    'VCSL': ('c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e',
             ['Idiophones/Struck Idiophones/'+s for s in ('Marimba','Glockenspiel')] +
             ['Idiophones/Plucked Idiophones/Kalimba, Tanzania']),
    'VSCO-2-CE': ('440300901dfe9275fd84e0b7763af1f8443ae62e',
                  ['Strings/'+part+' Section/'+art for part, arts in
                   [('Cello',['pizzT','susvib']),('Viola',['pizz','susvib']),('Violin',['Pizz','susVib'])]
                   for art in arts])
}


def folder(repo):
    return 'chamber-'+repo+'-'+REPOS[repo][0]


def fetch(repo):
    revision, folders = REPOS[repo]
    url = f'https://raw.githubusercontent.com/sgossner/{repo}/{revision}/'
    name = folder(repo)
    DOWNLOADS.mkdir(parents=True,exist_ok=True)
    archive = DOWNLOADS/(name+'.zip')
    manifest = ROOT/'.claude/skills/music-production/scripts/sfizz_banks.json'
    expected = json.loads(manifest.read_text(encoding='utf8'))['banks']['chamber_'+repo.lower()]
    if (BANKS/name).exists():
        print('Already installed:',BANKS/name)
        return

    def download(item):
        for i in range(4):
            try:
                with urllib.request.urlopen(url+urllib.parse.quote(item['path']),timeout=35) as response:
                    data = response.read(item['size']+1)
                if hashlib.sha1(('blob %d'%len(data)).encode()+bytes(1)+data).hexdigest()!=item['sha']:
                    raise ValueError('Sample checksum mismatch: '+item['path'])
                return data
            except OSError:
                if i==3: raise
                time.sleep(i+1)

    if not archive.exists():
        index = f'https://api.github.com/repos/sgossner/{repo}/git/trees/{revision}?recursive=1'
        with urllib.request.urlopen(index,timeout=40) as stream:
            tree = json.load(stream)
        if tree['sha']!=revision or tree['truncated']:
            raise ValueError('Unexpected tree')
        entries = [f for f in tree['tree'] if f['type']=='blob' and
                   (f['path']=='LICENSE' or (f['path'].rsplit('/',1)[0] in folders and
                    f['path'].endswith('.wav') and '..' not in f['path'] and chr(92) not in f['path']))]
        if len(entries) != {'VCSL':76,'VSCO-2-CE':218}[repo]:
            raise ValueError(f'Check selection of {len(entries)} files for {repo}')
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            samples=list(pool.map(download,entries))
        with zipfile.ZipFile(archive,'x') as z:
            for entry,data in zip(entries,samples):
                info = zipfile.ZipInfo(name+'/'+entry['path'])
                info.create_system = 0  # match the pinned Windows ZIP
                z.writestr(info,data)
    with archive.open('rb') as src:
        h = hashlib.sha256()
        for block in iter(lambda:src.read(1024*1024),b''):
            h.update(block)
        checksum = h.hexdigest()
    if checksum != expected['archive_sha256']:
        raise ValueError(f'Archive checksum mismatch for {name}')
    (BANKS/name).mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        z.extractall(BANKS)
    print(repo,len(z.namelist()),archive.stat().st_size,flush=True)


if __name__=='__main__':
    for repo in REPOS:
        fetch(repo)
