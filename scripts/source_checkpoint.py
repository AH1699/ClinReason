"""Create a recoverable LOCAL source-only archive; never stage, delete or push.

Historical run data remains in place and is deliberately outside this source
checkpoint. Credentials, purchased assets, Git internals and work data are not
included. The archive and every member are checked before success is reported.
"""
from datetime import datetime,timezone
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import uuid

ROOT=Path(__file__).resolve().parents[1]
DIRECTORIES={'benchmark','scripts','tests','config','docs'}
SUFFIXES={'.py','.md','.toml','.json','.txt','.yaml','.yml','.sh'}
SECRET=re.compile(rb'(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|xai-[A-Za-z0-9_-]{30,})')


def main():
    listed=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT)
    selected=[]
    for name in sorted(set(listed.decode().split('\0'))- {''}):
        path=Path(name)
        if path.parts[0] not in DIRECTORIES and len(path.parts)!=1:continue
        if path.suffix not in SUFFIXES and name not in ('.gitignore','.python-version'):continue
        if any(p.startswith('.env') or p in ('.git','__pycache__') for p in path.parts):continue
        source=ROOT/path
        if not source.exists():continue  # A tracked deletion is recorded by Git, not silently recreated.
        if source.is_symlink() or any(p.is_symlink() for p in source.parents):raise ValueError('Linked source: '+name)
        selected.append(name)
    blobs={}
    for name in selected:
        path=ROOT/name;before=path.stat();raw=path.read_bytes();after=path.stat()
        if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('Changing source: '+name)
        if SECRET.search(raw):raise ValueError('Potential credential pattern; source excluded pending review: '+name)
        blobs[name]=raw
    destination=ROOT/'work/source-checkpoints'/('source-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    destination.mkdir(parents=True,mode=0o700)
    archive=destination/'source.tar.gz'
    with tarfile.open(archive,'w:gz') as tar:
        for name,raw in blobs.items():
            info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600
            tar.addfile(info,io.BytesIO(raw))
    hashes={name:hashlib.sha256(raw).hexdigest() for name,raw in blobs.items()}
    with tarfile.open(archive,'r:gz') as tar:
        if {m.name for m in tar.getmembers()}!=set(hashes):raise ValueError('Archive inventory mismatch')
        for member in tar.getmembers():
            if not member.isfile() or hashlib.sha256(tar.extractfile(member).read()).hexdigest()!=hashes[member.name]:raise ValueError('Archive member mismatch')
    for name,want in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=want:raise ValueError('Source changed during checkpoint: '+name)
    manifest={'version':'local-source-checkpoint','created_at':datetime.now(timezone.utc).isoformat(),
        'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'files':hashes,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'source_only':True,'not_a_full_run_data_backup':True,
        'excluded':['credentials','purchasedAssets','work data','data archives','reports','Git objects'],
        'git_writes':False,'publication':False,'deleted_files':0}
    with (destination/'manifest.json').open('x',encoding='utf-8') as stream:json.dump(manifest,stream,indent=2,sort_keys=True)
    print(json.dumps({'directory':str(destination),'source_files':len(hashes),'archive_bytes':archive.stat().st_size,
        'archive_sha256':manifest['archive_sha256'],'recoverable':True,'source_only':True,'git_or_history_modified':False},indent=2))


if __name__=='__main__':main()
