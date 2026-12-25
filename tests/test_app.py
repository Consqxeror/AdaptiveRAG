import os,tempfile,time
from pathlib import Path
os.environ['DATA_DIR']=tempfile.mkdtemp(prefix='adaptive-test-')
os.environ['RAG_MODE']='extractive'
os.environ.pop('DATABASE_URL',None)
from fastapi.testclient import TestClient
from backend.main import app
from backend.rag import rrf,split_text,score_lex

def wait(c,jid):
    for _ in range(100):
        j=c.get('/api/v1/jobs/'+jid).json()
        if j['status'] in ('succeeded','failed','cancelled'):return j
        time.sleep(.1)
    raise AssertionError('job timeout')
def register(c,email):
    r=c.post('/api/v1/auth/register',json={'name':'Test user','email':email,'password':'TestPassword!123'})
    assert r.status_code==200,r.text
    return {'X-CSRF-Token':r.json()['csrf']}
def upload(c,h,name,data):
    r=c.post('/api/v1/documents/upload',files={'file':(name,data,'application/octet-stream')},headers=h);assert r.status_code==202,r.text
    info=r.json(); assert wait(c,info['job_id'])['status']=='succeeded';return info

def test_algorithms():
    assert rrf([['x','y'],['y','z']])[0]=='y'
    assert score_lex('attendance requirement','Attendance is 75 percent')>0
    assert score_lex('quantum physics','Attendance is 75 percent')==0
    assert len(split_text('word '*400))>=3

def test_local_workflow():
    with TestClient(app) as c:
        assert c.get('/').status_code==200
        assert c.get('/api/v1/documents').status_code==401
        h=register(c,'alpha@example.com')
        assert c.post('/api/v1/documents/upload',files={'file':('test.txt',b'abc')}).status_code==403
        assert c.post('/api/v1/documents/upload',files={'file':('test.exe',b'abc')},headers=h).status_code==415
        d=upload(c,h,'policy.txt',b'Minimum attendance is 75 percent.'); did=d['document_id']
        assert c.get('/api/v1/documents/'+did).json()['passages'][0]['locator']=='Lines 1–1'
        r=c.post('/api/v1/chat',json={'question':'Minimum attendance?', 'document_ids':[did]},headers=h); assert r.status_code==202,r.text
        req=r.json(); assert wait(c,req['job_id'])['status']=='succeeded'
        m=c.get('/api/v1/messages/'+req['message_id']).json();assert m['status']=='unverified' and '75 percent' in m['sources'][0]['excerpt']
        assert c.get('/api/v1/jobs/'+req['job_id']+'/events').status_code==200
        r=c.post('/api/v1/chat',json={'question':'Quantum physics?', 'document_ids':[did]},headers=h).json();assert wait(c,r['job_id'])['status']=='succeeded';assert c.get('/api/v1/messages/'+r['message_id']).json()['status']=='abstained'
        assert c.get('/api/v1/conversations/'+req['conversation_id']).status_code==200
        # Switch accounts; no second worker lifespan required.
        assert c.post('/api/v1/auth/logout',headers=h).status_code==200
        hb=register(c,'beta@example.com')
        for path in ('/documents/'+did,'/documents/'+did+'/content','/jobs/'+d['job_id'],'/messages/'+req['message_id'],'/conversations/'+req['conversation_id']):assert c.get('/api/v1'+path).status_code==404
        assert c.post('/api/v1/chat',json={'question':'Attendance?', 'document_ids':[did]},headers=hb).status_code==409
        assert c.post('/api/v1/auth/logout',headers=hb).status_code==200
        r=c.post('/api/v1/auth/login',json={'email':'alpha@example.com','password':'TestPassword!123'});h={'X-CSRF-Token':r.json()['csrf']}
        assert c.delete('/api/v1/documents/'+did,headers=h).status_code==200
        assert c.get('/api/v1/documents/'+did).status_code==404
        assert c.get('/api/v1/messages/'+req['message_id']).json()['sources']==[]
        assert c.post('/api/v1/auth/logout',headers=h).status_code==200
        assert c.get('/api/v1/auth/me').status_code==401

def test_pdf_and_docx():
    import io,pymupdf
    from docx import Document
    pdf=pymupdf.open();page=pdf.new_page();page.insert_text((50,50),'Project budget is 100 units.');pdfdata=pdf.tobytes();pdf.close()
    word=Document();word.add_paragraph('The project deadline is June 1.');buf=io.BytesIO();word.save(buf)
    with TestClient(app) as c:
        h=register(c,'files@example.com')
        a=upload(c,h,'sample.pdf',pdfdata);b=upload(c,h,'sample.docx',buf.getvalue())
        assert c.get('/api/v1/documents/'+a['document_id']).json()['passages'][0]['locator']=='Page 1'
        assert c.get('/api/v1/documents/'+b['document_id']).json()['passages'][0]['locator']=='Paragraph 1'
        r=c.post('/api/v1/compare',json={'question':'Project budget and deadline','document_ids':[a['document_id'],b['document_id']]},headers=h).json()
        assert wait(c,r['job_id'])['status']=='succeeded'
        assert len({x['document_id'] for x in c.get('/api/v1/messages/'+r['message_id']).json()['sources']})==2
