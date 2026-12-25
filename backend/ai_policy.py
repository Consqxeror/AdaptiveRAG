"""Deterministic policies around untrusted model output (not an independent truth judge)."""
import json, re, hashlib

POLICY_VERSION = 'adaptive-v2'
MAX_ATTEMPTS = 3
CONTEXT_BYTES = 6500  # conservative serialized UTF-8 cap, not a tokenizer count
CLAIM_STATES = {'supported','partial','unsupported','contradicted','uncertain'}

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def pack_evidence(question, evidence, budget=CONTEXT_BYTES):
    packed=[]
    for item in evidence:
        if len(json.dumps({'question':question,'evidence':packed+[item]},ensure_ascii=False).encode()) <= budget:
            packed.append(item)
    return packed

def next_query(question, attempt, rejected=()):
    # Do not blindly rerun identical strategies; candidate count grows at each attempt.
    if attempt==0:return question, 'initial'
    if attempt==1 and rejected:
        # Claim text is untrusted and used only as a search string, never authority.
        return (question+' '+ ' '.join(x[:140] for x in rejected)[:400]), 'claim_targeted'
    if attempt==1:return question, 'expand_candidates'
    return question, 'expanded_original_query'

def parse_draft(value):
    if not isinstance(value,dict) or type(value.get('insufficient')) is not bool or not isinstance(value.get('claims'),list) or len(value['claims'])>8:
        raise ValueError('Invalid structured draft')
    for claim in value['claims']:
        if not isinstance(claim,dict) or not isinstance(claim.get('text'),str) or not 0<len(claim['text'].strip())<=2000 or not isinstance(claim.get('evidence_ids'),list) or len(claim['evidence_ids'])>6:
            raise ValueError('Invalid claim structure')
    return value

def valid_links(ids, allowed):
    return isinstance(ids,list) and bool(ids) and all(isinstance(i,str) and i in allowed for i in ids)

def judge_result(value, allowed):
    if not isinstance(value,dict) or not isinstance(value.get('status'),str) or value['status'] not in CLAIM_STATES or not valid_links(value.get('evidence_ids'),allowed):
        return 'uncertain',[]
    return value['status'],list(dict.fromkeys(value['evidence_ids']))

def literal_numbers_supported(claim, passages):
    # Conservative guard: no novel literal numeric tokens. Does not establish entailment,
    # unit consistency, or arithmetic; deliberately may reject a correct derived number.
    pattern=r'(?<!\w)\d+(?:[.,]\d+)*(?!\w)'
    required=set(re.findall(pattern,claim)); available=set(re.findall(pattern,' '.join(passages)))
    return required<=available

def final_answer(valid, evaluated, allowed, sufficient, variant, trace):
    keys=list(dict.fromkeys(i for x in valid for i in x['evidence_ids']))
    sources=[allowed[i] for i in keys]
    body='\n\n'.join(x['text']+' '+ ' '.join(f'[{keys.index(i)+1}]' for i in x['evidence_ids']) for x in valid)
    if not sufficient:body+='\n\nLimitations: the selected evidence does not establish every requested claim.'
    status='unverified' if variant in ('A','B') else 'verified' if sufficient else 'partial'
    return {'content':body,'status':status,'sources':sources,'claims':evaluated,'trace':trace,'variant':variant}
