"""Explicit opt-in smoke test; creates then deletes synthetic records in a disposable DB.
Run only against a dedicated empty PostgreSQL instance, never production.
"""
import os,time,uuid
from fastapi.testclient import TestClient
from sqlalchemy import text,delete
from . import store as s
from .main import app

def main():
    if not s.POSTGRES or os.getenv('ALLOW_POSTGRES_SMOKE')!='1' or s.SETTINGS.rag_mode!='extractive':
        raise SystemExit('Requires disposable PostgreSQL, RAG_MODE=extractive and ALLOW_POSTGRES_SMOKE=1')
    created=None; did=None
    with TestClient(app) as c:
        try:
            with s.engine.connect() as db:
                assert db.execute(text("SELECT 1 FROM pg_extension WHERE extname='vector'")).scalar()==1
                assert db.execute(text("SELECT (array_fill(1.0::real, ARRAY[384]))::vector <=> (array_fill(1.0::real, ARRAY[384]))::vector")).scalar()<1e-6
            r=c.post('/api/v1/auth/register',json={'name':'Synthetic smoke','email':f'{uuid.uuid4().hex}@example.com','password':uuid.uuid4().hex})
            r.raise_for_status(); created=r.json()['id'];h={'X-CSRF-Token':r.json()['csrf']}
            r=c.post('/api/v1/documents/upload',headers=h,files={'file':('smoke.txt',b'Budget is 100 units.')});r.raise_for_status(); did=r.json()['document_id']; jid=r.json()['job_id']
            for _ in range(120):
                j=c.get('/api/v1/jobs/'+jid).json()
                if j['status'] in ('succeeded','failed','cancelled'):break
                time.sleep(.5)
            assert j['status']=='succeeded',j['status']
            assert c.get('/api/v1/documents/'+did).json()['current_version_id']
            assert 'id:' in c.get('/api/v1/jobs/'+jid+'/events').text
            c.delete('/api/v1/documents/'+did,headers=h).raise_for_status()
            print('PostgreSQL + pgvector + migration + ingestion + event replay smoke passed')
        finally:
            if created:
                with s.engine.begin() as db: db.execute(delete(s.users).where(s.users.c.id==created))
            if did:(s.FILES/did).unlink(missing_ok=True)
if __name__=='__main__':main()
