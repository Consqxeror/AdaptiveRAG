"""Explicit real-model smoke check, never downloads model assets."""
import json
from . import rag

def main():
    if rag.MODE!='ai':raise SystemExit('Set RAG_MODE=ai and approved EMBEDDING_REVISION; install assets explicitly first')
    texts=['Minimum attendance is 75 percent.', 'The course assessment uses a written exam.']
    vectors=rag.encode(texts);query=rag.encode(['Minimum attendance requirement'],True)
    assert len(vectors)==2 and len(query)==1 and all(len(v)==384 for v in vectors+query)
    print(json.dumps({'status':'passed','embedding_revision':rag.REV,'dimension':384,'documents':len(vectors),'query_vectors':len(query)},indent=2))
if __name__=='__main__':main()
