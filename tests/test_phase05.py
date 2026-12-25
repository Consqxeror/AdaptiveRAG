"""Actual orchestration tests with explicitly substituted model outputs. No model inference claimed."""
import time
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update,select
from test_app import app,register,upload,wait
from backend import rag,ai_policy as policy,evaluation as ev,store as s
from backend.main import limiter,limit_lock

@pytest.fixture(autouse=True)
def isolated_rate_window():
    # Test clients share one IP; reset only the test process window between tests.
    with limit_lock:limiter.clear()
    yield
    with limit_lock:limiter.clear()

E={'id':'e1','document_id':'d1','version_id':'v1','title':'Policy.txt','locator':'Lines 1–1','excerpt':'Minimum attendance is 75 percent.'}

def simulated(monkeypatch,evidence=None):
    monkeypatch.setattr(rag,'MODE','ai')
    monkeypatch.setattr(rag,'retrieve',lambda *args,**kwargs: [E] if evidence is None else evidence)

def draft(text='Minimum attendance is 75 percent.',ids=None,insufficient=False):
    return {'claims':[{'text':text,'evidence_ids':ids or ['e1']}], 'insufficient':insufficient}

def judge(status='supported',ids=None):return {'status':status,'evidence_ids':ids or ['e1']}

def test_baseline_no_verifier(monkeypatch):
    simulated(monkeypatch); calls=[]
    def model(*args):calls.append(args[2]);return draft()
    monkeypatch.setattr(rag,'ask_model',model)
    result=rag.answer('owner',['d1'],'Minimum attendance?',variant='A')
    assert result['status']=='unverified' and len(calls)==1 and '[1]' in result['content'] and result['sources']==[E]

def test_supported_claim(monkeypatch):
    simulated(monkeypatch); calls=[]
    def model(system,payload,schema,deadline):
        calls.append(schema)
        return draft() if schema is rag.CLAIM_SCHEMA else judge()
    monkeypatch.setattr(rag,'ask_model',model)
    result=rag.answer('owner',['d1'],'Minimum attendance?')
    assert result['status']=='verified' and result['claims'][0]['status']=='supported' and len(calls)==2
    assert result['trace'][0]['context_document_ids']==['d1']

@pytest.mark.parametrize('text,ids',[('Minimum attendance is 75 percent.',['missing']),('Minimum attendance is 90 percent.',['e1']),('Minimum attendance is 75 percent. [999]',['e1'])])
def test_invalid_claims_never_publish(monkeypatch,text,ids):
    simulated(monkeypatch)
    monkeypatch.setattr(rag,'ask_model',lambda a,b,schema,d:draft(text,ids) if schema is rag.CLAIM_SCHEMA else judge())
    result=rag.answer('owner',['d1'],'Minimum attendance?')
    assert result['status']=='abstained' and not result['sources'] and len(result['trace'])==3
    assert '90 percent' not in result['content'] and '[999]' not in result['content']

def test_retry_targeted_then_recovers(monkeypatch):
    simulated(monkeypatch); seen=[]
    def model(a,b,schema,d):
        if schema is rag.CLAIM_SCHEMA:
            seen.append(b);return draft('Minimum attendance is 90 percent.' if len(seen)==1 else 'Minimum attendance is 75 percent.')
        return judge()
    monkeypatch.setattr(rag,'ask_model',model)
    result=rag.answer('owner',['d1'],'Minimum attendance?')
    assert result['status']=='verified' and len(result['trace'])==2
    assert result['trace'][1]['recovery_reason']=='claim_targeted'
    assert '90 percent' not in result['content']

def test_partial_survives_empty_later_retries(monkeypatch):
    simulated(monkeypatch)
    monkeypatch.setattr(rag,'retrieve',lambda owner,ids,q,variant,limit,attempt,*args,**kwargs: [E] if attempt==0 else [])
    monkeypatch.setattr(rag,'ask_model',lambda a,b,schema,d:draft(insufficient=True) if schema is rag.CLAIM_SCHEMA else judge())
    result=rag.answer('owner',['d1'],'Minimum attendance?')
    assert result['status']=='partial' and '75 percent' in result['content'] and 'Limitations' in result['content']

def test_empty_evidence_and_cancellation(monkeypatch):
    simulated(monkeypatch,[])
    monkeypatch.setattr(rag,'ask_model',lambda *a:pytest.fail('Should not call model without evidence'))
    assert rag.answer('owner',['d1'],'Missing question?')['status']=='abstained'
    def cancelled():raise rag.Cancelled()
    with pytest.raises(rag.Cancelled):rag.answer('owner',['d1'],'Missing question?',check=cancelled)

def test_malformed_draft_and_model_failure(monkeypatch):
    simulated(monkeypatch)
    monkeypatch.setattr(rag,'ask_model',lambda *a:{'claims':[]})
    with pytest.raises(rag.RagError,match='Invalid structured'):rag.answer('owner',['d1'],'Minimum attendance?')
    def outage(*a):raise rag.RagError('Local generator unavailable')
    monkeypatch.setattr(rag,'ask_model',outage)
    with pytest.raises(rag.RagError,match='unavailable'):rag.answer('owner',['d1'],'Minimum attendance?')

def test_conflicting_evidence_visible_to_judge(monkeypatch):
    other={**E,'id':'e2','document_id':'d2','excerpt':'Minimum attendance is 80 percent.'}
    simulated(monkeypatch,[E,other])
    def model(a,b,schema,d):
        if schema is rag.CLAIM_SCHEMA:return draft()
        assert {x['id'] for x in b['evidence']}=={'e1','e2'}
        return judge('contradicted')
    monkeypatch.setattr(rag,'ask_model',model)
    assert rag.answer('owner',['d1','d2'],'Compare minimum attendance?',compare=True)['status']=='abstained'

