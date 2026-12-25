"""Phase 2 source contracts and actual HTTP delivery (not visual tests)."""
from backend.config import ROOT
from test_app import app
from fastapi.testclient import TestClient


def test_public_asset_is_delivered():
    with TestClient(app) as c:
        page=c.get('/')
        css=c.get('/assets/marketing.css')
        script=c.get('/assets/app.js')
        assert page.status_code==200 and '/assets/marketing.css' in page.text
        assert css.status_code==200 and '.marketing-hero' in css.text
        assert script.status_code==200 and 'Illustrative workspace preview' in script.text
        assert 'prefers-reduced-motion' in css.text


def test_public_react_route_and_shared_style_contract():
    source=ROOT/'frontend-next/src'
    routes=(source/'app/App.tsx').read_text()
    assert 'element={<Landing/>}' in routes and 'path="register"' in routes and 'path="login"' in routes
    assert (ROOT/'frontend/marketing.css').read_bytes()==(source/'styles/marketing.css').read_bytes()
    auth=(source/'features/auth/actions.ts').read_text()
    assert '/api/v1/auth/' in auth and "credentials:'same-origin'" in auth
    assert 'localStorage' not in auth
