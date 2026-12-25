"""Offline SQLite recovery bundle. Stop ALL app/worker processes before use.
Contains sensitive data: keep on an encrypted, access-controlled volume.
Restore is deliberately restricted to a fresh, isolated directory.
"""
import argparse, hashlib, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from uuid import UUID


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def ensure_id(value):
    if str(UUID(value))!=value:raise ValueError('Invalid document ID')
    return value


def snapshot_rows(db):
    with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:
        if conn.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity check failed')
        if conn.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Foreign key check failed')
        return conn.execute('SELECT id,sha256 FROM documents').fetchall()


def new_target(path):
    path=Path(path).resolve()
    if path.exists():raise ValueError('Destination already exists; never overwrite data')
    if not path.parent.is_dir():raise ValueError('Destination parent must exist')
    return path


def backup(data, destination):
    data=Path(data).resolve(); dest=new_target(destination)
    if dest.is_relative_to(data):raise ValueError('Backup must be outside live data directory')
    db=data/'adaptive.db'
    if not db.is_file():raise ValueError('SQLite database not found')
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.adaptive-backup-') as temp:
        stage=Path(temp)/'snapshot';stage.mkdir(mode=0o700);(stage/'files').mkdir(mode=0o700)
        with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(stage/'adaptive.db') as out:src.backup(out)
        # Revoke copied sessions. The backup should not resurrect active credentials.
        with sqlite3.connect(stage/'adaptive.db') as out:
            out.execute('DELETE FROM sessions')
        manifest={'format':1,'database_sha256':digest(stage/'adaptive.db'),'files':{}}
        for did,expected in snapshot_rows(stage/'adaptive.db'):
            ensure_id(did);src=data/'files'/did;target=stage/'files'/did
            if src.is_symlink() or not src.is_file():raise ValueError('Missing or unsafe original file')
            shutil.copyfile(src,target);target.chmod(0o600)
            actual=digest(target)
            if actual!=expected:raise ValueError('Original checksum mismatch; no backup published')
            manifest['files'][did]=actual
        (stage/'adaptive.db').chmod(0o600)
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2));(stage/'manifest.json').chmod(0o600)
        if dest.exists():raise ValueError('Destination appeared during backup')
        stage.rename(dest)
    return manifest


def restore(snapshot,destination):
    src=Path(snapshot).resolve();dest=new_target(destination)
    if dest.is_relative_to(src):raise ValueError('Restore must be outside backup directory')
    manifest=json.loads((src/'manifest.json').read_text());db=src/'adaptive.db'
    if manifest.get('format')!=1 or db.is_symlink() or digest(db)!=manifest['database_sha256']:raise ValueError('Invalid snapshot database checksum')
    expected=dict(snapshot_rows(db))
    if expected!=manifest['files']:raise ValueError('Snapshot document manifest mismatch')
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.adaptive-restore-') as temp:
        stage=Path(temp)/'restore';stage.mkdir(mode=0o700);(stage/'files').mkdir(mode=0o700)
        shutil.copyfile(db,stage/'adaptive.db');(stage/'adaptive.db').chmod(0o600)
        for did,checksum in expected.items():
            ensure_id(did);file=src/'files'/did
            if file.is_symlink() or not file.is_file() or digest(file)!=checksum:raise ValueError('Snapshot file checksum mismatch')
            target=stage/'files'/did;shutil.copyfile(file,target);target.chmod(0o600)
        if dest.exists():raise ValueError('Destination appeared during restore')
        stage.rename(dest)
    return len(expected)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['backup','restore']);p.add_argument('source',type=Path);p.add_argument('destination',type=Path);p.add_argument('--offline-confirmed',action='store_true',help='All processes stopped; restore target isolated; deletion review required before exposure')
    a=p.parse_args()
    if not a.offline_confirmed:p.error('Stop application/worker and confirm offline operation')
    if a.operation=='backup':print('Snapshot verified:',len(backup(a.source,a.destination)['files']),'documents')
    else:print('Isolated restore verified:',restore(a.source,a.destination),'documents; review later deletions before opening')

if __name__=='__main__':main()
