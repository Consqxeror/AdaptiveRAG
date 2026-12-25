"""Document-level pilot metrics. Human-judged faithfulness/correctness are intentionally null."""
import math, statistics, platform
from pathlib import Path
from importlib import metadata
import hashlib
from .ai_policy import canonical_hash, POLICY_VERSION
VARIANTS=('A','B','C','D')
METRICS_VERSION='document-pilot-v2'

def runtime_manifest(rag):
    """Observe installed model digest, rather than assuming a mutable model tag is immutable."""
    if rag.MODE!='ai' or not rag.MODEL_REV or not rag.SETTINGS.reranker_revision:
        raise rag.RagError('AI mode requires approved embedding and reranker revisions')
    try:
        response=rag.httpx.get(rag.OLLAMA+'/api/tags',timeout=5,trust_env=False,follow_redirects=False)
        response.raise_for_status(); models=response.json()['models']
        item=next(x for x in models if x.get('name')==rag.MODEL or x.get('model')==rag.MODEL)
        digest=item['digest']
        if not isinstance(digest,str) or not digest:raise ValueError
    except (rag.httpx.HTTPError,KeyError,TypeError,ValueError,StopIteration,AttributeError) as exc:
        raise rag.RagError('Configured Ollama model is not available; install and verify it first') from exc
    versions={}
    for package in ('sentence-transformers','torch','sqlalchemy','httpx','numpy'):
        try:versions[package]=metadata.version(package)
        except metadata.PackageNotFoundError:versions[package]=None
    files=Path(__file__).parent
    code_hash=canonical_hash({name:hashlib.sha256((files/name).read_bytes()).hexdigest() for name in ('rag.py','ai_policy.py','evaluation.py')})
    return {'software':versions,'code_hash':code_hash,'generator':rag.MODEL,'generator_digest':digest,'embedding':rag.REV,'reranker':rag.RERANK,'reranker_revision':rag.SETTINGS.reranker_revision,'policy_version':POLICY_VERSION,'metrics_version':METRICS_VERSION,'temperature':0,'context_tokens':4096,'output_tokens':768,'context_byte_cap':6500,'max_attempts':3,'min_rerank_score':rag.SETTINGS.min_rerank_score,'python':platform.python_version(),'platform':platform.platform()}

def metrics(refs, ranked):
    """Unique document IDs in context order; no labels => null, not zero."""
    refs=set(refs); ranked=list(dict.fromkeys(ranked))
    if not refs:return dict(recall=None,precision=None,mrr=None,ndcg=None)
    hits=[int(x in refs) for x in ranked]
    dcg=sum(h/math.log2(i+2) for i,h in enumerate(hits))
    ideal=sum(1/math.log2(i+2) for i in range(min(len(refs),len(ranked))))
    return dict(recall=sum(hits)/len(refs),precision=sum(hits)/len(ranked) if ranked else 0.0,mrr=next((1/(i+1) for i,h in enumerate(hits) if h),0.0),ndcg=dcg/ideal if ideal else 0.0)

def outcome(index,row,variant,result,latency_ms):
    if result is None:return {'question_index':index,'question':row['question'],'variant':variant,'status':'failed','recall':None,'precision':None,'mrr':None,'ndcg':None,'latency_ms':latency_ms,'answerable':row.get('answerable'),'citation_count':0,'faithfulness':None,'correctness':None}
    trace=result['trace']; sources=result['sources'];
    # Report union across attempts as recovery coverage, not single-pass Recall@k.
    ranked=list(dict.fromkeys(d for attempt in trace for d in attempt.get('context_document_ids',[])))
    # Rank metrics use the last packed context only (not union of several attempts).
    last=trace[-1].get('context_document_ids',[]) if trace else []
    values=metrics(row.get('relevant_document_ids',[]),last)
    return {'question_index':index,'question':row['question'],'variant':variant,'status':result['status'],**values,'recovery_document_recall':metrics(row.get('relevant_document_ids',[]),ranked)['recall'],'latency_ms':latency_ms,'answerable':row.get('answerable'),'citation_count':len(sources),'answer':result['content'],'sources':sources,'claims':result['claims'],'trace':trace,'faithfulness':None,'correctness':None}

def summarize(outcomes):
    summary=[]
    for v in VARIANTS:
        vals=[r for r in outcomes if r['variant']==v]
        def mean(key):
            values=[r[key] for r in vals if r.get(key) is not None];return (statistics.mean(values) if values else None,len(values))
        rec,n=mean('recall'); lat=sorted(r['latency_ms'] for r in vals)
        labeled=[r for r in vals if r.get('answerable') is not None]; ab=[r for r in labeled if r['status']=='abstained']; un=[r for r in labeled if r['answerable'] is False]; ans=[r for r in labeled if r['answerable'] is True]; correct=sum(r['answerable'] is False for r in ab)
        summary.append({'variant':v,'n':len(vals),'document_recall':rec,'recall_n':n,'document_precision':mean('precision')[0],'document_mrr':mean('mrr')[0],'document_ndcg':mean('ndcg')[0],'recovery_document_recall':mean('recovery_document_recall')[0],'p50_ms':statistics.median(lat) if lat else None,'p95_ms':lat[math.ceil(.95*len(lat))-1] if lat else None,'failures':sum(r['status']=='failed' for r in vals),'labeled_n':len(labeled),'abstention_precision':correct/len(ab) if ab else None,'abstention_precision_n':len(ab),'abstention_recall':correct/len(un) if un else None,'abstention_recall_n':len(un),'answerable_coverage':sum(r['status'] in ('verified','partial','unverified') for r in ans)/len(ans) if ans else None,'answerable_n':len(ans),'partial_count':sum(r['status']=='partial' for r in vals),'faithfulness':None,'correctness':None})
    return summary
