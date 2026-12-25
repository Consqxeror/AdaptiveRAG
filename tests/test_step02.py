"""Technology-stack contracts that can run without Node package downloads."""
import json
from backend.config import ROOT, VERSION


def test_frontend_manifest():
    manifest = json.loads((ROOT / 'frontend-next/package.json').read_text())
    assert manifest['version'] == VERSION
    assert manifest['private'] is True
    assert {'react', 'react-dom', 'react-router-dom', '@tanstack/react-query', 'lucide-react', 'motion'} <= manifest['dependencies'].keys()
    assert {'vite', 'typescript', 'tailwindcss', '@tailwindcss/vite', 'vitest', '@playwright/test'} <= manifest['devDependencies'].keys()
    assert {'dev', 'build', 'lint', 'typecheck', 'test', 'test:e2e'} <= manifest['scripts'].keys()


def test_migration_is_separate_from_static_mount():
    frontend = ROOT / 'frontend-next'
    assert not frontend.is_relative_to(ROOT / 'frontend')
    for asset in ('index.html', 'app.js', 'style.css', 'logo.svg'):
        assert (ROOT / 'frontend' / asset).is_file()
    assert (frontend / 'src/main.tsx').is_file()
    assert (frontend / 'src/lib/health.ts').is_file()
    assert not (ROOT / 'frontend/package.json').exists()


def test_toolchain_setup_scripts():
    for filename in ('setup-frontend.sh', 'setup-frontend.ps1'):
        source = (ROOT / 'scripts' / filename).read_text()
        assert 'frontend-next' in source
        assert 'package-lock.json' in source
        for command in ('typecheck', 'lint', 'test', 'build'):
            assert command in source
