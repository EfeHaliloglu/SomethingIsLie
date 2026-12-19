#!/usr/bin/env bash
# Yeni bir Ubuntu 24.04 makinesini (Oracle A1/aarch64 ya da x86_64 VDS) Günün Yalanı için hazırlar ve uygulamayı açar.
# DEPLOY.md adım 2 ve 4'ün otomatik hâli; tekrar çalıştırılabilir (var olan .env ve anahtarlara
# dokunmaz).
#
# Kendi bilgisayarınızdan (yalnız root kullanıcısı olan VDS'te `ubuntu@` yerine `root@`, sudo'suz):
#   ssh -i ~/.ssh/gy-oci ubuntu@<IP> \
#     "sudo DOMAIN=<alan-adı> DEPLOY_PUBKEY='$(cat ~/.ssh/gy_deploy.pub)' bash -s" < deploy/bootstrap.sh
#
# Değişkenler: DOMAIN (zorunlu; alan adı yoksa <ip-tireli>.sslip.io), DEPLOY_PUBKEY (zorunlu,
# GitHub Actions'ın kullanacağı açık anahtar), GHCR_OWNER (varsayılan efehaliloglu),
# EDITIONS (varsayılan ["tr"]), REPO (varsayılan EfeHaliloglu/SomethingIsLie),
# ROOT_LOGIN (varsayılan: sudo ile çalıştırıldıysa "no", doğrudan root ise "prohibit-password" —
# başka yönetici kullanıcısı olmayan VDS'te kendimizi dışarıda bırakmamak için).
# Gizli değerler ekrana yazılmaz; admin anahtarı /opt/gunun-yalani/ADMIN_KEY.txt'ye (600) düşer.
set -euo pipefail

: "${DOMAIN:?DOMAIN gerekli}"
: "${DEPLOY_PUBKEY:?DEPLOY_PUBKEY gerekli}"
GHCR_OWNER="${GHCR_OWNER:-efehaliloglu}"
EDITIONS="${EDITIONS:-[\"tr\"]}"
REPO="${REPO:-EfeHaliloglu/SomethingIsLie}"
if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ]; then ROOT_LOGIN="${ROOT_LOGIN:-no}"; fi
ROOT_LOGIN="${ROOT_LOGIN:-prohibit-password}"
APP_DIR=/opt/gunun-yalani
export DEBIAN_FRONTEND=noninteractive

[ "$(id -u)" -eq 0 ] || { echo "root olarak (sudo) çalıştırın" >&2; exit 1; }
case "$(uname -m)" in aarch64 | x86_64) ;; *) echo "Desteklenmeyen mimari: $(uname -m) (imajlar amd64 + arm64)" >&2; exit 1 ;; esac

step() { printf '\n==> %s\n' "$*"; }

step "Paketler"
APT="-o DPkg::Lock::Timeout=900"
apt-get $APT update -q
apt-get $APT -y -q -o Dpkg::Options::=--force-confold full-upgrade
apt-get $APT -y -q install fail2ban unattended-upgrades ca-certificates curl openssl iptables-persistent
dpkg-reconfigure -f noninteractive -plow unattended-upgrades

step "Güvenlik duvarı (Oracle imajı 80/443'ü kapatır)"
# Oracle imajında INPUT zincirinin sonunda REJECT var; kurallarımızı onun önüne koyarız.
# Böyle bir kural yoksa (çoğu VDS) bu adım bir şey yapmaz.
reject_at="$(iptables -S INPUT | grep -v '^-P' | grep -n -- '-j REJECT' | head -1 | cut -d: -f1 || true)"
if [ -n "$reject_at" ]; then
  for rule in "tcp 80" "tcp 443" "udp 443"; do
    set -- $rule
    iptables -C INPUT -m state --state NEW -p "$1" --dport "$2" -j ACCEPT 2>/dev/null ||
      iptables -I INPUT "$reject_at" -m state --state NEW -p "$1" --dport "$2" -j ACCEPT
  done
  netfilter-persistent save
fi

step "SSH sertleştirme"
# sshd ilk okunan değeri kullanır: bazı imajlardaki 50-cloud-init.conf'tan (PasswordAuthentication
# yes) önce gelmesi için 01-.
rm -f /etc/ssh/sshd_config.d/90-hardening.conf
cat > /etc/ssh/sshd_config.d/01-hardening.conf <<EOF
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin $ROOT_LOGIN
PubkeyAuthentication yes
EOF
sshd -t && systemctl reload ssh

