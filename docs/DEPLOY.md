# Yayına alma rehberi

Günün Yalanı tek bir Oracle Cloud **Always Free Ampere A1** makinesinde (ARM64) Docker Compose
ile çalışır. Kod tarafı hazırdır; bu rehberdeki adımlar proje sahibinin hesabında yapılır.

```
İnternet ──443──► web (Caddy: HTTPS, frontend, güvenlik başlıkları)
                    └─ /api/* ──► api (FastAPI, gunicorn 2 worker) ──► db (PostgreSQL 16)
                                  scheduler (09.00 açılış, Pazar 22.00 üretim) ──┘
Sunucu cron'u: 03.00 yedek → OCI Object Storage · ayda bir JWT anahtar dönüşü
```

| Dosya | Görevi |
| --- | --- |
| `deploy/docker-compose.yml` | Üretim servisleri (`db`, `api`, `scheduler`, `web`) |
| `deploy/Caddyfile` | HTTPS, `/api` yönlendirmesi, HSTS/CSP ve diğer başlıklar (web imajına gömülü) |
| `deploy/web.Dockerfile` | Frontend derlemesi + Caddy imajı |
| `deploy/backup.sh` | Gece `pg_dump` + Object Storage'a yükleme |
| `deploy/restore-test.sh` | Aylık geri yükleme testi |
| `deploy/rotate-jwt.sh` | 30 günde bir JWT imzalama anahtarı dönüşü |
| `.github/workflows/deploy.yml` | amd64 + ARM64 imajları → GHCR → SSH ile güncelleme |

---

## 1. Oracle makinesi

1. **Compute → Instances → Create**: şekil `VM.Standard.A1.Flex`, **2 OCPU / 12 GB**, imaj
   **Ubuntu 24.04 (aarch64)**, boot volume 50 GB. Always Free makineler yalnızca hesabın
   **ana bölgesinde** açılır. *"Out of host capacity"* hatasında başka bir availability domain
   seçin ya da birkaç saat sonra tekrar deneyin.
2. SSH için **kendi** açık anahtarınızı yükleyin (parola yok).
3. **Ağ:** VCN → Security List → Ingress kuralları: TCP **80**, TCP **443** ve UDP **443**
   (HTTP/3) `0.0.0.0/0`. 22 numaralı portu mümkünse yalnızca kendi IP'nize açın.
4. **Hesabı Pay As You Go'ya yükseltin** ve hemen bir **bütçe uyarısı** kurun
   (Billing → Budgets, örn. aylık 1 $, %50 ve %100 e-posta). Always Free kaynaklar ücretsiz
   kalmaya devam eder; yükseltme, Oracle'ın 7 günlük düşük CPU kullanımında makineyi "boşta"
   sayıp geri almasını önler. *Sahte CPU yükü üreten script kullanmayın.*

## 2. Sunucuyu hazırlama

> **Kısa yol:** 2. ve 4. adımların hepsini `deploy/bootstrap.sh` yapar (tekrar çalıştırılabilir;
> var olan `.env`'ye dokunmaz, admin anahtarını sunucuda `ADMIN_KEY.txt`'ye yazar). Alan adı
> yoksa `<ip-tireli>.sslip.io` (örn. `129-1-2-3.sslip.io`) hesap gerektirmeden çalışır:
>
> ```bash
> ssh -i ~/.ssh/gy-oci ubuntu@<IP> \
>   "sudo DOMAIN=<alan-adı> DEPLOY_PUBKEY='$(cat ~/.ssh/gy_deploy.pub)' bash -s" < deploy/bootstrap.sh
> ```
>
> Oracle dışında, yalnızca `root` kullanıcısı olan bir x86_64 VDS'te de çalışır: `ubuntu@` yerine
> `root@` yazıp `sudo`'yu kaldırın. Bu durumda root girişi kapatılmaz, yalnızca şifreyle giriş
> kapanır (`PermitRootLogin prohibit-password`).
>
> Ardından `ANTHROPIC_API_KEY`'i `.env`'ye elle ekleyip `docker compose up -d` deyin ve 5. adıma geçin.
> Aşağıdaki adımlar betiğin yaptıklarının elle yapılışıdır.

