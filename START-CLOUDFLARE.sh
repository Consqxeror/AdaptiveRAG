#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -f .env.cloudflare ]; then
  (umask 077; cp .env.cloudflare.example .env.cloudflare)
  echo 'Configure APP_ORIGIN and TUNNEL_TOKEN in .env.cloudflare, then run again.'
  exit 1
fi
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml config --quiet
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml up -d --build
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml ps
