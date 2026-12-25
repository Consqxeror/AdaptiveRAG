import os,time,secrets,hashlib,threading,json,re,asyncio,logging
from urllib.parse import urlsplit
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
from pathlib import Path
from collections import defaultdict,deque
from fastapi import FastAPI,Request,HTTPException,UploadFile,File,Depends
from fastapi.responses import FileResponse,JSONResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,EmailStr
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError,InvalidHashError
from sqlalchemy import select,insert,update,delete,func
from sqlalchemy.exc import IntegrityError, OperationalError
from . import store as s,rag,evaluation as ev
from .ai_policy import canonical_hash

from .config import VERSION
from .file_security import validate_file, InvalidUpload
from .request_limits import UploadBodyLimit
from .cloudflare import client_ip

SETTINGS=s.SETTINGS
COOKIE='adaptive_session'; SECURE=SETTINGS.secure_cookies; ORIGIN=SETTINGS.origin; PASSWORD=PasswordHasher(); DUMMY_PASSWORD=PASSWORD.hash(secrets.token_urlsafe(32)); limiter=defaultdict(deque); limit_lock=threading.Lock(); STOP=threading.Event()
MAX_BYTES=25*1024*1024

def rate(key,n,window=60):
    now=time.monotonic()
    with limit_lock:
        if key not in limiter and len(limiter)>=10000:
            # All current windows are at most one hour; never clear active limits.
            for expired in [k for k,v in limiter.items() if not v or v[-1]<now-3600]:
                limiter.pop(expired,None)
            if len(limiter)>=10000:raise HTTPException(429,'Too many requests; try again later',headers={'Retry-After':'60'})
        q=limiter[key]
        while q and q[0]<now-window:q.popleft()
        if len(q)>=n:raise HTTPException(429,'Too many requests; try again later',headers={'Retry-After':str(max(1,int(window-(now-q[0])+1)))})
        q.append(now)
def tokenhash(t): return hashlib.sha256(t.encode()).hexdigest()
def owner(request:Request):
    token=request.cookies.get(COOKIE,'')
    if not token:raise HTTPException(401,'Sign in required')
    with s.engine.begin() as c:
        session=s.one(c.execute(select(s.sessions).where(s.sessions.c.token_hash==tokenhash(token))))
        if not session or session['expires']<s.ts() or session['last_seen']<s.ts()-86400:raise HTTPException(401,'Session expired')
        if request.method not in ('GET','HEAD','OPTIONS') and not secrets.compare_digest(request.headers.get('x-csrf-token',''),session['csrf']):raise HTTPException(403,'Invalid CSRF token')
        c.execute(update(s.sessions).where(s.sessions.c.token_hash==session['token_hash']).values(last_seen=s.ts()))
        u=s.one(c.execute(select(s.users.c.id,s.users.c.email,s.users.c.name).where(s.users.c.id==session['owner'])))
    if not u:raise HTTPException(401,'Sign in required')
    return {**u,'csrf':session['csrf']}
def owned(c,table,id,u):
    item=s.one(c.execute(select(table).where(table.c.id==id,table.c.owner==u)))
    if not item:raise HTTPException(404,'Resource not found')
    return item

def new_job(c,u,kind,payload):
    id=s.uid(); now=s.ts();c.execute(insert(s.jobs).values(id=id,owner=u,kind=kind,status='queued',payload=payload,stage='queued',progress=0,created=now,updated=now,attempt=0));return id

def safe_job(j):return {k:j[k] for k in ['id','kind','status','stage','progress','error','result','created','updated']}
def ready_scope(c,u,ids,expected=None,lock=False):
    if not ids or len(ids)>50 or len(set(ids))!=len(ids):raise HTTPException(422,'Select 1–50 unique ready documents')
    query=select(s.docs.c.id,s.docs.c.current_version_id).where(s.docs.c.owner==u,s.docs.c.id.in_(ids),s.docs.c.status=='ready').order_by(s.docs.c.id)
    if lock:query=query.with_for_update()
    valid=dict(c.execute(query).all())
    if len(valid)!=len(ids) or not all(valid.values()):raise HTTPException(409,'Selected documents are unavailable or not ready')
    if expected is not None and valid!=expected:raise HTTPException(409,'Document index changed; retry with current sources')
    return valid

