import pytest
from backend.config import load_settings
from backend import managed_database
from unittest.mock import MagicMock
from sqlalchemy import MetaData, Table, Column, Integer

URL='postgresql+psycopg://adaptiverag_app:fake@db.example.org:5432/postgres?sslmode=verify-full'

def test_managed_schema_valid():
    assert load_settings({'DATABASE_URL':URL,'DB_MANAGED_SCHEMA':'adaptiverag'}).managed_schema=='adaptiverag'

@pytest.mark.parametrize('url',[None,URL.replace('verify-full','require'),URL.replace('adaptiverag_app','postgres'),URL.replace('fake@','@')])
def test_managed_schema_rejects_unsafe_connection(url):
    env={'DB_MANAGED_SCHEMA':'adaptiverag'}
    if url:env['DATABASE_URL']=url
    with pytest.raises(ValueError):load_settings(env)

def test_schema_verify_is_readonly(monkeypatch):
    engine=MagicMock();conn=engine.connect.return_value.__enter__.return_value
    role={'username':'adaptiverag_app','schema':'adaptiverag','runtime_member':True,'can_create':False,'rolsuper':False,'rolbypassrls':False,'rolcreaterole':False,'rolcreatedb':False}
    result=[MagicMock(),MagicMock(),MagicMock(),MagicMock()]
    result[0].mappings.return_value.one.return_value=role
    result[1].scalar.return_value=3;result[2].scalar.return_value=1;result[3].scalar.return_value=0
    conn.execute.side_effect=result
    inspector=MagicMock();inspector.has_table.return_value=True;inspector.get_columns.return_value=[{'name':'id'}]
    monkeypatch.setattr(managed_database,'inspect',lambda _:inspector)
    metadata=MetaData();Table('users',metadata,Column('id',Integer,primary_key=True))
    managed_database.verify_managed_schema(engine,metadata)
    assert all(str(c.args[0]).strip().startswith('SELECT') for c in conn.execute.call_args_list)
    role['rolsuper']=True;conn.execute.side_effect=[result[0]]
    with pytest.raises(RuntimeError,match='unsafe'):managed_database.verify_managed_schema(engine,metadata)
