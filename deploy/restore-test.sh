#!/usr/bin/env bash
# Aylık geri yükleme testi: en son yedeği geçici, boş bir Postgres'e yükler ve tabloları sayar.
# Kullanım: ./restore-test.sh [yedek.dump]   (varsayılan: backups/ içindeki en yenisi)
set -euo pipefail
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
DUMP="${1:-$(ls -1t "$APP_DIR"/backups/gy-*.dump | head -n1)}"
NAME="gy-restore-test-$$"
PW="$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9')"

cleanup() { docker rm -f "$NAME" > /dev/null 2>&1 || true; }
trap cleanup EXIT

docker run -d --name "$NAME" -e POSTGRES_PASSWORD="$PW" -e POSTGRES_USER=gy -e POSTGRES_DB=gy postgres:16-alpine > /dev/null
until docker exec "$NAME" pg_isready -U gy -d gy -q; do sleep 1; done
docker exec -i "$NAME" psql -U gy -d gy -q -c "CREATE EXTENSION IF NOT EXISTS citext;"
docker exec -i "$NAME" pg_restore -U gy -d gy --no-owner --exit-on-error < "$DUMP"
echo "Geri yüklendi: $DUMP"
docker exec "$NAME" psql -U gy -d gy -At -c \
  "SELECT 'daily_sets=' || count(*) FROM daily_sets UNION ALL
   SELECT 'submissions=' || count(*) FROM submissions UNION ALL
   SELECT 'users=' || count(*) FROM users;"
echo "Geri yükleme testi BAŞARILI"