def run_worker(stop):
    while not stop.is_set():
        job=None; lease=s.uid()
        try:
            with s.engine.begin() as c:
                # Jobs from a dead worker become claimable after a bounded lease timeout.
                c.execute(update(s.jobs).where(s.jobs.c.status=='running',s.jobs.c.updated<s.ts()-600,s.jobs.c.attempt<3).values(status='queued',lease=None,stage='queued'))
                for stale in s.rows(c.execute(select(s.jobs).where(s.jobs.c.status=='running',s.jobs.c.updated<s.ts()-600,s.jobs.c.attempt>=3))):
                    c.execute(update(s.jobs).where(s.jobs.c.id==stale['id']).values(status='failed',error='Worker lease expired',stage='failed',lease=None))
                    payload=stale['payload']
                    if stale['kind']=='ingest':c.execute(update(s.docs).where(s.docs.c.id==payload['document_id'],s.docs.c.status=='processing').values(status='failed',error='Worker lease expired'))
                    if stale['kind']=='chat':c.execute(update(s.messages).where(s.messages.c.id==payload['message_id'],s.messages.c.status=='pending').values(status='failed',content='Worker lease expired'))
                    if stale['kind']=='evaluate':c.execute(update(s.evaluations).where(s.evaluations.c.id==payload['evaluation_id']).values(status='failed'))
                q=select(s.jobs).where(s.jobs.c.status=='queued').order_by(s.jobs.c.created).limit(1)
                if s.POSTGRES:q=q.with_for_update(skip_locked=True)
                job=s.one(c.execute(q))
                if job:
                    result=c.execute(update(s.jobs).where(s.jobs.c.id==job['id'],s.jobs.c.status=='queued').values(status='running',lease=lease,updated=s.ts(),attempt=job['attempt']+1))
                    if result.rowcount!=1:job=None
            if not job:stop.wait(.5);continue
            execute_job(job,lease)
        except Exception as exc:
            print('Worker loop error:',type(exc).__name__,flush=True);stop.wait(1)