step "Docker"
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
id deploy >/dev/null 2>&1 || adduser --disabled-password --gecos "" deploy
usermod -aG docker deploy
install -d -o deploy -g deploy -m 750 "$APP_DIR"
install -d -o deploy -g deploy -m 700 /home/deploy/.ssh
touch /home/deploy/.ssh/authorized_keys
grep -qxF "$DEPLOY_PUBKEY" /home/deploy/.ssh/authorized_keys ||
  echo "$DEPLOY_PUBKEY" >> /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys && chmod 600 /home/deploy/.ssh/authorized_keys

step "Uygulama dosyaları"
# </dev/null: betik `bash -s` ile stdin'den okunurken `docker compose run` betiğin kalanını yutmasın.
as_deploy() { sudo -u deploy -H bash -c "cd $APP_DIR && $*" </dev/null; }
for f in docker-compose.yml backup.sh restore-test.sh rotate-jwt.sh; do
  as_deploy "curl -fsSLo $f https://raw.githubusercontent.com/$REPO/main/deploy/$f"
done
as_deploy "chmod +x *.sh && mkdir -p backups && chmod 700 backups"

if [ ! -s "$APP_DIR/.env" ]; then
  step ".env oluşturuluyor"
  pg_pass="$(openssl rand -base64 32 | tr -d '/+=')"
  umask 077
  cat > "$APP_DIR/.env" <<EOF
APP_ENV=production
POSTGRES_PASSWORD=$pg_pass
DATABASE_URL=postgresql+asyncpg://gy:$pg_pass@db:5432/gy
JWT_KEYS=
JWT_CURRENT_KID=
ACCESS_TOKEN_MINUTES=10
REFRESH_TOKEN_DAYS=7
ADMIN_API_KEY_HASH=
ANTHROPIC_API_KEY=
LLM_GENERATION_MODEL=claude-sonnet-5-5
LLM_SOLVER_MODEL=claude-haiku-5-5
PUBLIC_ORIGIN=https://$DOMAIN
DOMAIN=$DOMAIN
GHCR_OWNER=$GHCR_OWNER
IMAGE_TAG=latest
OCI_BUCKET=
EDITIONS=$EDITIONS
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
TELEGRAM_PUBLIC_BOT_TOKEN=
BOT_API_KEY=
EOF
  umask 022
  chown deploy:deploy "$APP_DIR/.env" && chmod 600 "$APP_DIR/.env"
else
  step ".env zaten var, dokunulmadı"
fi

step "İmajlar"
as_deploy "docker compose pull -q"

run_cli() {
  as_deploy "docker compose run --rm --no-deps -T -v \"\$PWD/.env:/work/.env\" --user \"\$(id -u):\$(id -g)\" api python -m app.cli $* --env-file /work/.env"
}
if ! grep -q '^JWT_KEYS=.\+' "$APP_DIR/.env"; then
  step "JWT anahtarı"
  run_cli rotate-jwt-key >/dev/null
fi
if ! grep -q '^ADMIN_API_KEY_HASH=.\+' "$APP_DIR/.env"; then
  step "Admin API anahtarı -> $APP_DIR/ADMIN_KEY.txt"
  ( umask 077; run_cli create-admin-key > "$APP_DIR/ADMIN_KEY.txt" )
  chown deploy:deploy "$APP_DIR/ADMIN_KEY.txt"
fi

step "Veritabanı, başlangıç setleri, açılış"
as_deploy "docker compose up -d db"
for _ in $(seq 30); do
  as_deploy "docker compose exec -T db pg_isready -U gy -d gy" >/dev/null 2>&1 && break
  sleep 2
done
as_deploy "docker compose run --rm --no-deps -T api alembic upgrade head"
as_deploy "docker compose run --rm --no-deps -T api python -m app.cli seed --start \$(TZ=Europe/Istanbul date +%F)"
as_deploy "docker compose up -d"

step "Sağlık kontrolü (sertifika ilk açılışta birkaç saniye sürebilir)"
for _ in $(seq 30); do
  if curl -fsS "https://$DOMAIN/api/v1/health"; then echo; echo "HAZIR: https://$DOMAIN"; exit 0; fi
  sleep 5
done
echo "Sağlık kontrolü geçmedi: 'docker compose logs caddy api' ile bakın (DNS $DOMAIN -> bu makine mi?)" >&2
exit 1
