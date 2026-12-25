"""Explicit download; review model licenses and pin commit hashes before running."""
import os,re
from huggingface_hub import snapshot_download
for model,rev in [(os.environ.get('EMBEDDING_MODEL','BAAI/bge-small-en-v1.5'),os.environ['EMBEDDING_REVISION']),(os.environ.get('RERANKER_MODEL','cross-encoder/ms-marco-MiniLM-L-6-v2'),os.environ['RERANKER_REVISION'])]:
    if not re.fullmatch(r'[a-f0-9]{40}',rev):raise ValueError('Use a full commit SHA for model revision')
    print(snapshot_download(model,revision=rev))
