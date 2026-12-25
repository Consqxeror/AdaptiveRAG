@echo off
setlocal
cd /d "%~dp0"
where docker >nul 2>&1 || (echo Install and start Docker Desktop first. & pause & exit /b 1)
if not exist .env.cloudflare (
  copy .env.cloudflare.example .env.cloudflare >nul
  echo Configure APP_ORIGIN and TUNNEL_TOKEN in .env.cloudflare, then run this script again.
  pause
  exit /b 1
)
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml config --quiet || (pause & exit /b 1)
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml up -d --build || (pause & exit /b 1)
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml ps
 echo Check your configured HTTPS hostname after the Tunnel connects.
pause
