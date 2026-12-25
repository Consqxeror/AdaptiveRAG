$ErrorActionPreference = 'Stop'
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) 'frontend-next')
function Invoke-Npm { & npm.cmd @args; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
& node --version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Invoke-Npm --version
if (Test-Path 'package-lock.json') { Invoke-Npm ci } else { Invoke-Npm install }
Invoke-Npm run typecheck
Invoke-Npm run lint
Invoke-Npm run test
Invoke-Npm run build