def execute_job(job,lease):
    jid=job['id'];u=job['owner'];p=job['payload'];kind=job['kind']; finished=threading.Event()
    def check():
        with s.engine.connect() as c:
            state=s.one(c.execute(select(s.jobs.c.status,s.jobs.c.lease).where(s.jobs.c.id==jid)))
        if not state or state['status']!='running' or state['lease']!=lease:raise rag.Cancelled()
    def progress(stage,pct):
        check()
        with s.engine.begin() as c:c.execute(update(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.lease==lease,s.jobs.c.status=='running').values(stage=stage,progress=pct,updated=s.ts()))
    def heartbeat():
        while not finished.wait(20):
            try:
                with s.engine.begin() as c:c.execute(update(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.lease==lease,s.jobs.c.status=='running').values(updated=s.ts()))
            except Exception:pass
    threading.Thread(target=heartbeat,daemon=True).start()
    try:
        if kind=='ingest':
            did=p['document_id']
            with s.engine.begin() as c:
                doc=owned(c,s.docs,did,u)
                if doc['status'] not in ('queued','processing'):raise rag.Cancelled()
                c.execute(update(s.docs).where(s.docs.c.id==did,s.docs.c.owner==u).values(status='processing',error=None))
            progress('extracting',20)
            with (s.FILES/did).open('rb') as file:
                digest=hashlib.sha256()
                for block in iter(lambda:file.read(65536),b''):digest.update(block);check()
            if digest.hexdigest()!=doc['sha256']:raise rag.RagError('Stored file checksum mismatch')
            parts=rag.ingest(s.FILES/did,doc['kind'],check);progress('indexing',85)
            with s.engine.begin() as c:
                state=s.one(c.execute(select(s.jobs).where(s.jobs.c.id==jid).with_for_update()))
                if state['status']!='running' or state['lease']!=lease:raise rag.Cancelled()
                doc=s.one(c.execute(select(s.docs).where(s.docs.c.id==did,s.docs.c.owner==u).with_for_update()))
                if not doc:raise rag.Cancelled()
                if doc['status']!='processing':raise rag.Cancelled()
                version=s.uid(); revision=rag.REV if rag.MODE=='ai' else 'extractive'
                c.execute(insert(s.versions).values(id=version,owner=u,document_id=did,sha256=doc['sha256'],revision=revision,status='ready',created=s.ts(),chunk_count=len(parts)))
                c.execute(insert(s.chunks),[{'id':s.uid(),'owner':u,'document_id':did,'version_id':version,'ordinal':i,**part} for i,part in enumerate(parts)])
                c.execute(update(s.docs).where(s.docs.c.id==did,s.docs.c.status=='processing').values(status='ready',chunks=len(parts),revision=revision,current_version_id=version))
                c.execute(update(s.jobs).where(s.jobs.c.id==jid).values(status='succeeded',stage='ready',progress=100,result={'document_id':did},updated=s.ts(),lease=None))
        elif kind=='cleanup':
            check(); (s.FILES/p['document_id']).unlink(missing_ok=True)
            with s.engine.begin() as c:c.execute(update(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.lease==lease,s.jobs.c.status=='running').values(status='succeeded',stage='final',progress=100,updated=s.ts(),lease=None))
        elif kind=='chat':
            with s.engine.connect() as c:ready_scope(c,u,p['document_ids'],p.get('versions'))
            result=rag.answer(u,p['document_ids'],p['question'],p['variant'],p.get('compare',False),progress,check,versions=p.get('versions'))
            with s.engine.begin() as c:
                state=s.one(c.execute(select(s.jobs).where(s.jobs.c.id==jid).with_for_update()))
                if state['status']!='running' or state['lease']!=lease:raise rag.Cancelled()
                ready_scope(c,u,p['document_ids'],p.get('versions'),lock=True); owned(c,s.convos,p['conversation_id'],u)
                c.execute(update(s.messages).where(s.messages.c.id==p['message_id'],s.messages.c.owner==u).values(**result))
                c.execute(update(s.jobs).where(s.jobs.c.id==jid).values(status='succeeded',stage='final',progress=100,result={'message_id':p['message_id'],'conversation_id':p['conversation_id']},updated=s.ts(),lease=None))
        elif kind=='evaluate':
            with s.engine.connect() as c:ready_scope(c,u,p['document_ids'],p.get('versions'))
            items=p['questions']; start=time.monotonic()
            with s.engine.connect() as c:
                run=owned(c,s.evaluations,p['evaluation_id'],u)
            manifest=run['manifest']; runtime=ev.runtime_manifest(rag)
            if runtime!=manifest.get('runtime') or canonical_hash(items)!=manifest.get('questions_hash'):
                raise rag.RagError('Evaluation configuration changed; start a new run')
            saved=run['results'] or {}; outcomes=saved.get('items',[]); completed={(r['question_index'],r['variant']) for r in outcomes}
            # Checkpoint after every question/variant, resume only the same frozen run.
            for index,row in enumerate(items):
                for variant in ev.VARIANTS[index%4:]+ev.VARIANTS[:index%4]:
                    if (index,variant) in completed:continue
                    check()
                    with s.engine.connect() as c:ready_scope(c,u,p['document_ids'],p.get('versions'))
                    if ev.runtime_manifest(rag)!=runtime:raise rag.RagError('Model revision changed during evaluation')
                    t=time.monotonic()
                    try:
                        out=rag.answer(u,p['document_ids'],row['question'],variant,False,lambda *a:None,check,versions=p.get('versions'))
                    except rag.Cancelled:raise
                    except Exception:out=None
                    check()
                    if ev.runtime_manifest(rag)!=runtime:raise rag.RagError('Model revision changed during evaluation')
                    outcomes.append(ev.outcome(index,row,variant,out,round((time.monotonic()-t)*1000)))
                    with s.engine.begin() as c:
                        state=s.one(c.execute(select(s.jobs).where(s.jobs.c.id==jid).with_for_update()))
                        if state['status']!='running' or state['lease']!=lease:raise rag.Cancelled()
                        ready_scope(c,u,p['document_ids'],p.get('versions'),lock=True)
                        c.execute(update(s.evaluations).where(s.evaluations.c.id==p['evaluation_id'],s.evaluations.c.owner==u).values(status='running',results={'summary':ev.summarize(outcomes),'items':outcomes,'complete':False,'elapsed_seconds':saved.get('elapsed_seconds',0)+time.monotonic()-start}))
                    progress('evaluating',int(len(outcomes)/(len(items)*4)*95))
            summary=ev.summarize(outcomes)
            with s.engine.begin() as c:
                state=s.one(c.execute(select(s.jobs).where(s.jobs.c.id==jid).with_for_update()))
                if state['status']!='running' or state['lease']!=lease:raise rag.Cancelled()
                ready_scope(c,u,p['document_ids'],p.get('versions'),lock=True);c.execute(update(s.evaluations).where(s.evaluations.c.id==p['evaluation_id'],s.evaluations.c.owner==u).values(status='completed',results={'summary':summary,'items':outcomes,'elapsed_seconds':saved.get('elapsed_seconds',0)+time.monotonic()-start,'complete':True}));c.execute(update(s.jobs).where(s.jobs.c.id==jid).values(status='succeeded',stage='final',progress=100,result={'evaluation_id':p['evaluation_id']},lease=None,updated=s.ts()))
    except rag.Cancelled:pass
    except Exception as e:
        msg=str(e)[:300] if isinstance(e,rag.RagError) else 'Processing failed. Check local service configuration and supported file format.'
        with s.engine.begin() as c:
            res=c.execute(update(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.status=='running',s.jobs.c.lease==lease).values(status='failed',stage='failed',error=msg,lease=None,updated=s.ts()))
            if res.rowcount:
                if kind=='ingest':c.execute(update(s.docs).where(s.docs.c.id==p['document_id'],s.docs.c.owner==u,s.docs.c.status=='processing').values(status='failed',error=msg))
                if kind=='chat':c.execute(update(s.messages).where(s.messages.c.id==p['message_id'],s.messages.c.owner==u).values(status='failed',content=msg))
                if kind=='evaluate':c.execute(update(s.evaluations).where(s.evaluations.c.id==p['evaluation_id'],s.evaluations.c.owner==u).values(status='failed'))
    finally:finished.set()

