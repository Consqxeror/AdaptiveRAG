$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$py = if (Test-Path '.venv/Scripts/python.exe') { '.venv/Scripts/python.exe' } else { 'python' }
& $py start.py --check; if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py -m compileall -q backend start.py; if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py -m pytest -q tests; if ($LASTEXITCODE) { exit $LASTEXITCODE }
node --check frontend/app.js; if ($LASTEXITCODE) { exit $LASTEXITCODE }
$tests = @(Get-ChildItem 'frontend-next/tests/*native.test.mjs','tests/*native.test.cjs' | ForEach-Object { $_.FullName })
node --experimental-strip-types --test @tests; exit $LASTEXITCODE
