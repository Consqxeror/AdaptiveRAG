"""Cloudflare origin contract tests; no actual Cloudflare network is used."""
from pathlib import Path
from types import SimpleNamespace
from starlette.datastructures import Headers
from fastapi.testclient import TestClient
from test_app import app
from backend import main
from backend.cloudflare import client_ip


def test_tunnel_ip_only_from_exact_peer(monkeypatch):
    monkeypatch.setenv('CF_TUNNEL_PROXY_IP','172.30.93.2')
    def req(peer,headers):
        return SimpleNamespace(client=SimpleNamespace(host=peer),headers=Headers(raw=headers))
    valid=[(b'cf-connecting-ip',b'203.0.113.10')]
    assert client_ip(req('172.30.93.2',valid))=='203.0.113.10'
    assert client_ip(req('172.30.93.3',valid))=='172.30.93.3'
    assert client_ip(req('172.30.93.2',valid+valid))=='172.30.93.2'
    assert client_ip(req('172.30.93.2',[(b'cf-connecting-ip',b'bad')]))=='172.30.93.2'
    monkeypatch.delenv('CF_TUNNEL_PROXY_IP')
    assert client_ip(req('172.30.93.2',valid))=='172.30.93.2'


def test_cloudflare_origin_https_cookie_and_cache(monkeypatch):
    monkeypatch.setattr(main,'SECURE',True)
    monkeypatch.setattr(main,'ORIGIN','https://app.example.com')
    with main.limit_lock:main.limiter.clear()
    with TestClient(app,base_url='https://app.example.com') as c:
        assert c.get('/').status_code==200
        assert c.get('/assets/app.js').status_code==200
        r=c.get('/api/v1/health/ready')
        assert r.status_code==200 and r.headers['cloudflare-cdn-cache-control']=='no-store'
        assert c.get('/api/v1/documents').status_code==401
        body={'name':'Cloudflare test','email':'cf-origin-test@example.com','password':'TestPassword!123'}
        assert c.post('/api/v1/auth/register',json=body).status_code==403
        r=c.post('/api/v1/auth/register',json=body,headers={'Origin':'https://app.example.com'})
        assert r.status_code==200,r.text
        assert 'Secure' in r.headers['set-cookie'] and 'HttpOnly' in r.headers['set-cookie']
        assert r.headers['cloudflare-cdn-cache-control']=='no-store'
        assert c.get('/api/v1/auth/me').status_code==200
        assert c.get('/',headers={'Host':'untrusted.example'}).status_code==400
        assert c.post('/api/v1/auth/logout',headers={'Origin':'https://app.example.com','X-CSRF-Token':r.json()['csrf']}).status_code==200
    with main.limit_lock:main.limiter.clear()


def test_cloudflare_compose_contract():
    import yaml
    root=Path(__file__).resolve().parents[1]
    base=yaml.safe_load((root/'compose.cloudflare.yaml').read_text())
    assert set(base['services'])=={'app','cloudflared'}
    assert all('ports' not in service for service in base['services'].values())
    assert base['services']['app']['environment']['APP_ENV']=='production'
    assert '--no-proxy-headers' in base['services']['app']['command']
    for name in ('postgres','ai'):
        override=yaml.safe_load((root/f'compose.cloudflare.{name}.yaml').read_text())
        assert all('ports' not in service for service in override['services'].values())