@asynccontextmanager
async def lifespan(app):
    s.init();stop=threading.Event();thread=None
    if SETTINGS.run_worker:thread=threading.Thread(target=run_worker,args=(stop,),daemon=True);thread.start()
    try:yield
    finally:
        stop.set()
        if thread:thread.join(timeout=2)
app=FastAPI(title='AdaptiveRAG',version=VERSION,lifespan=lifespan,docs_url=None if SECURE else '/docs',redoc_url=None,openapi_url=None if SECURE else '/openapi.json')
app.add_middleware(UploadBodyLimit)
@app.exception_handler(OperationalError)
async def database_error(request,exc):
    return JSONResponse({'detail':'Database temporarily unavailable'},503)
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    # Pydantic's default error payload can echo passwords and private questions.
    return JSONResponse({'detail':'Invalid request fields'},422)

@app.middleware('http')
async def protection(request,call_next):
    request_id=s.uid(); started=time.monotonic(); response=None
    if SECURE:
        try:
            expected_host=urlsplit(ORIGIN).netloc.lower()
            host=request.headers.get('host','').lower()
            if host!=expected_host:response=JSONResponse({'detail':'Invalid host'},400)
        except ValueError:response=JSONResponse({'detail':'Invalid host'},400)
    if response is None and request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin'); expected=ORIGIN or str(request.base_url).rstrip('/')
        if (origin and origin!=expected) or (SECURE and origin!=expected):
            response=JSONResponse({'detail':'Invalid origin'},403)
    if response is None:
        try:response=await call_next(request)
        except Exception:
            # Avoid logging request body, raw URL, credentials or exception payload.
            logging.getLogger('adaptive').error('Unhandled request failure request_id=%s',request_id)
            response=JSONResponse({'detail':'Internal service error'},500)
    response.headers['X-Request-ID']=request_id
    response.headers['X-AdaptiveRAG-Version']=VERSION
    response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY';response.headers['Referrer-Policy']='no-referrer';response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    response.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
    if request.url.path.startswith('/api/') or request.url.path=='/':
        response.headers['Cache-Control']='no-store'
        if SECURE:response.headers['Cloudflare-CDN-Cache-Control']='no-store'
    elif request.url.path.startswith('/assets/'):
        response.headers['Cache-Control']='public, max-age=0, must-revalidate'
    if SECURE:response.headers['Strict-Transport-Security']='max-age=31536000'
    route=getattr(request.scope.get('route'),'path','unmatched')
    logging.getLogger('adaptive').info(json.dumps({'event':'request','request_id':request_id,'route':route,'status':response.status_code,'duration_ms':round((time.monotonic()-started)*1000,2)}))
    return response
class Register(BaseModel):
    name:str=Field(min_length=1,max_length=100);email:EmailStr;password:str=Field(min_length=10,max_length=128)
class Login(BaseModel):
    email:EmailStr;password:str=Field(max_length=128)

def session_response(c,u,old=None):
    if old:c.execute(delete(s.sessions).where(s.sessions.c.token_hash==tokenhash(old)))
    token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32);now=s.ts();c.execute(insert(s.sessions).values(token_hash=tokenhash(token),owner=u['id'],csrf=csrf,expires=now+7*86400,last_seen=now))
    res=JSONResponse({**u,'csrf':csrf});res.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite='lax',max_age=7*86400,path='/');return res
@app.get('/api/v1/health/live')
def health():return {'status':'ok','mode':rag.MODE}
@app.get('/api/v1/health/ready')
def ready():
    try:
        with s.engine.connect() as c:c.execute(select(1))
    except Exception:return JSONResponse({'database':'unavailable','mode':rag.MODE},503)
    return {'database':'connected','mode':rag.MODE,'database_engine':'postgresql' if s.POSTGRES else 'sqlite'}
@app.post('/api/v1/auth/register')
def register(body:Register,request:Request):
    rate(('reg',client_ip(request)),10); u={'id':s.uid(),'email':str(body.email).lower(),'name':body.name.strip()}
    if not u['name']:raise HTTPException(422,'Name required')
    try:
        with s.engine.begin() as c:
            c.execute(insert(s.users).values(**u,password=PASSWORD.hash(body.password),created=s.ts()))
            c.execute(insert(s.workspaces).values(id=u['id'],owner=u['id'],name='Personal workspace',created=s.ts()))
            return session_response(c,u,request.cookies.get(COOKIE))
    except IntegrityError:raise HTTPException(409,'Unable to register with these details')
