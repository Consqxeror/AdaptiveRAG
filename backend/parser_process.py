"""Bounded parser subprocess. OS-level network sandboxing is not provided."""
import json,sys
from pathlib import Path

def main():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(45,45))
        resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
        resource.setrlimit(resource.RLIMIT_FSIZE,(40*1024*1024,40*1024*1024))
    except ImportError:
        pass  # Windows still has parent-enforced wall-clock timeout and output caps.
    path,kind,out=sys.argv[1:]
    from .file_security import validate_file
    from .parsers import extract
    validate_file(Path(path),kind)
    parts=[]; total=0
    for loc,content in extract(Path(path),kind):
        total+=len(content)
        if total>5_000_000 or len(parts)>=10000: raise ValueError('Extracted content exceeds limits')
        parts.append([loc,content])
    Path(out).write_text(json.dumps(parts,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__': main()
