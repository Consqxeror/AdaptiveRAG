"""Real loopback HTTP smoke test and small local timing probe. No models or user data."""
import json, os, socket, subprocess, sys, tempfile, time, platform
from pathlib import Path
from statistics import median
from uuid import uuid4
import httpx

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.backup import backup,restore


def wait_ready(client):
    for _ in range(100):
        try:
            if client.get('/api/v1/health/ready').status_code==200:return
        except httpx.RequestError:pass
        time.sleep(.1)
    raise RuntimeError('Local server not ready')


def stop(proc):
    proc.terminate()
    try:proc.wait(timeout=8)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()


def launch(data,port):
    env={**os.environ,'DATA_DIR':str(data),'APP_ENV':'development','APP_ORIGIN':f'http://127.0.0.1:{port}','RAG_MODE':'extractive','RUN_WORKER':'1'}
    env.pop('DATABASE_URL',None)
    return subprocess.Popen([sys.executable,str(ROOT/'start.py'),'--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def run(browser=False):
    with tempfile.TemporaryDirectory(prefix='adaptive-release-') as temp:
        base=Path(temp);data=base/'data'
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        proc=launch(data,port);result={'runtime':'SQLite / extractive; no AI inference','platform':platform.platform(),'python':sys.version.split()[0],'browser':'not requested'}
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=5,trust_env=False) as c:
                wait_ready(c)
                for path in ['/', '/assets/logo.svg','/assets/style.css','/assets/foundation.css','/assets/marketing.css','/assets/workspace.css','/assets/release.css','/assets/app.js']:
                    assert c.get(path).status_code==200,path
                timings=[]
                for _ in range(40):
                    t=time.perf_counter();assert c.get('/api/v1/health/ready').status_code==200;timings.append((time.perf_counter()-t)*1000)
                result['readiness_probe']={'n':40,'p50_ms':round(median(timings),2),'p95_ms':round(sorted(timings)[37],2),'method':'sequential warm HTTP requests, no concurrent load'}
                email=f'release-{uuid4().hex}@example.com';password='TestOnlyPassword!42'
                auth=c.post('/api/v1/auth/register',json={'name':'Release test','email':email,'password':password});assert auth.status_code==200,auth.text
                headers={'X-CSRF-Token':auth.json()['csrf']}
                t=time.perf_counter();up=c.post('/api/v1/documents/upload',headers=headers,files={'file':('policy.txt',b'Minimum attendance is 75 percent.','text/plain')});assert up.status_code==202,up.text;doc=up.json()
                def wait(job):
                    for _ in range(150):
                        j=c.get('/api/v1/jobs/'+job).json()
                        if j['status'] in ('succeeded','failed','cancelled'):assert j['status']=='succeeded',j;return
                        time.sleep(.1)
                    raise RuntimeError('Job timeout')
                wait(doc['job_id']);result['one_txt_ingest_ms']=round((time.perf_counter()-t)*1000,2)
                t=time.perf_counter();q=c.post('/api/v1/chat',headers=headers,json={'question':'Minimum attendance?','document_ids':[doc['document_id']]});assert q.status_code==202,q.text;message=q.json();wait(message['job_id']);answer=c.get('/api/v1/messages/'+message['message_id']).json();assert any('75 percent' in x['excerpt'] for x in answer['sources']);result['one_evidence_query_ms']=round((time.perf_counter()-t)*1000,2)
                if browser:
                    try:
                        from playwright.sync_api import sync_playwright
                        with sync_playwright() as p:
                            b=p.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
                            page=b.new_page(viewport={'width':1440,'height':900});page.goto(f'http://127.0.0.1:{port}/',timeout=10000)
                            page.get_by_role('heading',name='Intelligence grounded in evidence.').wait_for(timeout=5000)
                            for width in (320,375,768,1440):
                                page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
                            b.close();result['browser']='landing rendered; reflow checked at 320/375/768/1440px (not complete E2E)'
                    except Exception as exc:result['browser']='not verified: '+str(exc).splitlines()[0][:240]
        finally:stop(proc)
        snap=base/'snapshot';restored=base/'restored';backup(data,snap);restore(snap,restored)
        proc=launch(restored,port)
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=5,trust_env=False) as c:
                wait_ready(c);assert c.get('/api/v1/auth/me').status_code==401
                assert c.post('/api/v1/auth/login',json={'email':email,'password':password}).status_code==200
                assert c.get('/api/v1/documents/'+doc['document_id']+'/content').content==b'Minimum attendance is 75 percent.'
                assert any('75 percent' in x['excerpt'] for x in c.get('/api/v1/messages/'+message['message_id']).json()['sources'])
            result['restore']='fresh isolated server; login, original bytes, saved citations passed'
        finally:stop(proc)
        result['smoke']='passed';return result

if __name__=='__main__':print(json.dumps(run('--browser' in sys.argv),indent=2))