`ubuntu` kullanıcısıyla bağlanın:

```bash
sudo apt update && sudo apt -y full-upgrade
sudo apt -y install fail2ban unattended-upgrades ca-certificates curl
sudo dpkg-reconfigure -plow unattended-upgrades

# Oracle'ın Ubuntu imajındaki iptables kuralları 80/443'ü kapatır (sık yapılan hata):
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p udp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

**SSH sertleştirme** — `/etc/ssh/sshd_config.d/01-hardening.conf` (`50-cloud-init.conf`dan önce okunsun diye `01-`):

```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
```

`sudo systemctl reload ssh` — ardından **yeni bir terminalden** bağlanabildiğinizi doğrulamadan
mevcut oturumu kapatmayın.

**Docker:**

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo adduser --disabled-password --gecos "" deploy
sudo usermod -aG docker deploy
sudo install -d -o deploy -g deploy -m 750 /opt/gunun-yalani
```

`deploy` kullanıcısına GitHub Actions'ın kullanacağı **ayrı** bir SSH anahtarı ekleyin
(kendi bilgisayarınızda `ssh-keygen -t ed25519 -f gy_deploy -C gy-deploy`, açık anahtarı
`/home/deploy/.ssh/authorized_keys` içine).

## 3. Alan adı

HTTPS için alan adı şart. Ücretsiz seçenek: [DuckDNS](https://www.duckdns.org)
(`gununyalani.duckdns.org` gibi) — alt alan adını makinenin **genel IP'sine** yönlendirin.
Kalıcı bir ürün için ucuz bir `.com` daha iyi durur; `A` kaydını aynı IP'ye verin.
Caddy sertifikayı Let's Encrypt'ten kendisi alır ve yeniler.

## 4. Uygulama dosyaları ve `.env`

```bash
sudo -iu deploy
cd /opt/gunun-yalani
# Repodan yalnızca deploy/ altındaki dosyalar gerekir:
for f in docker-compose.yml backup.sh restore-test.sh rotate-jwt.sh; do
  curl -fsSLO "https://raw.githubusercontent.com/<github-kullanıcı>/SomethingIsLie/main/deploy/$f"
done
chmod +x *.sh && mkdir -p backups && chmod 700 backups
```

`.env`'yi **elle** oluşturun (repoya asla girmez) ve `chmod 600 .env` yapın. Şablon:
repodaki `.env.example`. Üretimde değişenler:

| Anahtar | Değer |
| --- | --- |
| `APP_ENV` | `production` |
| `POSTGRES_PASSWORD` | `openssl rand -base64 32 \| tr -d '/+='` |
| `DATABASE_URL` | `postgresql+asyncpg://gy:<POSTGRES_PASSWORD>@db:5432/gy` |
| `JWT_KEYS`, `JWT_CURRENT_KID` | aşağıdaki komutla |
| `ADMIN_API_KEY_HASH` | aşağıdaki komutla |
| `ANTHROPIC_API_KEY` | Claude Console'da bu uygulama için oluşturulan anahtar |
| `PUBLIC_ORIGIN` | `https://<alan-adı>` |
| `DOMAIN` | `<alan-adı>` (şemasız) |
| `GHCR_OWNER` | GitHub kullanıcı adı, **küçük harfle** |
| `IMAGE_TAG` | `latest` (deploy iş akışı günceller) |
| `OCI_BUCKET` | yedek bucket'ının adı (adım 6) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | isteğe bağlı uyarılar |

GHCR imajları özelse önce `docker login ghcr.io` (yalnızca `read:packages` yetkili bir token ile).
İmajlar çekildikten sonra anahtarları üretin:

```bash
docker compose pull
docker compose run --rm --no-deps -v "$PWD/.env:/work/.env" --user "$(id -u):$(id -g)" \
  api python -m app.cli rotate-jwt-key --env-file /work/.env      # JWT_KEYS + JWT_CURRENT_KID
docker compose run --rm --no-deps -v "$PWD/.env:/work/.env" --user "$(id -u):$(id -g)" \
  api python -m app.cli create-admin-key --env-file /work/.env    # tam anahtarı bir kez gösterir
```

Admin anahtarını bir parola yöneticisine kaydedin; `.env`'de yalnızca hash'i durur.

İlk açılış:

```bash
docker compose up -d db
docker compose run --rm --no-deps api alembic upgrade head
docker compose run --rm --no-deps api python -m app.cli seed --start "$(TZ=Europe/Istanbul date +%F)"  # 7 başlangıç seti, bugünden itibaren
docker compose up -d
curl -fsS https://<alan-adı>/api/v1/health
```

Yönetici hesabı: sitede normal kayıt olun, sonra rolü veritabanında yükseltin:

```bash
docker compose exec db psql -U gy -d gy -c "UPDATE users SET role='admin' WHERE username='<kullanıcı-adı>';"
```

`/admin` sayfasından taslakları onaylayın; `python -m app.cli generate --days 7` ile
elle üretim de yapılabilir.

## 5. GitHub Actions ile otomatik dağıtım

Depo → **Settings → Secrets and variables → Actions**:

| Tür | Ad | Değer |
| --- | --- | --- |
| Secret | `DEPLOY_HOST` | sunucunun genel IP'si ya da alan adı |
| Secret | `DEPLOY_USER` | `deploy` |
| Secret | `DEPLOY_SSH_KEY` | `gy_deploy` **özel** anahtarının içeriği |
| Secret | `DEPLOY_KNOWN_HOSTS` | kendi bilgisayarınızda `ssh-keyscan -t ed25519 <host>` çıktısı (host anahtarı sabitlenir) |
| Variable | `DEPLOY_ENABLED` | `true` (sunucu hazır olunca) |

İsterseniz **Environments → production** için onay zorunluluğu ekleyin.
Her `main` push'unda CI geçince: amd64 + ARM64 `gunun-yalani-api` ve `gunun-yalani-web` imajları
GHCR'ye gider; sunucuda `pull → alembic upgrade head → up -d` çalışır ve sağlık kontrolü yapılır.

## 6. Yedekleme

1. OCI Console → **Object Storage → Create Bucket** (`gy-backups`, Standard, özel).
   **Lifecycle Policy**: `db/` önekli nesneleri **14 gün** sonra sil.
2. Sunucuda `deploy` kullanıcısıyla OCI CLI'ı kurun ve yalnızca bu bucket'a yazabilen bir
   kullanıcı/API anahtarıyla yapılandırın (`oci setup config`).
3. `.env`: `OCI_BUCKET=gy-backups`.
4. `crontab -e` (deploy kullanıcısı):

```cron
0 3 * * *  /opt/gunun-yalani/backup.sh      >> /opt/gunun-yalani/backups/backup.log 2>&1
0 4 1 * *  /opt/gunun-yalani/rotate-jwt.sh  >> /opt/gunun-yalani/backups/rotate.log 2>&1
```

5. **Ayda bir** geri yükleme testini çalıştırın: `./restore-test.sh` → "BAŞARILI" yazmalı.
   Object Storage'dan indirilmiş bir yedeği de deneyin:
   `oci os object get --bucket-name gy-backups --name db/<dosya> --file /tmp/x.dump && ./restore-test.sh /tmp/x.dump`

**Felaket senaryosu (makine geri alındı):** yeni makine → adım 1–4 → en son yedeği indirip
`docker compose up -d db` sonrası
`docker compose exec -T db pg_restore -U gy -d gy --clean --if-exists --no-owner < yedek.dump`
→ `docker compose up -d`. Hedef süre: 30 dakika.

## 7. İzleme

- [UptimeRobot](https://uptimerobot.com) ücretsiz plan: HTTP(S) monitörü
  `https://<alan-adı>/api/v1/health`, 5 dakika aralık, e-posta uyarısı.
- Loglar: `docker compose logs -f --tail=200 api scheduler` (her servis en fazla 3×10 MB).
- Üretim hattı başarısız olursa ya da yedekte 3'ten az onaylı set kalırsa scheduler Telegram'a
  (ayarlıysa) ve loga uyarı yazar.

## 8. Yayın öncesi kontrol listesi

- [ ] `https://<alan-adı>` açılıyor, sertifika geçerli; `http://` → `https://` yönleniyor
- [ ] [securityheaders.com](https://securityheaders.com) en az **A**
- [ ] `curl -sI https://<alan-adı>/ | grep -i content-security` ve sayfa kaynağında CSP `<meta>`
- [ ] Kayıt, giriş, mühürleme, ertesi sabah açılış çalışıyor
- [ ] `/admin` yalnızca admin rolüyle açılıyor; yedekte ≥ 3 onaylı set var
- [ ] `backup.sh` elle bir kez çalıştırıldı, nesne bucket'ta görünüyor; `restore-test.sh` geçti
- [ ] UptimeRobot yeşil; bütçe uyarısı kurulu
- [ ] KVKK aydınlatma metni (`/kvkk`) yayında ve veri sorumlusu bilgileri dolduruldu
- [ ] 7 günlük kapalı beta: ≥ 20 oyuncu, kandırma oranı (%35–60 hedef) ve hata bildirimleri incelendi

## 9. Telegram botu (isteğe bağlı)

Herkese açık Telegram botu (`python -m app.bot`), veritabanına bağlanmaz; yalnızca kendi API'sinin
herkese açık uçlarını (`GET /api/v1/sets/today`, `GET /api/v1/sets/{date}`, `GET /api/v1/sets?limit=2`)
`read:public` kapsamlı bir API anahtarıyla okur. Bu nedenle admin uyarı botundan (`TELEGRAM_BOT_TOKEN`)
**ayrı** bir bot token'ı kullanır ve Docker Compose'da `bot` profiliyle isteğe bağlı çalışır.

1. **BotFather'dan token alın:** Telegram'da `@BotFather` sohbetinde `/newbot` komutuyla yeni bir bot
   oluşturun ve verilen token'ı `.env` içine `TELEGRAM_PUBLIC_BOT_TOKEN=...` olarak yazın.
2. **`read:public` API anahtarı üretin:** Admin (veya kayıtlı bir) hesapla giriş yapıp
   `POST /api/v1/me/api-keys` ucundan `read:public` kapsamlı bir anahtar oluşturun (anahtar yalnızca
   bir kez gösterilir):

```bash
ACCESS_TOKEN=$(curl -fsS -X POST "https://<alan-adı>/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"<kullanıcı-adı>","password":"<parola>"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -fsS -X POST "https://<alan-adı>/api/v1/me/api-keys" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"telegram-bot","scopes":["read:public"]}'
```

   Dönen `key` değerini `.env` dosyasına `BOT_API_KEY=...` olarak ekleyin.
3. **BotFather'a komut listesini girin:** `@BotFather` sohbetinde `/setcommands` yazın, botunuzu
   seçin ve şu listeyi yapıştırın:

```text
bugun - Bugünün 5 ifadesini göster
dun - Son açılan dosyanın cevabını göster
abone - Her sabah 09.02 günlük duyurusuna abone ol
abonelik_iptal - Günlük duyuru aboneliğini iptal et
yardim - Komutlar ve oyun hakkında bilgi
```

4. **Profil ile başlatın:** Token ve anahtar `.env`'de tanımlı değilken normal `docker compose up -d`
   komutu bot servisini başlatmaz. Botu etkinleştirmek için:

```bash
docker compose --profile bot up -d
docker compose --profile bot logs -f --tail=100 bot
```