@app.post('/api/v1/auth/login')
def login(body:Login,request:Request):
    rate(('login',client_ip(request)),15);rate(('email',str(body.email).lower()),8)
    with s.engine.begin() as c:
        u=s.one(c.execute(select(s.users).where(s.users.c.email==str(body.email).lower())))
        try:valid=PASSWORD.verify(u['password'] if u else DUMMY_PASSWORD,body.password) and bool(u)
        except (VerificationError,InvalidHashError):valid=False
        if not valid:raise HTTPException(401,'Invalid email or password')
        if PASSWORD.check_needs_rehash(u['password']):c.execute(update(s.users).where(s.users.c.id==u['id']).values(password=PASSWORD.hash(body.password)))
        return session_response(c,{k:u[k] for k in ('id','name','email')},request.cookies.get(COOKIE))
@app.get('/api/v1/auth/me')
def me(u=Depends(owner)):return u
@app.post('/api/v1/auth/logout')
def logout(request:Request,u=Depends(owner)):
    with s.engine.begin() as c:c.execute(delete(s.sessions).where(s.sessions.c.token_hash==tokenhash(request.cookies[COOKIE])))
    res=JSONResponse({'ok':True});res.delete_cookie(COOKIE,path='/',secure=SECURE,httponly=True,samesite='lax');return res
@app.get('/api/v1/documents')
def list_docs(u=Depends(owner)):
    with s.engine.connect() as c:return s.rows(c.execute(select(s.docs).where(s.docs.c.owner==u['id']).order_by(s.docs.c.created.desc())))
@app.post('/api/v1/documents/upload',status_code=202)
def upload(file:UploadFile=File(...),u=Depends(owner)):
    rate(('upload',u['id']),15);name=Path((file.filename or '').replace('\\','/')).name[:255];kind=name.rsplit('.',1)[-1].lower();did=s.uid(); path=s.FILES/did
    if kind not in ('pdf','docx','txt'):raise HTTPException(415,'Choose PDF, DOCX or TXT')
    declared=(file.content_type or '').split(';',1)[0].strip().lower()
    accepted={'pdf':{'application/pdf'},'docx':{'application/vnd.openxmlformats-officedocument.wordprocessingml.document','application/zip'},'txt':{'text/plain'}}
    if declared not in {'','application/octet-stream'}|accepted[kind]:raise HTTPException(415,'File media type does not match extension')
    digest=hashlib.sha256();length=0
    try:
        with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as target:
            while True:
                block=file.file.read(65536)
                if not block:break
                length+=len(block)
                if length>MAX_BYTES:raise HTTPException(413,'Maximum file size is 25 MiB')
                digest.update(block);target.write(block)
        try:validate_file(path,kind)
        except InvalidUpload as exc:raise HTTPException(415,str(exc)) from None
        with s.engine.begin() as c:
            # Serialize quota checks for the same owner.
            if s.POSTGRES:c.execute(select(s.users.c.id).where(s.users.c.id==u['id']).with_for_update())
            else:c.execute(update(s.users).where(s.users.c.id==u['id']).values(name=s.users.c.name))
            total=c.execute(select(func.coalesce(func.sum(s.docs.c.size),0)).where(s.docs.c.owner==u['id'])).scalar_one()
            if total+length>250*1024*1024:raise HTTPException(413,'Workspace storage limit reached')
            c.execute(insert(s.docs).values(id=did,owner=u['id'],name=name,kind=kind,size=length,sha256=digest.hexdigest(),status='queued',created=s.ts(),chunks=0));jid=new_job(c,u['id'],'ingest',{'document_id':did})
        return {'document_id':did,'job_id':jid}
    except Exception:path.unlink(missing_ok=True);raise
    finally:file.file.close()
@app.get('/api/v1/documents/{did}')
def document(did:str,u=Depends(owner)):
    with s.engine.connect() as c:
        d=owned(c,s.docs,did,u['id']);d['passages']=s.rows(c.execute(select(s.chunks.c.id,s.chunks.c.locator,s.chunks.c.content).where(s.chunks.c.owner==u['id'],s.chunks.c.document_id==did,s.chunks.c.version_id==d['current_version_id']).order_by(s.chunks.c.ordinal).limit(200)));return d
@app.get('/api/v1/documents/{did}/content')
def content(did:str,u=Depends(owner)):
    with s.engine.connect() as c:d=owned(c,s.docs,did,u['id'])
    if d['status']!='ready' or not (s.FILES/did).exists():raise HTTPException(404,'File unavailable')
    return FileResponse(s.FILES/did,filename=d['name'],media_type='application/octet-stream')
@app.get('/api/v1/documents/{did}/versions')
def document_versions(did:str,u=Depends(owner)):
    with s.engine.connect() as c:
        owned(c,s.docs,did,u['id'])
        return s.rows(c.execute(select(s.versions).where(s.versions.c.document_id==did,s.versions.c.owner==u['id']).order_by(s.versions.c.created.desc())))
