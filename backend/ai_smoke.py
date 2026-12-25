"""Opt-in actual model smoke. No document uploads, downloads or fallback fake inference."""
import json,time
from . import rag,evaluation,ai_policy

def main():
    manifest=evaluation.runtime_manifest(rag)
    passages=['Minimum attendance is 75 percent.','The course uses a written exam.']
    query='What is the minimum attendance?'
    vectors=rag.encode(passages); q=rag.encode([query],True)
    scores=rag.rerank_scores(query,passages)
    if len(vectors)!=2 or len(q)!=1 or len(scores)!=2:raise rag.RagError('Model shape check failed')
    evidence=[{'id':'e1','excerpt':passages[0]},{'id':'e2','excerpt':passages[1]}]
    draft=ai_policy.parse_draft(rag.ask_model('Answer using only these passages. Return atomic claims and evidence IDs.',{'question':query,'evidence':evidence},rag.CLAIM_SCHEMA,time.monotonic()+90))
    if not draft['claims'] or any(not ai_policy.valid_links(x['evidence_ids'],{'e1','e2'}) for x in draft['claims']):raise rag.RagError('Model citation contract failed')
    claim=draft['claims'][0]
    result=rag.ask_model('Assess entailment only using provided evidence. Return status and supporting IDs.',{'claim':claim['text'],'evidence':evidence},rag.VERIFY_SCHEMA,time.monotonic()+90)
    status,ids=ai_policy.judge_result(result,{'e1','e2'})
    if status!='supported' or 'e1' not in ids or '75' not in claim['text']:raise rag.RagError('Fixture support check failed')
    print(json.dumps({'status':'passed','runtime':manifest,'embedding_dimension':len(q[0]),'reranker_candidates':len(scores),'claim_status':status},indent=2))
if __name__=='__main__':main()
