"""Single validated environment contract for the application foundation."""
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit
import os
import math

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.6.0'

@dataclass(frozen=True)
class Settings:
    environment: str
    origin: str
    data_dir: Path
    database_url: str
    rag_mode: str
    run_worker: bool
    generator_model: str
    embedding_model: str
    reranker_model: str
    ollama_base_url: str
    embedding_revision: str
    reranker_revision: str
    min_rerank_score: float | None
    managed_schema: str = ""

    @property
    def secure_cookies(self) -> bool:
        return self.environment == 'production'


def _origin(value: str, name: str, *, require_https: bool = False) -> str:
    try:
        parsed = urlsplit(value)
        port = parsed.port  # validate explicit port
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname
            or parsed.username or parsed.password or parsed.path not in ('', '/')
            or parsed.query or parsed.fragment or any(c.isspace() for c in value)
            or (port is not None and port == 0)
            or (require_https and parsed.scheme != 'https')):
            raise ValueError
    except ValueError:
        raise ValueError(f'{name} must be a valid {"HTTPS" if require_https else "HTTP(S)"} origin without a path or credentials') from None
    return value.rstrip('/')


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    environment = env.get('APP_ENV', 'development')
    if environment not in ('development', 'test', 'production'):
        raise ValueError('APP_ENV must be development, test or production')
    mode = env.get('RAG_MODE', 'extractive')
    if mode not in ('extractive', 'ai'):
        raise ValueError('RAG_MODE must be extractive or ai')
    worker = env.get('RUN_WORKER', '1')
    if worker not in ('0', '1'):
        raise ValueError('RUN_WORKER must be 0 or 1')
    origin = env.get('APP_ORIGIN', '').strip()
    if environment == 'production' and not origin:
        raise ValueError('APP_ORIGIN is required in production')
    if origin:
        origin = _origin(origin, 'APP_ORIGIN', require_https=environment == 'production')
    raw_data = Path(env.get('DATA_DIR') or ROOT / 'data').expanduser()
    data = (ROOT / raw_data).resolve() if not raw_data.is_absolute() else raw_data.resolve()
    if data == ROOT or data.is_relative_to(ROOT / 'frontend') or data.is_relative_to(ROOT / 'frontend-next') or data.is_relative_to(ROOT / 'backend'):
        raise ValueError('DATA_DIR must be separate from frontend and backend source')
    database = env.get('DATABASE_URL') or f'sqlite:///{data / "adaptive.db"}'
    if not database.startswith(('sqlite:///', 'postgresql://', 'postgresql+psycopg://', 'postgresql+psycopg2://')):
        raise ValueError('DATABASE_URL must use a supported SQLite or PostgreSQL driver')
    managed_schema = env.get("DB_MANAGED_SCHEMA", "").strip()
    if managed_schema not in ("", "adaptiverag"):
        raise ValueError("DB_MANAGED_SCHEMA must be empty or adaptiverag")
    if managed_schema:
        from sqlalchemy.engine import make_url
        url = make_url(database)
        if url.drivername != "postgresql+psycopg" or url.query.get("sslmode") != "verify-full":
            raise ValueError("Managed database requires psycopg PostgreSQL with sslmode=verify-full")
        if not url.username or not url.password or url.username.split(".")[0] != "adaptiverag_app":
            raise ValueError("Managed database requires dedicated adaptiverag_app login credentials")
    threshold_raw=env.get('RAG_MIN_RERANK_SCORE','').strip()
    try:
        threshold=float(threshold_raw) if threshold_raw else None
        if threshold is not None and not math.isfinite(threshold):raise ValueError
    except ValueError:
        raise ValueError('RAG_MIN_RERANK_SCORE must be finite or empty') from None
    return Settings(environment, origin, data, database, mode, worker == '1',
                    env.get('GENERATOR_MODEL', 'llama3.1:8b'),
                    env.get('EMBEDDING_MODEL', 'BAAI/bge-small-en-v1.5'),
                    env.get('RERANKER_MODEL', 'cross-encoder/ms-marco-MiniLM-L-6-v2'),
                    _origin(env.get('OLLAMA_BASE_URL', 'http://127.0.0.1:11434'), 'OLLAMA_BASE_URL'),
                    env.get('EMBEDDING_REVISION', ''), env.get('RERANKER_REVISION', ''), threshold, managed_schema)