@app.get('/api/v1/documents/{did}/versions/{vid}/content')
def version_content(did:str,vid:str,u=Depends(owner)):
    with s.engine.connect() as c:
        d=owned(c,s.docs,did,u['id']);v=owned(c,s.versions,vid,u['id'])
        if v['document_id']!=did or v['sha256']!=d['sha256']:raise HTTPException(404,'File unavailable')
    return content(did,u)
@app.post('/api/v1/documents/{did}/retry',status_code=202)
def retry(did:str,u=Depends(owner)):
    with s.engine.begin() as c:
        d=s.one(c.execute(select(s.docs).where(s.docs.c.id==did,s.docs.c.owner==u['id']).with_for_update()))
        if not d:raise HTTPException(404,'Resource not found')
        if d['status'] not in ('failed','ready'):raise HTTPException(409,'Document cannot be retried now')
        version_count=c.execute(select(func.count()).select_from(s.versions).where(s.versions.c.document_id==did,s.versions.c.owner==u['id'])).scalar_one()
        if version_count>=10:raise HTTPException(409,'Index version limit reached; upload as a new document if needed')
        changed=c.execute(update(s.docs).where(s.docs.c.id==did,s.docs.c.owner==u['id'],s.docs.c.status.in_(['failed','ready'])).values(status='queued',error=None))
        if not changed.rowcount:raise HTTPException(409,'Document cannot be retried now')
        return {'job_id':new_job(c,u['id'],'ingest',{'document_id':did})}
@app.delete('/api/v1/documents/{did}')
def remove_doc(did:str,u=Depends(owner)):
    with s.engine.begin() as c:
        owned(c,s.docs,did,u['id']);c.execute(delete(s.docs).where(s.docs.c.id==did,s.docs.c.owner==u['id']))
        for m in s.rows(c.execute(select(s.messages).where(s.messages.c.owner==u['id']))):
            if did in (m['scope'] or []):c.execute(update(s.messages).where(s.messages.c.id==m['id']).values(content='Content removed because a source document was deleted.',sources=[],claims=[],trace=[],status='failed'))
        for j in s.rows(c.execute(select(s.jobs).where(s.jobs.c.owner==u['id']))):
            p=j['payload'];
            if p.get('document_id')==did or did in p.get('document_ids',[]):
                c.execute(delete(s.job_events).where(s.job_events.c.job_id==j['id'],s.job_events.c.owner==u['id']))
                c.execute(update(s.jobs).where(s.jobs.c.id==j['id']).values(status='cancelled',stage='cancelled',lease=None,updated=s.ts(),payload={},result=None,error=None))
        for ev in s.rows(c.execute(select(s.evaluations).where(s.evaluations.c.owner==u['id']))):
            if did in ev['manifest'].get('document_ids',[]):c.execute(delete(s.evaluations).where(s.evaluations.c.id==ev['id']))
        cleanup_id=new_job(c,u['id'],'cleanup',{'document_id':did})
    try:
        (s.FILES/did).unlink(missing_ok=True)
        with s.engine.begin() as c:c.execute(update(s.jobs).where(s.jobs.c.id==cleanup_id,s.jobs.c.status=='queued').values(status='succeeded',stage='final',progress=100,updated=s.ts()))
    except OSError:pass # durable worker owns remaining cleanup
    return {'ok':True,'cleanup_job_id':cleanup_id}
@app.get('/api/v1/conversations')
def conversations(u=Depends(owner)):
    with s.engine.connect() as c:return s.rows(c.execute(select(s.convos).where(s.convos.c.owner==u['id']).order_by(s.convos.c.updated.desc())))
@app.get('/api/v1/conversations/{cid}')
def conversation(cid:str,u=Depends(owner)):
    with s.engine.connect() as c:
        row=owned(c,s.convos,cid,u['id']);row['messages']=s.rows(c.execute(select(s.messages).where(s.messages.c.owner==u['id'],s.messages.c.conversation_id==cid).order_by(s.messages.c.created,s.messages.c.role.desc())));return row
@app.delete('/api/v1/conversations/{cid}')
def delete_convo(cid:str,u=Depends(owner)):
    with s.engine.begin() as c:
        owned(c,s.convos,cid,u['id'])
        for j in s.rows(c.execute(select(s.jobs).where(s.jobs.c.owner==u['id']))):
            if j['payload'].get('conversation_id')==cid:
                c.execute(delete(s.job_events).where(s.job_events.c.job_id==j['id'],s.job_events.c.owner==u['id']))
                c.execute(update(s.jobs).where(s.jobs.c.id==j['id']).values(status='cancelled',stage='cancelled',lease=None,updated=s.ts(),payload={},result=None,error=None))
        c.execute(delete(s.convos).where(s.convos.c.id==cid,s.convos.c.owner==u['id']))
    return {'ok':True}
