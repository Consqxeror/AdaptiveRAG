"""Release hardening and offline SQLite recovery regression tests."""
import hashlib, sqlite3, uuid
import pytest
from fastapi.testclient import TestClient
from test_app import app,register,upload,wait
from backend import main,store as s,backup
from sqlalchemy import select

@pytest.fixture(autouse=True)
def reset_limit():
    with main.limit_lock:main.limiter.clear()
    yield
    with main.limit_lock:main.limiter.clear()


def test_validation_does_not_echo_secret():
    with TestClient(app) as c:
        secret='do-not-return-this-secret'*9
        r=c.post('/api/v1/auth/register',json={'name':'Test','email':'tester@example.com','password':secret})
        assert r.status_code==422 and secret not in r.text and 'input' not in r.json()
        assert r.headers['cache-control']=='no-store' and r.headers['x-request-id']


def test_request_body_limits_and_early_headers():
    with TestClient(app) as c:
        r=c.post('/api/v1/auth/login',content=b'x'*(2*1024*1024+1),headers={'Content-Type':'application/json'})
        assert r.status_code==413,r.text
        assert r.headers['x-request-id'] and r.headers['cache-control']=='no-store'
        r=c.post('/api/v1/auth/register',headers={'Origin':'https://foreign.example'},json={})
        assert r.status_code==403 and r.headers['x-content-type-options']=='nosniff'
        assert 'camera=()' in r.headers['permissions-policy']


def test_chunked_request_limit():
    with TestClient(app) as c:
        r=c.post('/api/v1/auth/login',content=iter([b'x'*1024*1024]*3),headers={'Content-Type':'application/json'})
        assert r.status_code==413,r.text


def test_production_origin_and_host(monkeypatch):
    monkeypatch.setattr(main,'SECURE',True);monkeypatch.setattr(main,'ORIGIN','https://research.example')
    with TestClient(app,base_url='https://research.example') as c:
        assert c.get('/').status_code==200
        assert c.get('/',headers={'Host':'foreign.example'}).status_code==400
        assert c.post('/api/v1/auth/login',json={}).status_code==403
        r=c.post('/api/v1/auth/register',headers={'Origin':'https://research.example'},json={'name':'Release test','email':f'{uuid.uuid4().hex}@example.com','password':'TestPassword!123'})
        assert r.status_code==200
        cookie=r.headers['set-cookie'].lower(); assert 'secure' in cookie and 'httponly' in cookie and 'samesite=lax' in cookie
        assert r.headers['strict-transport-security']


def test_rate_limit_retry_after():
    with TestClient(app) as c:
        for _ in range(8):assert c.post('/api/v1/auth/login',json={'email':'not-real@example.com','password':'wrong'}).status_code==401
        r=c.post('/api/v1/auth/login',json={'email':'not-real@example.com','password':'wrong'})
        assert r.status_code==429 and int(r.headers['retry-after'])>0


def test_deleted_conversation_events_redacted():
    with TestClient(app) as c:
        h=register(c,f'{uuid.uuid4().hex}@example.com');d=upload(c,h,'test.txt',b'Attendance is 75 percent.')
        result=c.post('/api/v1/chat',json={'question':'Attendance?','document_ids':[d['document_id']]},headers=h).json();assert wait(c,result['job_id'])['status']=='succeeded'
        assert c.delete('/api/v1/conversations/'+result['conversation_id'],headers=h).status_code==200
        with s.engine.connect() as db:
            rows=s.rows(db.execute(select(s.job_events).where(s.job_events.c.job_id==result['job_id'])))
        assert all(x['payload']['result'] is None for x in rows)
        assert c.get('/api/v1/messages/'+result['message_id']).status_code==404


def test_release_asset_and_cache_policy():
    with TestClient(app) as c:
        page=c.get('/');assert '/assets/release.css' in page.text and 'aria-labelledby="dialog-title"' in page.text
        css=c.get('/assets/release.css');assert css.status_code==200 and 'prefers-reduced-motion' in css.text
        assert css.headers['cache-control']=='public, max-age=0, must-revalidate'
        assert page.headers['cache-control']=='no-store'


def test_backup_restore_and_tamper_detection(tmp_path):
    data=tmp_path/'data';data.mkdir();(data/'files').mkdir();did=str(uuid.uuid4());raw=b'Example document bytes';(data/'files'/did).write_bytes(raw)
    with sqlite3.connect(data/'adaptive.db') as db:
        db.executescript('CREATE TABLE documents(id TEXT PRIMARY KEY,sha256 TEXT); CREATE TABLE sessions(token TEXT);')
        db.execute('INSERT INTO documents VALUES (?,?)',(did,hashlib.sha256(raw).hexdigest()));db.execute("INSERT INTO sessions VALUES ('old-secret')")
    snap=tmp_path/'backup';manifest=backup.backup(data,snap);assert did in manifest['files']
    restored=tmp_path/'restored';assert backup.restore(snap,restored)==1
    assert (restored/'files'/did).read_bytes()==raw
    with sqlite3.connect(restored/'adaptive.db') as db:assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==0
    with pytest.raises(ValueError,match='already exists'):backup.restore(snap,restored)
    (snap/'files'/did).write_bytes(b'changed')
    with pytest.raises(ValueError,match='checksum'):backup.restore(snap,tmp_path/'bad')
    assert not (tmp_path/'bad').exists()


def test_backup_rejects_corrupt_original(tmp_path):
    data=tmp_path/'data';data.mkdir();(data/'files').mkdir();did=str(uuid.uuid4());(data/'files'/did).write_bytes(b'wrong')
    with sqlite3.connect(data/'adaptive.db') as db:
        db.executescript('CREATE TABLE documents(id TEXT PRIMARY KEY,sha256 TEXT); CREATE TABLE sessions(token TEXT);')
        db.execute('INSERT INTO documents VALUES (?,?)',(did,hashlib.sha256(b'right').hexdigest()))
    with pytest.raises(ValueError,match='checksum'):backup.backup(data,tmp_path/'backup')
    assert not (tmp_path/'backup').exists()
