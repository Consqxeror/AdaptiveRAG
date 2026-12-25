"""Phase 4 integration tests against isolated SQLite. PostgreSQL requires opt-in test host."""
import io,json,zipfile,sqlite3,subprocess,sys,os
from uuid import uuid4
from sqlalchemy import select,func,update
from fastapi.testclient import TestClient
from test_app import app,register,upload,wait
from backend import store as s,rag
from backend.config import ROOT


def fresh(c):return register(c,f'phase4-{uuid4().hex}@example.com')

def test_personal_workspace_and_session_security():
    with TestClient(app) as c:
        h=fresh(c); u=c.get('/api/v1/auth/me').json(); token=c.cookies.get('adaptive_session')
        with s.engine.connect() as db:
            w=s.one(db.execute(select(s.workspaces).where(s.workspaces.c.owner==u['id'])))
            record=s.one(db.execute(select(s.users).where(s.users.c.id==u['id'])))
            session=s.one(db.execute(select(s.sessions).where(s.sessions.c.owner==u['id'])))
        assert w['id']==u['id']; assert record['password'].startswith('$argon2id$')
        assert token!=session['token_hash'] and len(session['token_hash'])==64
        assert c.post('/api/v1/auth/logout',headers={**h,'Origin':'https://invalid.example'}).status_code==403
        with s.engine.begin() as db:db.execute(update(s.sessions).where(s.sessions.c.owner==u['id']).values(last_seen=s.ts()-86401))
        assert c.get('/api/v1/auth/me').status_code==401


def test_invalid_uploads_and_request_id():
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:z.writestr('unrelated.txt','not docx')
    with TestClient(app) as c:
        h=fresh(c)
        for name,data in [('bad.docx',buf.getvalue()),('binary.txt',b'hello\x00world'),('encoding.txt',b'abc\xff'),('fake.pdf',b'not a PDF')]:
            r=c.post('/api/v1/documents/upload',headers=h,files={'file':(name,data)})
            assert r.status_code==415,(name,r.text)
            assert r.headers['x-request-id']
        assert c.get('/api/v1/documents').json()==[]
        r=c.post('/api/v1/documents/upload',headers={**h,'Content-Length':str(28*1024*1024)},files={'file':('valid.txt',b'abc')})
        assert r.status_code==413


def test_version_publication_reindex_and_delete():
    with TestClient(app) as c:
        h=fresh(c); d=upload(c,h,'notes.txt',b'Project deadline is June 1.'); did=d['document_id']
        before=c.get('/api/v1/documents/'+did).json(); old=before['current_version_id']; old_chunk=before['passages'][0]['id']
        assert c.get(f'/api/v1/documents/{did}/versions/{old}/content').content==b'Project deadline is June 1.'
        jid=c.post(f'/api/v1/documents/{did}/retry',headers=h).json()['job_id']; assert wait(c,jid)['status']=='succeeded'
        after=c.get('/api/v1/documents/'+did).json(); assert after['current_version_id']!=old
        versions=c.get(f'/api/v1/documents/{did}/versions').json(); assert len(versions)==2
        with s.engine.connect() as db:
            assert db.execute(select(s.chunks.c.id).where(s.chunks.c.id==old_chunk)).scalar()==old_chunk
        result=c.post('/api/v1/chat',headers=h,json={'question':'Project deadline?','document_ids':[did]}).json(); assert wait(c,result['job_id'])['status']=='succeeded'
        msg=c.get('/api/v1/messages/'+result['message_id']).json(); assert all(x['version_id']==after['current_version_id'] for x in msg['sources'])
        assert old_chunk not in {x['id'] for x in msg['sources']}
        assert c.post('/api/v1/auth/logout',headers=h).status_code==200
        h2=fresh(c); assert c.get(f'/api/v1/documents/{did}/versions').status_code==404
        assert c.get(f'/api/v1/documents/{did}/versions/{old}/content').status_code==404


def test_durable_event_replay_and_cleanup():
    with TestClient(app) as c:
        h=fresh(c); d=upload(c,h,'notes.txt',b'Budget is fifty units.'); jid=d['job_id']; did=d['document_id']
        response=c.get('/api/v1/jobs/'+jid+'/events'); assert response.status_code==200
        blocks=[x for x in response.text.split('\n\n') if x.startswith('id:')]
        ids=[int(x.splitlines()[0][4:]) for x in blocks]; assert len(ids)>=3 and ids==sorted(set(ids))
        assert json.loads(blocks[-1].split('data: ',1)[1])['status']=='succeeded'
        replay=c.get('/api/v1/jobs/'+jid+'/events',headers={'Last-Event-ID':str(ids[-2])}).text
        assert f'id: {ids[-1]}\n' in replay and f'id: {ids[-2]}\n' not in replay
        assert c.get('/api/v1/jobs/'+jid+'/events',headers={'Last-Event-ID':'bad'}).status_code==400
        cleanup=c.delete('/api/v1/documents/'+did,headers=h).json()['cleanup_job_id']; assert wait(c,cleanup)['status']=='succeeded'
        with s.engine.connect() as db:
            assert db.execute(select(func.count()).select_from(s.versions).where(s.versions.c.document_id==did)).scalar()==0
            assert db.execute(select(func.count()).select_from(s.chunks).where(s.chunks.c.document_id==did)).scalar()==0
        assert not (s.FILES/did).exists()


