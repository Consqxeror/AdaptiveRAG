"""Publish the exact release files to the existing repository without force-pushing."""
from pathlib import Path
import hashlib, json, shutil, subprocess, tempfile, sys

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/Consqxeror/AdaptiveRAG.git'


def git(*args, cwd=None):
    subprocess.run(['git', *args], cwd=cwd, check=True)


def main():
    manifest = json.loads((ROOT / 'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    for name, digest in manifest.items():
        path = ROOT / name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise RuntimeError(f'Missing or unsafe release path: {name}')
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'Release file changed: {name}. Review and publish edits manually.')
    with tempfile.TemporaryDirectory(prefix='adaptiverag-publish-') as temp:
        dst = Path(temp) / 'repo'
        git('clone', '--branch', 'main', REPO, str(dst))
        for name in manifest:
            if name != 'README.md' and (dst / name).exists() and (dst / name).read_bytes() != (ROOT / name).read_bytes():
                raise RuntimeError(f'Existing repository file differs: {name}. Merge manually; nothing pushed.')
        for name in manifest:
            target = dst / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        shutil.copyfile(ROOT / 'SOURCE-MANIFEST.json', dst / 'SOURCE-MANIFEST.json')
        # Only package-listed files are added, never local .env, user files, or credentials.
        git('add', '--', *manifest.keys(), 'SOURCE-MANIFEST.json', cwd=dst)
        git('diff', '--cached', '--stat', cwd=dst)
        print('Existing cloud-preview/ and supabase/migrations/ files are retained.')
        if input('Type PUBLISH to commit and push this reviewed public source: ').strip() != 'PUBLISH':
            print('Cancelled; nothing pushed.'); return 0
        changed = subprocess.run(['git','diff','--cached','--quiet'],cwd=dst).returncode
        if changed == 0:
            print('Source already matches.'); return 0
        if changed != 1: raise RuntimeError('Cannot inspect staged changes')
        git('commit', '-m', 'Restore original AdaptiveRAG application and secure Supabase startup', cwd=dst)
        git('push', 'origin', 'HEAD:main', cwd=dst)
        git('log', '-1', '--format=%H %s', cwd=dst)
        print('Push completed. Review the repository and CI results; this does not deploy the backend.')
    return 0

if __name__ == '__main__':
    try: raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f'Publish stopped: {exc}', file=sys.stderr); raise SystemExit(1)