def test_real_scoped_sqlite_vector_retrieval_with_fixture_vectors(monkeypatch):
    with TestClient(app) as c:
        h=register(c,f'p5-{uuid4().hex}@example.com');u=c.get('/api/v1/auth/me').json()['id']
        did=upload(c,h,'policy.txt',b'Minimum attendance is 75 percent.')['document_id']
        version=c.get('/api/v1/documents/'+did).json()['current_version_id']
        # test-only stored unit vectors, never generated by the runtime
        vec=[1.0]+[0.0]*383
        with s.engine.begin() as db:
            db.execute(update(s.docs).where(s.docs.c.id==did).values(revision=rag.REV))
            db.execute(update(s.chunks).where(s.chunks.c.document_id==did).values(embedding=vec))
        monkeypatch.setattr(rag,'MODE','ai');monkeypatch.setattr(rag,'encode',lambda *a:[[1.0]+[0.0]*383]);monkeypatch.setattr(rag,'rerank_scores',lambda q,p:[1.0]*len(p))
        assert rag.retrieve(u,[did],'attendance',variant='A',versions={did:version})[0]['document_id']==did
        assert rag.retrieve(u,[did],'attendance',variant='B',versions={did:version})[0]['document_id']==did
        with pytest.raises(rag.RagError):rag.retrieve('other-owner',[did],'attendance',variant='A')
        with pytest.raises(rag.RagError):rag.retrieve(u,[did],'attendance',variant='A',versions={did:'wrong'})

def test_evaluation_metrics_and_missing_labels():
    assert ev.metrics([],['a'])['recall'] is None
    m=ev.metrics(['a','b'],['z','a','a']);assert m['recall']==.5 and m['precision']==.5 and m['mrr']==.5
    rows=[{'variant':'A','status':'abstained','answerable':False,'latency_ms':10,'recall':None},{'variant':'A','status':'abstained','answerable':None,'latency_ms':20,'recall':None},{'variant':'A','status':'failed','answerable':True,'latency_ms':30,'recall':None}]
    a,b,*_=ev.summarize(rows);assert a['abstention_precision']==1 and a['abstention_precision_n']==1 and a['answerable_coverage']==0 and a['failures']==1
    assert a['faithfulness'] is None and b['p95_ms'] is None and a['p95_ms']==30

def test_idempotent_request_api():
    with TestClient(app) as c:
        h=register(c,f'p5-{uuid4().hex}@example.com');did=upload(c,h,'policy.txt',b'Minimum attendance is 75 percent.')['document_id']
        headers={**h,'Idempotency-Key':'unique-test-key'};body={'question':'Minimum attendance?','document_ids':[did]}
        first=c.post('/api/v1/chat',json=body,headers=headers);assert first.status_code==202,first.text
        second=c.post('/api/v1/chat',json=body,headers=headers);assert second.status_code==202 and first.json()==second.json()
        assert c.post('/api/v1/chat',json={**body,'question':'Different question?'},headers=headers).status_code==409
        assert wait(c,first.json()['job_id'])['status']=='succeeded'
        assert len(c.get('/api/v1/conversations/'+first.json()['conversation_id']).json()['messages'])==2

def test_evaluation_worker_checkpoint_with_model_doubles(monkeypatch):
    with TestClient(app) as c:
        h=register(c,f'p5-{uuid4().hex}@example.com');did=upload(c,h,'policy.txt',b'Minimum attendance is 75 percent.')['document_id']
        monkeypatch.setattr(rag,'MODE','ai');monkeypatch.setattr(ev,'runtime_manifest',lambda r:{'generator_digest':'test-double-only'})
        def answer(owner,ids,question,variant,*args,**kwargs):
            return {'status':'verified' if variant in 'CD' else 'unverified','content':'Synthetic test fixture only','sources':[],'claims':[],'trace':[{'context_document_ids':ids}]}
        monkeypatch.setattr(rag,'answer',answer)
        r=c.post('/api/v1/evaluations/run',headers=h,json={'name':'Test-only simulated pilot','document_ids':[did],'questions':[{'question':'Attendance?','relevant_document_ids':[did],'answerable':True}]});assert r.status_code==202,r.text
        assert wait(c,r.json()['job_id'])['status']=='succeeded'
        run=c.get('/api/v1/evaluations/results/'+r.json()['evaluation_id']).json();assert run['results']['complete'] is True and len(run['results']['items'])==4
        assert all(x['document_recall']==1 and x['faithfulness'] is None for x in run['results']['summary'])
        assert run['manifest']['runtime']['generator_digest']=='test-double-only'


def test_configured_experimental_gate_blocks_weak_scores(monkeypatch):
    from dataclasses import replace
    simulated(monkeypatch,[{**E,'rank_score':-2.0}])
    monkeypatch.setattr(rag,'SETTINGS',replace(rag.SETTINGS,min_rerank_score=0.0))
    monkeypatch.setattr(rag,'ask_model',lambda *a:pytest.fail('Below gate: do not generate'))
    result=rag.answer('owner',['d1'],'Minimum attendance?')
    assert result['status']=='abstained' and len(result['trace'])==3
    assert all(x['gate']=='below_configured_threshold' for x in result['trace'])


def test_invalid_gate_config():
    from backend.config import load_settings
    for value in ('nan','inf','unknown'):
        with pytest.raises(ValueError,match='RAG_MIN_RERANK_SCORE'):load_settings({'RAG_MIN_RERANK_SCORE':value})
    assert load_settings({'RAG_MIN_RERANK_SCORE':'-1.5'}).min_rerank_score==-1.5
