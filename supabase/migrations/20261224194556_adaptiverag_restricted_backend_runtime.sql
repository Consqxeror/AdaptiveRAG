CREATE ROLE adaptiverag_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT USAGE ON SCHEMA adaptiverag, extensions TO adaptiverag_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA adaptiverag TO adaptiverag_runtime;
REVOKE INSERT, UPDATE, DELETE ON adaptiverag.schema_revisions FROM adaptiverag_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA adaptiverag TO adaptiverag_runtime;
GRANT EXECUTE ON FUNCTION adaptiverag.adaptive_job_event() TO adaptiverag_runtime;
DO $$ DECLARE t text; BEGIN
FOREACH t IN ARRAY ARRAY['users','sessions','documents','document_chunks','conversations','messages','jobs','evaluation_runs','workspaces','document_versions','job_events'] LOOP
EXECUTE format('CREATE POLICY backend_runtime ON adaptiverag.%I FOR ALL TO adaptiverag_runtime USING (true) WITH CHECK (true)',t);
END LOOP;
END $$;
CREATE POLICY backend_read_revision ON adaptiverag.schema_revisions FOR SELECT TO adaptiverag_runtime USING (true);
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA adaptiverag GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO adaptiverag_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA adaptiverag GRANT USAGE,SELECT ON SEQUENCES TO adaptiverag_runtime;
