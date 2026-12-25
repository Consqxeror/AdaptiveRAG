"""Read-only public HTTPS smoke check. Does not register accounts or change data."""
import argparse, json
from urllib.parse import urlsplit
import httpx


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin',help='Exact public HTTPS origin')
    args=parser.parse_args()
    url=urlsplit(args.origin)
    if url.scheme!='https' or not url.hostname or url.username or url.password or url.path not in ('','/') or url.query or url.fragment:
        parser.error('Use the exact HTTPS origin only')
    origin=args.origin.rstrip('/')
    checks=[]
    with httpx.Client(base_url=origin,timeout=20,follow_redirects=False,trust_env=False) as c:
        for path,expected in [('/',200),('/assets/app.js',200),('/api/v1/health/ready',200),('/api/v1/documents',401)]:
            try:
                r=c.get(path)
                ok=r.status_code==expected
                if path.startswith('/api/'):
                    ok=ok and 'no-store' in r.headers.get('cache-control','') and r.headers.get('cf-cache-status','').upper()!='HIT'
                if path=='/api/v1/health/ready' and ok:
                    ok=r.json().get('database')=='connected'
                checks.append({'path':path,'http':r.status_code,'pass':ok})
            except (httpx.HTTPError,ValueError):
                checks.append({'path':path,'pass':False,'error':'HTTPS request or response validation failed'})
    print(json.dumps(checks,indent=2))
    if not all(x['pass'] for x in checks):
        print('Check tunnel status, hostname, Access policy, and cache rules. Access-protected sites may redirect unauthenticated checks.')
        return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
