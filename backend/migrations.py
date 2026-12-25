"""Additive, repeatable schema upgrades for the Phase 3 database.
Run with the schema owner before the application/worker start. Never drop data.
"""
from sqlalchemy import inspect, text

SCHEMA_VERSION = 3

def upgrade(engine, metadata, postgres):
    with engine.begin() as conn:
        if postgres:
            conn.execute(text('SELECT pg_advisory_xact_lock(4820194)'))
            # Bootstrap separately with a privileged database role.
            if not conn.execute(text("SELECT 1 FROM pg_extension WHERE extname='vector'")).scalar():
                raise RuntimeError('Enable pgvector with the database administrator before migration')
        else:
            conn.exec_driver_sql('BEGIN IMMEDIATE')
        inspector = inspect(conn)
        for table, column in [('documents','current_version_id'), ('document_chunks','version_id')]:
            if inspector.has_table(table) and column not in {c['name'] for c in inspector.get_columns(table)}:
                conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {column} VARCHAR(36)'))
        metadata.create_all(conn)
        # Existing personal workspace IDs match owner IDs, preserving API compatibility.
        conn.execute(text('INSERT INTO workspaces(id, owner, name, created) SELECT id,id,\'Personal workspace\',created FROM users WHERE NOT EXISTS (SELECT 1 FROM workspaces w WHERE w.id=users.id)'))
        # Legacy indexes become the first version. Legacy chunk IDs remain stable.
        conn.execute(text("INSERT INTO document_versions(id,owner,document_id,sha256,revision,status,created,chunk_count) SELECT id,owner,id,sha256,revision,'ready',created,chunks FROM documents WHERE status='ready' AND current_version_id IS NULL AND NOT EXISTS (SELECT 1 FROM document_versions v WHERE v.id=documents.id)"))
        conn.execute(text("UPDATE documents SET current_version_id=id WHERE status='ready' AND current_version_id IS NULL"))
        conn.execute(text('UPDATE document_chunks SET version_id=document_id WHERE version_id IS NULL AND EXISTS (SELECT 1 FROM document_versions v WHERE v.id=document_chunks.document_id)'))
        conn.execute(text('CREATE INDEX IF NOT EXISTS ix_chunks_version ON document_chunks(owner,document_id,version_id)'))
        for sql in ('CREATE INDEX IF NOT EXISTS ix_documents_owner_created ON documents(owner,created)', 'CREATE INDEX IF NOT EXISTS ix_conversations_owner_updated ON conversations(owner,updated)', 'CREATE INDEX IF NOT EXISTS ix_sessions_expiry ON sessions(expires)', 'CREATE INDEX IF NOT EXISTS ix_evaluation_owner_created ON evaluation_runs(owner,created)', 'CREATE INDEX IF NOT EXISTS ix_jobs_owner_kind ON jobs(owner,kind)'):
            conn.execute(text(sql))
        if postgres:
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_chunk_fts ON document_chunks USING GIN (to_tsvector('english', content))"))
            conn.execute(text('''CREATE OR REPLACE FUNCTION adaptive_job_event() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_OP = 'UPDATE' AND ROW(OLD.status,OLD.stage,OLD.progress,OLD.error,OLD.result::text) IS NOT DISTINCT FROM ROW(NEW.status,NEW.stage,NEW.progress,NEW.error,NEW.result::text) THEN RETURN NEW; END IF;
              INSERT INTO job_events(owner,job_id,payload,created) VALUES(NEW.owner,NEW.id,json_build_object('id',NEW.id,'kind',NEW.kind,'status',NEW.status,'stage',NEW.stage,'progress',NEW.progress,'error',NEW.error,'result',NEW.result,'created',NEW.created,'updated',NEW.updated),NEW.updated);
              RETURN NEW;
            END $$'''))
            conn.execute(text('DROP TRIGGER IF EXISTS adaptive_job_event_trigger ON jobs'))
            conn.execute(text('CREATE TRIGGER adaptive_job_event_trigger AFTER INSERT OR UPDATE ON jobs FOR EACH ROW EXECUTE FUNCTION adaptive_job_event()'))
        else:
            payload="json_object('id',NEW.id,'kind',NEW.kind,'status',NEW.status,'stage',NEW.stage,'progress',NEW.progress,'error',NEW.error,'result',json(NEW.result),'created',NEW.created,'updated',NEW.updated)"
            for operation, condition in [('INSERT',''),('UPDATE','WHEN OLD.status IS NOT NEW.status OR OLD.stage IS NOT NEW.stage OR OLD.progress IS NOT NEW.progress OR OLD.error IS NOT NEW.error OR OLD.result IS NOT NEW.result')]:
                conn.exec_driver_sql(f'CREATE TRIGGER IF NOT EXISTS adaptive_job_event_{operation.lower()} AFTER {operation} ON jobs {condition} BEGIN INSERT INTO job_events(owner,job_id,payload,created) VALUES(NEW.owner,NEW.id,{payload},NEW.updated); END')
        conn.execute(text('INSERT INTO schema_revisions(version) SELECT :version WHERE NOT EXISTS (SELECT 1 FROM schema_revisions WHERE version=:version)'),{'version':SCHEMA_VERSION})

if __name__ == '__main__':
    from .store import init
    init()
    print(f'Schema revision {SCHEMA_VERSION} installed')