def test_additive_legacy_migration(tmp_path):
    # Minimal real Phase-3-style data; new migration must keep existing IDs and text.
    db=sqlite3.connect(tmp_path/'adaptive.db')
    db.executescript('''CREATE TABLE users(id VARCHAR(36) PRIMARY KEY,email VARCHAR(254) UNIQUE NOT NULL,name VARCHAR(100) NOT NULL,password TEXT NOT NULL,created FLOAT NOT NULL);
    CREATE TABLE documents(id VARCHAR(36) PRIMARY KEY,owner VARCHAR(36) NOT NULL,name VARCHAR(255) NOT NULL,kind VARCHAR(8) NOT NULL,size INTEGER,sha256 VARCHAR(64),status VARCHAR(20) NOT NULL,error TEXT,created FLOAT,chunks INTEGER,revision TEXT);
    CREATE TABLE document_chunks(id VARCHAR(36) PRIMARY KEY,owner VARCHAR(36) NOT NULL,document_id VARCHAR(36) NOT NULL,locator VARCHAR(150),content TEXT NOT NULL,embedding JSON,ordinal INTEGER);
    INSERT INTO users VALUES('u','legacy@example.com','Legacy','hash',1);
    INSERT INTO documents VALUES('d','u','legacy.txt','txt',10,'hash','ready',NULL,1,1,'extractive');
    INSERT INTO document_chunks VALUES('c','u','d','Lines 1–1','original text',NULL,0);''');db.commit();db.close()
    env={**os.environ,'DATA_DIR':str(tmp_path),'RAG_MODE':'extractive'};env.pop('DATABASE_URL',None)
    for _ in range(2):
        result=subprocess.run([sys.executable,'-m','backend.migrations'],cwd=ROOT,env=env,capture_output=True,text=True)
        assert result.returncode==0,result.stderr
    with sqlite3.connect(tmp_path/'adaptive.db') as db:
        assert db.execute('SELECT id FROM workspaces').fetchall()==[('u',)]
        assert db.execute('SELECT current_version_id FROM documents').fetchall()==[('d',)]
        assert db.execute('SELECT id,version_id,content FROM document_chunks').fetchall()==[('c','d','original text')]
        assert db.execute('SELECT count(*) FROM document_versions').fetchone()[0]==1
        assert db.execute('SELECT version FROM schema_revisions').fetchall()==[(3,)]


def test_parser_rejects_no_text_and_checksum_mismatch():
    import pymupdf
    pdf=pymupdf.open();pdf.new_page();data=pdf.tobytes();pdf.close()
    with TestClient(app) as c:
        h=fresh(c); r=c.post('/api/v1/documents/upload',headers=h,files={'file':('blank.pdf',data)}).json()
        assert wait(c,r['job_id'])['status']=='failed'
        assert c.get('/api/v1/documents/'+r['document_id']).json()['current_version_id'] is None
        d=upload(c,h,'original.txt',b'Original contents.'); did=d['document_id']; (s.FILES/did).write_bytes(b'Changed')
        job=c.post(f'/api/v1/documents/{did}/retry',headers=h).json()['job_id']; status=wait(c,job)
        assert status['status']=='failed' and 'checksum' in status['error'].lower()
        assert c.post('/api/v1/chat',headers=h,json={'question':'Original?', 'document_ids':[did]}).status_code==409


def test_embedding_contract_with_test_double(monkeypatch):
    import numpy as np
    class Model:
        def encode(self,texts,**kwargs):
            assert kwargs['normalize_embeddings']
            self.texts=texts
            return np.ones((len(texts),384),dtype=float)/np.sqrt(384)
    model=Model();monkeypatch.setattr(rag,'embedder',lambda:model)
    assert len(rag.encode(['example passage'])[0])==384
    assert model.texts==['example passage']
    assert len(rag.encode(['example question'],True)[0])==384
    assert model.texts[0].startswith('Represent this sentence')
    import pytest
    for bad in [np.zeros((1,384)),np.ones((1,383)),np.full((1,384),np.nan)]:
        monkeypatch.setattr(model,'encode',lambda *a,**k:bad)
        with pytest.raises(rag.RagError):rag.encode(['bad vector'])


def test_body_limit_counts_chunks():
    import asyncio
    from backend.request_limits import UploadBodyLimit
    from starlette.exceptions import HTTPException
    async def run():
        parts=iter([{'type':'http.request','body':b'123','more_body':True},{'type':'http.request','body':b'456','more_body':False}]);sent=[]
        async def receive():return next(parts)
        async def send(value):sent.append(value)
        async def endpoint(scope,recv,send):
            try:
                await recv();await recv()
            except HTTPException as e:assert e.status_code==413;return
            raise AssertionError('Exceeded limit accepted')
        await UploadBodyLimit(endpoint,max_bytes=5)({'type':'http','path':'/api/v1/documents/upload','method':'POST'},receive,send)
    asyncio.run(run())