class Question(BaseModel):
    question:str=Field(min_length=2,max_length=3000);document_ids:list[str]=Field(min_length=1,max_length=50);conversation_id:str|None=None;variant:str='D';compare:bool=False
@app.post('/api/v1/chat',status_code=202)
@app.post('/api/v1/compare',status_code=202)
def chat(body:Question,request:Request,u=Depends(owner)):
    rate(('chat',u['id']),12); compare=body.compare or request.url.path.endswith('/compare');q=body.question.strip();ids=body.document_ids
    if not q or body.variant not in ('A','B','C','D') or (compare and not 2<=len(ids)<=5):raise HTTPException(422,'Invalid question, mode or comparison scope')
    key=request.headers.get('idempotency-key')
    if key is not None and not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',key):raise HTTPException(400,'Invalid idempotency key')
    fingerprint=canonical_hash({'question':q,'ids':ids,'variant':body.variant,'conversation_id':body.conversation_id,'compare':compare,'endpoint':request.url.path})
    key_hash=tokenhash(key) if key else None
    with s.engine.begin() as c:
        if key_hash:
            # SQLite serializes writers; PostgreSQL serializes requests for this user.
            if not s.POSTGRES:c.exec_driver_sql('BEGIN IMMEDIATE')
            else:c.execute(select(s.users.c.id).where(s.users.c.id==u['id']).with_for_update())
            for previous in s.rows(c.execute(select(s.jobs).where(s.jobs.c.owner==u['id'],s.jobs.c.kind=='chat'))):
                payload=previous['payload'] or {}
                if payload.get('idempotency_key_hash')==key_hash:
                    if payload.get('request_hash')!=fingerprint:raise HTTPException(409,'Idempotency key was used for another request')
                    return {'job_id':previous['id'],'conversation_id':payload['conversation_id'],'message_id':payload['message_id']}
        versions=ready_scope(c,u['id'],ids);cid=body.conversation_id or s.uid();now=s.ts()
        if body.conversation_id:owned(c,s.convos,cid,u['id']);c.execute(update(s.convos).where(s.convos.c.id==cid).values(updated=now))
        else:c.execute(insert(s.convos).values(id=cid,owner=u['id'],title=q[:100],created=now,updated=now))
        mid=s.uid();c.execute(insert(s.messages),[dict(id=s.uid(),owner=u['id'],conversation_id=cid,role='user',content=q,status='complete',sources=[],claims=[],scope=ids,trace=[],created=now,variant=body.variant),dict(id=mid,owner=u['id'],conversation_id=cid,role='assistant',content='',status='pending',sources=[],claims=[],scope=ids,trace=[],created=now+.0001,variant=body.variant)])
        jid=new_job(c,u['id'],'chat',dict(question=q,document_ids=ids,conversation_id=cid,message_id=mid,variant=body.variant,compare=compare,versions=versions,idempotency_key_hash=key_hash,request_hash=fingerprint))
    return {'job_id':jid,'conversation_id':cid,'message_id':mid}
@app.get('/api/v1/messages/{mid}')
@app.get('/api/v1/messages/{mid}/evidence')
def message(mid:str,u=Depends(owner)):
    with s.engine.connect() as c:return owned(c,s.messages,mid,u['id'])
@app.get('/api/v1/jobs/{jid}')
def job(jid:str,u=Depends(owner)):
    with s.engine.connect() as c:return safe_job(owned(c,s.jobs,jid,u['id']))
@app.post('/api/v1/jobs/{jid}/cancel')
def cancel(jid:str,u=Depends(owner)):
    with s.engine.begin() as c:
        j=owned(c,s.jobs,jid,u['id'])
        if j['kind']=='cleanup':raise HTTPException(409,'Required deletion cleanup cannot be cancelled')
        res=c.execute(update(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.status.in_(['queued','running'])).values(status='cancelled',stage='cancelled',lease=None,updated=s.ts()))
        if res.rowcount:
            p=j['payload']
            if j['kind']=='chat':c.execute(update(s.messages).where(s.messages.c.id==p['message_id']).values(status='cancelled',content='Request cancelled.'))
            if j['kind']=='ingest':c.execute(update(s.docs).where(s.docs.c.id==p['document_id'],s.docs.c.status.in_(['queued','processing'])).values(status='failed',error='Cancelled; retry to index'))
            if j['kind']=='evaluate':c.execute(update(s.evaluations).where(s.evaluations.c.id==p['evaluation_id']).values(status='cancelled'))
    return {'ok':True}
