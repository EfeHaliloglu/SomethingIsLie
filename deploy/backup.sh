#!/usr/bin/env bash
# Gece yedeği: pg_dump (custom format, sıkıştırılmış) → backups/ → OCI Object Storage.
# Sunucu cron'u (deploy kullanıcısı):  0 3 * * *  /opt/gunun-yalani/backup.sh >> /opt/gunun-yalani/backups/backup.log 2>&1
# Uzak kopya için OCI CLI kurulu ve yapılandırılmış olmalı; OCI_BUCKET .env'de tanımlıysa yüklenir.
# Uzak saklama süresi (14 gün) bucket'ın yaşam döngüsü kuralıyla yönetilir (docs/DEPLOY.md).
set -euo pipefail
umask 077

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"
KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="$APP_DIR/backups"
OUT="$OUT_DIR/gy-$STAMP.dump"
mkdir -p "$OUT_DIR"

# .env'den yalnızca ihtiyaç duyulan anahtarları oku (dosyayı kaynak olarak çalıştırmadan).
env_value() { grep -E "^$1=" .env | tail -n1 | cut -d= -f2- | sed -e "s/^['\"]//" -e "s/['\"]$//"; }
OCI_BUCKET="$(env_value OCI_BUCKET || true)"

docker compose exec -T db pg_dump -U gy -d gy --format=custom --compress=9 --no-owner > "$OUT.part"
mv "$OUT.part" "$OUT"
# Boş ya da bozuk dökümü yakala
docker compose exec -T db pg_restore --list < "$OUT" > /dev/null
echo "$(date -u +%FT%TZ) yedek alındı: $OUT ($(du -h "$OUT" | cut -f1))"

if [[ -n "${OCI_BUCKET}" ]]; then
  oci os object put --bucket-name "$OCI_BUCKET" --file "$OUT" --name "db/$(basename "$OUT")" --no-multipart --force > /dev/null
  echo "$(date -u +%FT%TZ) Object Storage'a yüklendi: $OCI_BUCKET/db/$(basename "$OUT")"
else
  echo "UYARI: OCI_BUCKET tanımlı değil, yedek yalnızca bu makinede." >&2
fi

find "$OUT_DIR" -name 'gy-*.dump' -type f -mtime +"$KEEP_DAYS" -delete
