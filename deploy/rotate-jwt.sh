#!/usr/bin/env bash
# JWT imzalama anahtarı dönüşü (30 günde bir, sunucu cron'u):
#   0 4 1 * *  /opt/gunun-yalani/rotate-jwt.sh >> /opt/gunun-yalani/backups/rotate.log 2>&1
# Yeni anahtar eklenir, bir önceki doğrulama için tutulur, daha eskiler silinir.
# env_file konteyner oluşturulurken okunduğu için `restart` yetmez: api yeniden oluşturulur.
set -euo pipefail
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"
cp -p .env "backups/.env.bak-$(date -u +%Y%m%dT%H%M%SZ)"
docker compose run --rm --no-deps -v "$APP_DIR/.env:/work/.env" --user "$(id -u):$(id -g)" \
  api python -m app.cli rotate-jwt-key --env-file /work/.env
docker compose up -d --force-recreate --no-deps api scheduler
find backups -name '.env.bak-*' -mtime +90 -delete
echo "$(date -u +%FT%TZ) JWT anahtarı döndürüldü"
