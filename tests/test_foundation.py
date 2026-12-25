import json
import os
import subprocess
import sys
from pathlib import Path
import pytest
from backend.config import ROOT, VERSION, load_settings


def test_default_config(tmp_path):
    settings = load_settings({'DATA_DIR': str(tmp_path)})
    assert settings.rag_mode == 'extractive'
    assert settings.database_url == f'sqlite:///{tmp_path / "adaptive.db"}'
    assert settings.run_worker and not settings.secure_cookies


@pytest.mark.parametrize('env', [
    {'APP_ENV': 'prod'}, {'RAG_MODE': 'wrong'}, {'RUN_WORKER': 'yes'},
    {'APP_ENV': 'production'}, {'APP_ENV': 'production', 'APP_ORIGIN': 'http://example.com'},
    {'APP_ORIGIN': 'https://example.com/path'}, {'APP_ORIGIN': 'https://user:password@example.com'},
    {'APP_ORIGIN': 'https://example.com:invalid'}, {'DATABASE_URL': 'mysql://example.com'},
    {'DATA_DIR': str(ROOT / 'frontend' / 'private')},
    {'DATA_DIR': str(ROOT / 'frontend-next' / 'private')},
])
def test_invalid_configuration(env):
    with pytest.raises(ValueError): load_settings(env)


def test_valid_production_origin():
    settings = load_settings({'APP_ENV': 'production', 'APP_ORIGIN': 'https://example.com/'})
    assert settings.origin == 'https://example.com' and settings.secure_cookies


def test_preflight_does_not_create_database(tmp_path):
    target = tmp_path / 'not-created'
    env = {**os.environ, 'APP_ENV': 'development', 'RAG_MODE': 'extractive', 'DATA_DIR': str(target)}
    env.pop('DATABASE_URL', None)
    proc = subprocess.run([sys.executable, str(ROOT / 'start.py'), '--check'], env=env,
                          capture_output=True, text=True, cwd=tmp_path, check=True)
    result = json.loads(proc.stdout)
    assert result['version'] == VERSION and result['status'] == 'passed'
    assert not target.exists()


def test_launcher_rejects_invalid_port():
    result = subprocess.run([sys.executable, str(ROOT / 'start.py'), '--port', '0'], capture_output=True, text=True)
    assert result.returncode != 0
