"""Check pre-provisioned Supabase schema without issuing any DDL."""
from sqlalchemy import inspect, text
from .migrations import SCHEMA_VERSION


def verify_managed_schema(engine, metadata):
    with engine.connect() as conn:
        role = conn.execute(text("""
            SELECT current_user AS username, current_schema() AS schema,
                   pg_has_role(current_user, 'adaptiverag_runtime', 'USAGE') AS runtime_member,
                   has_schema_privilege(current_user, 'adaptiverag', 'CREATE') AS can_create,
                   r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb
            FROM pg_roles r WHERE r.rolname = current_user
        """)).mappings().one()
        if (role['username'] != 'adaptiverag_app' or role['schema'] != 'adaptiverag'
                or not role['runtime_member'] or any(role[k] for k in
                ('can_create', 'rolsuper', 'rolbypassrls', 'rolcreaterole', 'rolcreatedb'))):
            raise RuntimeError('Managed database role or search path is unsafe')
        inspector = inspect(conn)
        for table in metadata.sorted_tables:
            if not inspector.has_table(table.name, schema='adaptiverag'):
                raise RuntimeError(f'Managed database missing table: {table.name}')
            columns = {c['name'] for c in inspector.get_columns(table.name, schema='adaptiverag')}
            if not set(table.columns.keys()).issubset(columns):
                raise RuntimeError(f'Managed database columns mismatch: {table.name}')
        version = conn.execute(text('SELECT max(version) FROM adaptiverag.schema_revisions')).scalar()
        if version != SCHEMA_VERSION:
            raise RuntimeError('Managed schema revision mismatch; apply reviewed migration separately')
        secured = conn.execute(text("""
            SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='adaptiverag' AND c.relkind='r' AND c.relrowsecurity
              AND NOT has_table_privilege('anon', c.oid, 'SELECT,INSERT,UPDATE,DELETE')
              AND NOT has_table_privilege('authenticated', c.oid, 'SELECT,INSERT,UPDATE,DELETE')
              AND NOT has_table_privilege('service_role', c.oid, 'SELECT,INSERT,UPDATE,DELETE')
        """)).scalar()
        if secured != len(metadata.tables):
            raise RuntimeError('Managed schema RLS or public grants check failed')
        distance = conn.execute(text("SELECT '[1,0,0]'::extensions.vector OPERATOR(extensions.<=>) '[1,0,0]'::extensions.vector")).scalar()
        if distance != 0:
            raise RuntimeError('Managed database vector smoke test failed')