@app.get('/api/v1/jobs/{jid}/events')
def events(jid:str,request:Request,u=Depends(owner)):
    with s.engine.connect() as c:owned(c,s.jobs,jid,u['id'])
    try: cursor=max(0,int(request.headers.get('last-event-id','0')))
    except ValueError:raise HTTPException(400,'Invalid event cursor') from None
    def read_events(cursor):
        with s.engine.connect() as c:
            j=s.one(c.execute(select(s.jobs).where(s.jobs.c.id==jid,s.jobs.c.owner==u['id'])))
            session=s.one(c.execute(select(s.sessions).where(s.sessions.c.owner==u['id'],s.sessions.c.csrf==u['csrf'],s.sessions.c.expires>s.ts(),s.sessions.c.last_seen>s.ts()-86400)))
            if not j or not session:return None,[]
            records=s.rows(c.execute(select(s.job_events).where(s.job_events.c.job_id==jid,s.job_events.c.owner==u['id'],s.job_events.c.sequence>cursor).order_by(s.job_events.c.sequence).limit(100)))
            return j,records
    async def stream():
        nonlocal cursor
        for _ in range(300):
            j,records=await run_in_threadpool(read_events,cursor)
            if not j:return
            for record in records:
                cursor=record['sequence'];yield f'id: {cursor}\ndata: '+json.dumps(record['payload'])+'\n\n'
            if len(records)==100:continue
            if j['status'] in ('succeeded','failed','cancelled'):
                if not records:yield 'data: '+json.dumps(safe_job(j))+'\n\n'
                return
            if not records:yield ': heartbeat\n\n'
            await asyncio.sleep(.5)
    return StreamingResponse(stream(),media_type='text/event-stream',headers={'X-Accel-Buffering':'no','Cache-Control':'no-store'})
class EvalItem(BaseModel):
    question:str=Field(min_length=2,max_length=1000);relevant_document_ids:list[str]=Field(default_factory=list,max_length=50);answerable:bool|None=None
class EvalRequest(BaseModel):
    name:str=Field(min_length=1,max_length=150);document_ids:list[str]=Field(min_length=1,max_length=50);questions:list[EvalItem]=Field(min_length=1,max_length=500)
@app.post('/api/v1/evaluations/run',status_code=202)
def evaluate(body:EvalRequest,u=Depends(owner)):
    if rag.MODE!='ai':raise HTTPException(503,'A/B/C/D evaluation requires configured AI mode')
    rate(('eval',u['id']),3,3600)
    try:runtime=ev.runtime_manifest(rag)
    except rag.RagError as exc:raise HTTPException(503,str(exc)) from None
    with s.engine.begin() as c:
        versions=ready_scope(c,u['id'],body.document_ids)
        if any(not set(x.relevant_document_ids)<=set(body.document_ids) for x in body.questions):raise HTTPException(422,'Reference documents must belong to selected scope')
        eid=s.uid();corpus=s.rows(c.execute(select(s.docs.c.id,s.docs.c.sha256,s.docs.c.revision).where(s.docs.c.owner==u['id'],s.docs.c.id.in_(body.document_ids))));items=[x.model_dump() for x in body.questions];manifest={'document_ids':body.document_ids,'corpus':corpus,'versions':versions,'questions_hash':canonical_hash(items),'generator':rag.MODEL,'embedding':rag.REV,'reranker':rag.RERANK,'reranker_revision':os.getenv('RERANKER_REVISION',''),'question_count':len(items),'runtime':runtime,'metrics':'document-level pilot metrics; not full thesis benchmark'}
        c.execute(insert(s.evaluations).values(id=eid,owner=u['id'],name=body.name,status='queued',manifest=manifest,results=None,created=s.ts()));jid=new_job(c,u['id'],'evaluate',{'evaluation_id':eid,'document_ids':body.document_ids,'questions':items,'versions':versions})
    return {'job_id':jid,'evaluation_id':eid}
@app.get('/api/v1/evaluations/results')
def evals(u=Depends(owner)):
    with s.engine.connect() as c:return s.rows(c.execute(select(s.evaluations).where(s.evaluations.c.owner==u['id']).order_by(s.evaluations.c.created.desc())))
@app.get('/api/v1/evaluations/results/{eid}')
def eval_detail(eid:str,u=Depends(owner)):
    with s.engine.connect() as c:return owned(c,s.evaluations,eid,u['id'])
@app.get('/api/v1/config')
def config(u=Depends(owner)):return {'mode':rag.MODE,'generator':rag.MODEL if rag.MODE=='ai' else None,'embedding':rag.EMBED if rag.MODE=='ai' else None,'database':'PostgreSQL + pgvector' if s.POSTGRES else 'SQLite','limits':{'file_mib':25,'documents':50,'max_retries':rag.MAX_RETRIES},'policy_version':rag.policy.POLICY_VERSION,'verification':'model-based support assessment, not independent truth verification'}
FRONT=s.ROOT/'frontend'
app.mount('/assets',StaticFiles(directory=FRONT),name='assets')
@app.get('/')
def index():return FileResponse(FRONT/'index.html')
