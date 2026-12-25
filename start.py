"""Cross-platform local launcher and non-destructive foundation check."""
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from backend.config import ROOT, VERSION, load_settings

REQUIRED = ('fastapi', 'uvicorn', 'sqlalchemy', 'pydantic', 'multipart',
            'email_validator', 'argon2', 'httpx', 'pymupdf', 'docx')
AI_REQUIRED = ('pgvector', 'psycopg', 'sentence_transformers', 'torch', 'huggingface_hub')
ASSETS = ('index.html', 'style.css', 'foundation.css', 'marketing.css', 'workspace.css', 'release.css', 'app.js', 'logo.svg')


def preflight():
    settings = load_settings()
    missing = [name for name in REQUIRED if importlib.util.find_spec(name) is None]
    if settings.rag_mode == 'ai':
        missing += [name for name in AI_REQUIRED if importlib.util.find_spec(name) is None]
    if settings.database_url.startswith('postgresql'):
        missing += [name for name in ('pgvector', 'psycopg2' if '+psycopg2' in settings.database_url or settings.database_url.startswith('postgresql://') else 'psycopg') if importlib.util.find_spec(name) is None]
    missing_assets = [name for name in ASSETS if not (ROOT / 'frontend' / name).is_file()]
    errors = []
    if sys.version_info < (3, 11): errors.append('Python 3.11 or newer required')
    if missing: errors.append('Missing packages: ' + ', '.join(sorted(set(missing))))
    if missing_assets: errors.append('Missing frontend assets: ' + ', '.join(missing_assets))
    if settings.data_dir.exists() and not settings.data_dir.is_dir(): errors.append('DATA_DIR is not a directory')
    return {'version': VERSION, 'python': sys.version.split()[0], 'mode': settings.rag_mode,
            'environment': settings.environment,
            'database': 'postgresql' if settings.database_url.startswith('postgresql') else 'sqlite',
            'status': 'failed' if errors else 'passed', 'errors': errors,
            'scope': 'configuration, import availability and asset presence only; does not test inference or database connectivity'}


def main(argv=None):
    parser = argparse.ArgumentParser(description='AdaptiveRAG local website launcher')
    parser.add_argument('--check', action='store_true', help='Validate setup without starting the server or database')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--data-dir', type=Path, help='Use a separate private data directory')
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535: parser.error('port must be 1–65535')
    if args.data_dir is not None: os.environ['DATA_DIR'] = str(args.data_dir.resolve())
    try:
        result = preflight()
    except ValueError as exc:
        print(f'Setup error: {exc}', file=sys.stderr)
        return 2
    if args.check or result['errors']:
        print(json.dumps(result, indent=2))
        return 1 if result['errors'] else 0
    if result['environment'] == 'production':
        print('Local launcher does not terminate HTTPS. Use a reviewed production proxy configuration.', file=sys.stderr)
        return 2
    os.chdir(ROOT)
    import uvicorn
    import logging
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(f'AdaptiveRAG {VERSION} · http://127.0.0.1:{args.port}/ · {result["mode"]}', flush=True)
    uvicorn.run('backend.main:app', host='127.0.0.1', port=args.port, access_log=False)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
