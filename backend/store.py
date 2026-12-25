"""Database schema and transaction helpers. SQLite local demo; PostgreSQL + pgvector AI profile."""
import os, json, uuid, time
from pathlib import Path
from sqlalchemy import (create_engine, MetaData, Table, Column, String, Text, Float, Integer, JSON, ForeignKey, Index, select, text, event)
from sqlalchemy.engine import make_url

from .config import ROOT, load_settings

SETTINGS = load_settings()
DATA = SETTINGS.data_dir
DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
FILES = DATA/'files'; FILES.mkdir(exist_ok=True)
try: FILES.chmod(0o700)
except OSError: pass
URL = SETTINGS.database_url
POSTGRES = make_url(URL).get_backend_name() == 'postgresql'
engine = create_engine(URL, pool_pre_ping=True, connect_args={'check_same_thread':False,'timeout':30} if not POSTGRES else {})
if SETTINGS.managed_schema:
    @event.listens_for(engine, "connect")
    def managed_search_path(conn, record):
        # Session pooler or direct connection only; do not use transaction pooling.
        previous = conn.autocommit
        try:
            conn.autocommit = True
            with conn.cursor() as cursor:
                cursor.execute("SET search_path TO adaptiverag, extensions, pg_catalog")
        finally:
            conn.autocommit = previous
if not POSTGRES:
    @event.listens_for(engine,'connect')
    def sqlite_config(conn, record):
        conn.execute('PRAGMA foreign_keys=ON'); conn.execute('PRAGMA journal_mode=WAL'); conn.execute('PRAGMA busy_timeout=30000')
metadata = MetaData()
def idcol(): return Column('id',String(36),primary_key=True)
def fk(name, target): return Column(name,String(36),ForeignKey(target,ondelete='CASCADE'),nullable=False,index=True)
def ts(): return time.time()
def uid(): return str(uuid.uuid4())
users=Table('users',metadata,idcol(),Column('email',String(254),unique=True,nullable=False),Column('name',String(100),nullable=False),Column('password',Text,nullable=False),Column('created',Float,nullable=False))
sessions=Table('sessions',metadata,Column('token_hash',String(64),primary_key=True),fk('owner','users.id'),Column('csrf',String(64),nullable=False),Column('expires',Float,nullable=False),Column('last_seen',Float,nullable=False))
docs=Table('documents',metadata,idcol(),fk('owner','users.id'),Column('name',String(255),nullable=False),Column('kind',String(8),nullable=False),Column('size',Integer),Column('sha256',String(64)),Column('status',String(20),nullable=False),Column('error',Text),Column('created',Float),Column('chunks',Integer,default=0),Column('revision',Text),Column('current_version_id',String(36)))
vector_type=JSON
if POSTGRES:
    from pgvector.sqlalchemy import Vector
    vector_type=Vector(384)
chunks=Table('document_chunks',metadata,idcol(),fk('owner','users.id'),fk('document_id','documents.id'),Column('locator',String(150)),Column('content',Text,nullable=False),Column('embedding',vector_type),Column('ordinal',Integer),Column('version_id',String(36)))
convos=Table('conversations',metadata,idcol(),fk('owner','users.id'),Column('title',String(180)),Column('created',Float),Column('updated',Float))
messages=Table('messages',metadata,idcol(),fk('owner','users.id'),fk('conversation_id','conversations.id'),Column('role',String(15)),Column('content',Text),Column('status',String(20)),Column('sources',JSON),Column('claims',JSON),Column('scope',JSON),Column('trace',JSON),Column('created',Float),Column('variant',String(12)))
jobs=Table('jobs',metadata,idcol(),fk('owner','users.id'),Column('kind',String(20)),Column('status',String(20)),Column('payload',JSON),Column('stage',String(50)),Column('progress',Integer),Column('error',Text),Column('result',JSON),Column('created',Float),Column('updated',Float),Column('lease',String(36)),Column('attempt',Integer,default=0))
evaluations=Table('evaluation_runs',metadata,idcol(),fk('owner','users.id'),Column('name',String(150)),Column('status',String(20)),Column('manifest',JSON),Column('results',JSON),Column('created',Float))
Index('ix_chunks_scope',chunks.c.owner,chunks.c.document_id)
Index('ix_jobs_queue',jobs.c.status,jobs.c.created)
Index('ix_message_convo',messages.c.conversation_id,messages.c.created)
# Additive Phase 4 metadata. Existing owner IDs are personal workspace IDs.
workspaces=Table('workspaces',metadata,idcol(),Column('owner',String(36),ForeignKey('users.id',ondelete='CASCADE'),unique=True,nullable=False),Column('name',String(100),nullable=False),Column('created',Float,nullable=False))
versions=Table('document_versions',metadata,idcol(),fk('owner','users.id'),fk('document_id','documents.id'),Column('sha256',String(64)),Column('revision',Text),Column('status',String(20),nullable=False),Column('created',Float,nullable=False),Column('chunk_count',Integer,nullable=False))
job_events=Table('job_events',metadata,Column('sequence',Integer,primary_key=True,autoincrement=True),fk('owner','users.id'),fk('job_id','jobs.id'),Column('payload',JSON,nullable=False),Column('created',Float,nullable=False),sqlite_autoincrement=True)
schema_revisions=Table('schema_revisions',metadata,Column('version',Integer,primary_key=True,autoincrement=False))
Index('ix_job_events_replay',job_events.c.owner,job_events.c.job_id,job_events.c.sequence)

def init():
    from .migrations import upgrade
    if SETTINGS.managed_schema:
        from .managed_database import verify_managed_schema
        verify_managed_schema(engine, metadata)
    else:
        upgrade(engine,metadata,POSTGRES)
def rows(result): return [dict(r) for r in result.mappings()]
def one(result):
    r=result.mappings().first(); return dict(r) if r else None
