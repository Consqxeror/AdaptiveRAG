"""Phase 3 actual API integration and source contract checks."""
from uuid import uuid4
from fastapi.testclient import TestClient
from test_app import app, register, upload, wait
from backend.config import ROOT


def test_workspace_two_sources_and_saved_history():
    with TestClient(app) as c:
        h=register(c,f'phase3-{uuid4().hex}@example.com')
        a=upload(c,h,'policy-a.txt',b'Minimum attendance is 75 percent.')['document_id']
        b=upload(c,h,'policy-b.txt',b'Minimum attendance is 80 percent.')['document_id']
        result=c.post('/api/v1/compare',headers=h,json={'question':'Minimum attendance?', 'document_ids':[a,b]} )
        assert result.status_code==202,result.text
        job=result.json();assert wait(c,job['job_id'])['status']=='succeeded'
        evidence=c.get('/api/v1/messages/'+job['message_id']+'/evidence').json()
        assert evidence['status']=='unverified' and {s['document_id'] for s in evidence['sources']}=={a,b}
        assert any('75 percent' in s['excerpt'] for s in evidence['sources'])
        assert any('80 percent' in s['excerpt'] for s in evidence['sources'])
        assert c.get('/api/v1/conversations/'+job['conversation_id']).json()['messages'][-1]['id']==job['message_id']
        assert c.get('/api/v1/config').json()['mode']=='extractive'
        assert c.get('/api/v1/evaluations/results').json()==[]
        assert c.post('/api/v1/evaluations/run',headers=h,json={'name':'Pilot','document_ids':[a,b],'questions':[{'question':'Minimum attendance?'}]}).status_code==503
        assert c.delete('/api/v1/conversations/'+job['conversation_id'],headers=h).status_code==200
        assert c.get('/api/v1/conversations/'+job['conversation_id']).status_code==404


def test_workspace_routes_and_assets():
    src=ROOT/'frontend-next/src'
    routes=(src/'app/App.tsx').read_text()
    for path in ('workspace','workspace/:conversationId','documents','documents/:documentId','evidence','evidence/:messageId','compare','evaluation','history','settings'):
        assert f'path="{path}"' in routes
    for path in ('features/chat/Chat.tsx','features/documents/Library.tsx','features/evidence/Evidence.tsx','features/comparison/Comparison.tsx','features/evaluation/Evaluation.tsx','features/settings/Settings.tsx','styles/core.css'):
        assert (src/path).is_file()
    with TestClient(app) as c:
        assert '/assets/workspace.css' in c.get('/').text
        assert '.comparison-sources' in c.get('/assets/workspace.css').text
        assert 'history-search' in c.get('/assets/app.js').text
