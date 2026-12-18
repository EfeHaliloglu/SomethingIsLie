# Günün Yalanı — Yol haritası

Dec 18, 2026 · @efe

## Özet ve kararlar

Günün Yalanı her sabah 09.00’da beş bilgi yayınlayan bir web oyunu. Bilgilerin biri yapay zekânın gerçek bir bilgiyi ustaca bozarak ürettiği bir yalan. Oyuncu yalanı tahmin etmekle kalmıyor, beş bilgiye 100 “güven puanı” dağıtıyor. Ertesi sabah yalan, gerçeğin ne olduğu ve kaynaklarıyla birlikte açıklanıyor. Arayüzün fikri “Yalan Makinesi”: uygulama bilgileri test ederken seni de bir poligraf gibi ölçüyor.

**İsteklerde yaptığım düzeltmeler**

| İstek | Karar | Neden |
| --- | --- | --- |
| API key’i argon2 ile üret | Anahtar `secrets.token_urlsafe(32)` ile üretilir, veritabanına sadece argon2id **hash**’i yazılır | Argon2 bir şey üretmez, hash’ler. Anahtar kullanıcıya bir kez gösterilir, bir daha görülemez. |
| API key’leri .env’de tut | .env yalnızca sunucu sırlarını tutar (JWT imza anahtarı, veritabanı parolası, LLM API anahtarı, admin anahtarının hash’i). Kullanıcı anahtarları veritabanında hash olarak durur. | Her yeni kullanıcı anahtarında .env’yi düzenleyip sunucuyu yeniden başlatmak ölçeklenmez. |
| 10 dk access token, 7 günlük token haftada bir yenilensin | Access token 10 dk (bellekte). Refresh token 7 gün, httpOnly çerezde. Her kullanımda **döndürülür** (rotation): eski token geçersiz olur, yeni 7 günlük token verilir. Çalınmış bir token ikinci kez kullanılırsa o oturum ailesinin tamamı iptal edilir. | 7 gün boyunca hiç girmeyen oyuncu yeniden giriş yapar, her gün oynayan hiç çıkış görmez. Ek olarak JWT imza anahtarı `kid` ile 30 günde bir döndürülebilir. |
| “Ne kullanıyorduk ücretsiz” veritabanı | Önceki planda veritabanının adı konmamıştı. **PostgreSQL 16, Oracle sunucusunun kendisinde** Docker ile çalışacak. | Supabase’in ücretsiz planı 7 gün etkinlik olmazsa projeyi duraklatıyor ve 500 MB ile sınırlı. Aynı makinedeki Postgres’te sınır yok, gecikme yok, hepsi tek `docker compose up`. Yedekleme bizim işimiz (Faz 6). |
| Sunucu: Oracle Always Free | Ampere A1, **2 OCPU / 12 GB RAM** | Oracle bu sınırı 15 Haziran 2026’da 4 OCPU / 24 GB’tan yarıya indirdi. Plan yeni sınıra göre yapıldı, bu uygulama için fazlasıyla yeterli. |

Tek ücretli parça LLM API’si. İçerik kullanıcı başına değil günde bir kez (hatta haftalık toplu) üretildiği için maliyet kullanıcı sayısından bağımsız ve düşük kalır.

## Oyun mekaniği

Oyunu Wordle’dan ayıran şey güven dağıtımı: “hangisi yalan” değil, “hangisinin yalan olduğundan ne kadar eminsin” ölçülüyor. Bu, gerçek bir eleştirel düşünme becerisi olan kalibrasyonu öğretiyor.

**Günlük döngü**

1. 09.00 (Europe/Istanbul): yeni set yayınlanır, dünkü setin cevabı açılır.
2. Oyuncu beş kartı okur, 100 güven puanını kartlara dağıtır ve mühürler. Mühürden sonra değişiklik yok.
3. Cevap ertesi sabaha kadar gizli kalır. Yalanın hangisi olduğu bilgisi sunucudan istemciye asla gönderilmez, böylece tarayıcıdan hile yapılamaz.
4. Ertesi sabah açılış: yalan damgalanır, yanında “Gerçeği şu:” ile düzeltilmiş hali ve kaynak linkleri durur. Doğru kartlar da kaynaklarıyla gösterilir.

**Puanlama: dürüst olmak en kârlı strateji**

Puan, Brier skorundan türetilir: `puan = 100 × (1 − Σ(pᵢ − yᵢ)² / 2)`. Burada pᵢ bir karta verilen güven oranı, yᵢ o kart yalansa 1, değilse 0. Bu “proper scoring rule” olduğu için oyuncunun en iyi stratejisi gerçekten ne kadar eminse onu girmek.

| Dağıtım | Yalanı bulduysa | Bulamadıysa |
| --- | --- | --- |
| 100 puanın hepsi tek karta | 100 | 0 |
| 60 bir karta, 10’ar diğerlerine | 90 | 40 |
| 20’şer eşit | 60 | 60 |

**Oyuncuya geri dönenler**

- **Senin poligrafın:** Tarayıcı her kartın ekranda odakta kaldığı süreyi ölçer. Mühürden sonra “en çok 3. kartta duraksadın (14 sn)” diye gösterir. Ertesi gün açılışta duraksamanın yalanı gösterip göstermediği söylenir. Sunucuya sadece kart başına toplam saniye gider, ayarlardan kapatılabilir.
- **Kalibrasyon profili:** Zamanla birikir: “%70 emin olduğunda %52 haklı çıkıyorsun, fazla kendinden eminsin.” Uygulamanın asıl “seviye” göstergesi bu.
- **Kandırma oranı:** Açılışta “Bu yalan oyuncuların %63’ünü kandırdı” ve “Günün en yalan gibi duran gerçeği” gösterilir.
- **Seri ve arşiv:** Üst üste oynanan gün sayısı. Geçmiş günler arşivden oynanabilir ama sıralamaya sayılmaz.
- **Masa:** Arkadaşlarla davet koduyla kurulan özel sıralama grubu (Faz 7).
- **Paylaşım kartı:** Cevabı vermeyen bir özet: “Günün Yalanı #42 · 87 puan · kalibrasyon B+”. Paylaşılan link için sunucu Open Graph görseli üretir.

**Oyun günü:** Bir set D günü 09.00’dan D+1 günü 09.00’a kadar oynanır (Europe/Istanbul). D+1 09.00’da açılır. 09.00’dan önce siteye giren oyuncu hâlâ dünkü seti oynar; bütün bu hesap `game/calendar.py` içinde tek yerde durur.

**Hesap:** Kayıt olmadan misafir olarak oynanabilir. Misafir kimliği sahte gönderime karşı korunur: `POST /guests` opak bir misafir token’ı üretir, `HttpOnly` çerezde (`gy_guest`) durur, sunucuda yalnızca SHA-256 hash’i saklanır. Seri, istatistik ve masa için kullanıcı adı + parola ile kayıt; misafir geçmişi hesaba taşınır.

## İçerik motoru

Uygulamanın en kritik parçası burası: dört doğru kartın gerçekten doğru olması gerekiyor. Yoksa uygulama eleştirel düşünme öğretmek yerine yanlış bilgi yayar. Bu yüzden doğru kartlar asla modelin hafızasından gelmez, her biri kaynak metinde kelimesi kelimesine geçen bir alıntıya bağlanır. Yalan da sıfırdan uydurulmaz, gerçek bir bilginin kontrollü bozulmasıdır. Böylece açılışta oyuncuya gerçeği de öğretir.

**Haftalık üretim hattı** (Pazar 22.00’de çalışır, gelecek 7 günün setini hazırlar)

1. **Kaynak toplama:** MediaWiki API ile Türkçe ve İngilizce Vikipedi’den, izinli kategorilerdeki seçkin ve kaliteli maddeler ile “Bunları biliyor muydunuz?” arşivi çekilir. Her kaynak madde URL’si ve revizyon numarası (`oldid`) ile saklanır, link yıllar sonra da aynı metni gösterir.
2. **Gerçek adayları:** LLM madde metninden şaşırtıcı, tek başına anlaşılır, doğrulanabilir iddiaları ve her birinin dayanağı olan alıntıyı JSON olarak çıkarır. **Kod alıntının kaynak metinde birebir geçtiğini kontrol eder.** Geçmiyorsa aday atılır. Modelin uydurma “gerçekleri” bu filtrede kalır.
3. **Yalan üretimi:** Adaylardan biri seçilir. LLM tek bir mutasyon uygular: sayı, tarih, yer, kişi, en’lik (“en büyük” → “en küçük”) ya da neden-sonuç değiştirilir. Çıktı: `lie_text`, `true_text`, `mutation_type`, `why_plausible`.
4. **Çelişki kontrolü:** İkinci bir çağrı yalanı kaynak alıntısıyla karşılaştırır. Sonuç “çelişiyor” değilse (yani yalan yanlışlıkla doğru çıktıysa) yeniden üretilir.
5. **Kör çözücü:** Daha küçük bir model beş kartı cevabı bilmeden çözmeye çalışır. Yalanı yüksek güvenle hemen bulduysa set fazla kolaydır, yalan yeniden üretilir. Çözücünün güveni setin zorluk puanı olarak saklanır.
6. **Çeviri ve üslup:** Kartlar Türkçe yazılır, hepsi aynı uzunluk ve üslupta olur ki yalan biçiminden ele verilmesin (130–180 karakter).
7. **İnsan onayı:** Admin panelinde haftanın setleri görünür: onayla, düzenle, reddet. Onaylanmayan set yayınlanmaz. Yedekte her zaman 3 onaylı set bekler.

**Mutasyon türleri**

| Tür | Gerçek | Yalan |
| --- | --- | --- |
| Sayı | Ahtapotun üç kalbi vardır | Ahtapotun dört kalbi vardır |
| Yer | Lale Hollanda’ya 16. yüzyılda Osmanlı’dan gitti | Lale Osmanlı’ya 16. yüzyılda Hollanda’dan geldi |
| En’lik | Venüs Güneş Sistemi’nin en sıcak gezegenidir | Merkür Güneş Sistemi’nin en sıcak gezegenidir |
| Neden | Flamingolar pembe rengini besinlerindeki karotenoidlerden alır | Flamingolar pembe rengini tüylerindeki bir bakteriden alır |

**Yasak konular:** Sağlık, ilaç ve beslenme; güncel siyaset; yaşayan kişiler; din; savaş, terör ve felaketler; etnik gruplar. Bu alanlarda yazılan bir yalan ekran görüntüsüyle bağlamından koparsa gerçek zarar verebilir. İzinli alanlar: doğa ve hayvanlar, uzay, fizik ve kimya, coğrafya (tartışmasız olanlar), antik ve bilim tarihi, icatlar, dil ve etimoloji, sanat tarihi. Kategori filtresi hem kaynak toplamada hem LLM isteminde uygulanır.

**Yalanın sızmasına karşı:** Her kartın altında küçük bir filigran durur: “Bu kartlardan biri yalan · gununyalani”. Tek bir kartın ekran görüntüsü bile bağlamını taşır. Açılıştan sonra yalan kartı kalıcı olarak damgalanır. Paylaşım kartında hiçbir bilgi metni yer almaz.

**Model:** `LLMProvider` arayüzü arkasında. Varsayılan: üretim için Claude Sonnet 5.5 (`claude-sonnet-5-5`), kör çözücü için Claude Haiku 5.5 (`claude-haiku-5-5`). Model adları `.env`’den değiştirilebilir. Her çağrı JSON şemalı (structured output) yapılır, istemler `prompts/` klasöründe sürümlenir.

## Frontend konsepti: Yalan Makinesi

Arayüz bir yapay zekâ uygulaması gibi değil, 1970’lerden kalma bir poligraf laboratuvarı gibi görünür: krem rengi milimetrik kağıt, mürekkep, kauçuk mühür ve sürekli çizen bir iğne. Oyuncu kartları sorgular, iğne de oyuncuyu. Arayüzde hiçbir yerde “AI ile güçlendirilmiştir” rozeti, mor gradyan, cam efekti ya da emoji yok.

**Görsel dil**

| Öğe | Karar |
| --- | --- |
| Zemin | Krem poligraf kağıdı `#F2EDE3`, üzerinde soluk kırmızı milimetrik ızgara, hafif kağıt dokusu (SVG `feTurbulence`) |
| Mürekkep | Metin `#1B1A17`. Tek vurgu: poligraf kırmızısı `#C8312B`. Oyuncunun kendi işaretleri: tükenmez mavisi `#2D4B8E` |
| Karanlık mod | “Karanlık oda”: is rengi zemin `#16150F`, ızgara kehribar, kırmızı aynı kalır |
| Yazı tipleri | Başlıklar Fraunces (değişken, opsz ekseniyle), kart metni Newsreader, cihaz etiketleri ve sayılar IBM Plex Mono. Üçü de Türkçe karakterleri destekler, sunucudan kendimiz servis ederiz |
| Hareket | Fiziksel ve ağırlıklı: mühür düşer ve sekmez, kağıt yırtılır, mürekkep yayılır. `prefers-reduced-motion` açıksa tüm animasyonlar sabit hallerine döner |

**İmza öğe: canlı iğne.** Ekranın üstünde soldan sağa sürekli akan bir poligraf şeridi var (canvas, 60 fps). İğnenin titremesi oyuncunun davranışına bağlı: imleç ya da kaydırma hızı arttıkça çizgi sert sapmalar yapar, bir kartta durunca sakinleşir. Her kart okunurken o kartın çizgisi ayrı kaydedilir. Mühürden sonra her kartın altında o kartı okurken çizilen kısa şerit belirir: oyuncu kendi tereddüdünü görür.

**Kartlar: tanık ifadeleri.** Beş kart “İfade No. 1–5” olarak numaralanır. Her biri hafif eğik, ataşlı bir kağıt parçası. Yanında dikey bir mürekkep göstergesi durur.

**Güven dağıtma: mürekkep hokkası.** Ekranın altında 100 birimlik bir hokka var. Bir kartı basılı tuttukça hokkadan o karta kırmızı mürekkep akar, kartın kenarından içeri yayılır (canvas metaball). Çift dokunuş mürekkeği geri alır. Klavyede kart seçilip ok tuşlarıyla ±5 verilir, ekran okuyucu her kartın yüzdesini okur. Hokka boşalmadan mühür butonu kilitli kalır.

**Mühürleme anı.** Büyük bir kauçuk damga yukarıdan iner: “MÜHÜRLENDİ · 18.12.2026”. Ekran bir kez hafifçe sarsılır, damganın mürekkebi kağıda biraz yayılır. Ardından “Senin poligrafın” özeti gelir.

**Açılış (ertesi sabah).** Dünkü dosya bir zarftan çıkar gibi açılır. Yalan kartının üstüne kırmızı “YALAN” damgası iner, kart tırtıklı bir kenarla ikiye yırtılır (SVG clip-path) ve altından “Gerçeği:” kartı görünür. Doğru kartlar mavi bir “DOĞRU” mührü ve dipnot gibi kaynak linkleri alır. En son kandırma oranı bir ibreli gösterge gibi doluyor.

**Sicil dosyası (profil).** Manila bir klasör. İçinde kalibrasyon eğrisi el çizimi gibi duran bir grafik: köşegen mükemmel kalibrasyon, oyuncunun noktaları mavi tükenmezle işaretli. Seri, ortalama puan ve “en çok kandığın mutasyon türü” (örn. “sayılara kolay kanıyorsun”) bir dava dosyası sayfası gibi dizilir.

**Ekranlar**

| Ekran | Yol | İçerik |
| --- | --- | --- |
| Bugün | `/` | Canlı iğne, beş ifade, mürekkep hokkası, mühür |
| Açılış | `/dosya/{tarih}` | Dünkü setin cevabı, kaynaklar, kandırma oranı |
| Sicil | `/sicil` | Kalibrasyon eğrisi, seri, istatistikler |
| Arşiv | `/arsiv` | Geçmiş dosyalar takvimi, puansız oynama |
| Masa | `/masa/{kod}` | Arkadaş grubu sıralaması |
| Arka oda | `/arka-oda` | Bilgilerin nasıl üretildiğini dürüstçe anlatan sayfa: kaynaklar, mutasyon, insan onayı |
| Giriş / kayıt | `/giris` | Kullanıcı adı + parola, misafir geçmişini taşıma |
| Admin | `/admin` | Set onay paneli; süs yok, sade tablo |

**İlk izlenim:** Karşılama ekranı ya da tanıtım turu yok. Yeni gelen doğrudan bugünün beş ifadesini görür, ilk kartın üstünde tek satır durur: “Biri yalan. Hangisi?”

**Ses:** İğne tıkırtısı, mürekkep akışı ve damga sesi. Varsayılan olarak kapalı, sağ üstteki küçük bir anahtarla açılır.

## Mimari ve teknoloji yığını

Uygulama tek bir sunucuda dört konteynerden oluşur. Kullanıcı istekleri sadece Caddy ve FastAPI’ye uğrar; LLM ve Vikipedi’ye yalnızca haftalık içerik hattı gider, yani oyuncu sayısı artsa da dış API trafiği artmaz.

*Diagram: Tek makinede dört konteyner; dışarıya yalnızca içerik hattı çıkar (sistem mimarisi · 4 konteyner, 4 dış servis)*

Okun yönü veri akışını gösterir. Scheduler hem zamanlanmış işleri hem içerik üretimini yürütür; API’yi bloke etmesin diye ayrı bir konteynerdir.

| Katman | Seçim | Neden |
| --- | --- | --- |
| Backend | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 async, Alembic, paket yönetimi `uv` | Senin istediğin FastAPI; async yapı tek makinede yeterli eşzamanlılık sağlar |
| Kimlik | PyJWT, argon2-cffi, slowapi | Hafif, iyi bakılan kütüphaneler; hazır auth çerçevesine bağımlılık yok |
| Zamanlama | APScheduler (Europe/Istanbul) | Ayrı bir kuyruk sistemi (Celery, Redis) gerektirmez |
| LLM | `anthropic` SDK, `LLMProvider` arayüzü arkasında | Sağlayıcı değiştirmek tek dosyalık iş |
| Frontend | SvelteKit (adapter-static) + TypeScript, GSAP, canvas, kendi CSS token’larımız | Küçük paket, yerleşik geçiş animasyonları; ağır animasyonlu tek sayfalık bir oyun için uygun. Hazır UI kiti yok |
| Paylaşım görseli | Pillow + projenin yazı tipleri | Open Graph PNG’leri sunucuda, dış servis olmadan |
| Test | pytest, httpx AsyncClient, testcontainers (Postgres), Playwright (uçtan uca) | Gerçek veritabanıyla test, sahte DB yok |
| Altyapı | Docker Compose, Caddy, GitHub Actions, GHCR | Tek komutla kurulum, otomatik HTTPS |

## Güvenlik

Parolalar ve API anahtarları argon2id ile hash'lenir. Oturum, 10 dakikalık access JWT ile her kullanımda dönen 7 günlük refresh token üzerine kurulur. Sırlar sadece .env'de durur, .env asla repoya girmez.

**Token'lar**

|  | Access token | Refresh token |
| --- | --- | --- |
| Biçim | JWT (PyJWT, HS256) | Opak rastgele 256 bit (`secrets.token_urlsafe(32)`), JWT değil |
| Ömür | 10 dakika | 7 gün, her kullanımda yenisi verilir |
| Nerede durur | Frontend'de sadece bellekte (JS değişkeni), localStorage'da asla | `HttpOnly; Secure; SameSite=Strict; Path=/api/auth` çerez |
| Sunucuda | Saklanmaz, imzayla doğrulanır | SHA-256 hash'i `refresh_tokens` tablosunda (`family_id`, `expires_at`, `used_at`, `revoked_at`) |
| İçerik | `sub`, `role`, `iat`, `exp`, `jti`, başlıkta `kid` | — |

Refresh token yüksek entropili rastgele bir değer olduğu için SHA-256 yeterli. Argon2 parolalar gibi tahmin edilebilir değerler için gerekli.

**Yenileme akışı**

1. Frontend access token'ın süresi dolmadan yaklaşık 9. dakikada (ya da bir 401 alınca) `POST /api/auth/refresh` çağırır. Çerez otomatik gider.
2. Sunucu token'ı bulur. Geçerliyse `used_at` işaretlenir, aynı ailede yeni bir refresh token (yeni 7 gün) ve yeni access token döner.
3. **Tekrar kullanım tespiti:** Daha önce kullanılmış bir refresh token gelirse token çalınmış sayılır. O ailedeki tüm token'lar iptal edilir, kullanıcı her cihazda yeniden giriş yapar.
4. Çıkış mevcut aileyi iptal eder. "Tüm cihazlardan çık" kullanıcının bütün ailelerini iptal eder.
5. **İmza anahtarı dönüşü:** `.env`'de birden fazla anahtar `kid` ile tutulur. Yeni token'lar güncel anahtarla imzalanır, eski anahtar 10 dakika daha doğrulamada kabul edilir. `python -m app.cli rotate-jwt-key` 30 günde bir sunucu cron'u (`deploy/rotate-jwt.sh`) ile çalışır; `.env` konteyner oluşturulurken okunduğu için ardından `api` ve `scheduler` `docker compose up -d --force-recreate` ile yeniden oluşturulur (scheduler konteyneri bunu kendisi yapamadığı için bu iş scheduler'da değil).

**Parolalar:** `argon2-cffi` `PasswordHasher` (argon2id). Parametreler sunucuda bir hash yaklaşık 200 ms sürecek şekilde ayarlanır. `check_needs_rehash` ile parametreler zamanla yükseltilir.

**API anahtarları**

- Biçim: `gy_live_<8 karakter önek>_<43 karakter sır>`. Önek veritabanında düz metin ve indeksli, sır yalnızca argon2id hash'i olarak saklanır.
- Doğrulama: `X-API-Key` başlığındaki önekle satır bulunur, sonra hash doğrulanır. Argon2 her istekte 200 ms süreceği için doğrulanmış anahtar 5 dakika bellekte önbelleklenir.
- Yetki kapsamları: `read:public` (bugünün seti ve arşiv, açılmamış cevap hariç; ileride Telegram/Discord botu için) ve `admin` (set onayı, üretimi tetikleme).
- Anahtar üretildiği anda bir kez gösterilir. Listede sadece önek, oluşturulma ve son kullanım tarihi görünür, iptal edilebilir.
- İlk admin anahtarı: `python -m app.cli create-admin-key` anahtarı ekrana bir kez basar ve hash'ini `.env` dosyasına `ADMIN_API_KEY_HASH` olarak yazar.

**.env ve git**

```
# .env (repoda YOK)
APP_ENV=production
DATABASE_URL=postgresql+asyncpg://gy:<parola>@db:5432/gununyalani
POSTGRES_PASSWORD=<güçlü parola>
JWT_KEYS={"k2":"<64 bayt base64>","k1":"<eski>"}
JWT_CURRENT_KID=k2
ACCESS_TOKEN_MINUTES=10
REFRESH_TOKEN_DAYS=7
ADMIN_API_KEY_HASH=$argon2id$v=19$m=65536,t=3,p=4$...
ANTHROPIC_API_KEY=<anahtar>
PUBLIC_ORIGIN=https://gununyalani.example
```

- Repoda yalnızca değerleri boş `.env.example` bulunur. `.gitignore`: `.env`, `.env.*`, `!.env.example`, `backups/`, `*.pem`.
- `pre-commit` ile `gitleaks` kancası: yanlışlıkla bir sır commit'lenirse commit engellenir.
- Ayarlar `pydantic-settings` ile okunur, eksik değişken varsa uygulama açılmaz.

**Diğer önlemler**

- Hız sınırı (`slowapi`): giriş 5/dk/IP, kayıt 3/saat/IP, refresh 30/saat, cevap gönderme 10/dk.
- Frontend ve API aynı alan adından servis edilir, CORS kapalı kalır.
- Caddy güvenlik başlıkları: sıkı CSP (`default-src 'self'`), HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`.
- Cevap anahtarı (`lie_index`) yayın saatinden önce hiçbir uç noktada dönmez. Bunu doğrulayan ayrı bir test yazılır.

## Veritabanı şeması

PostgreSQL 16, SQLAlchemy 2.0 (async) + asyncpg, şema değişiklikleri Alembic migration’larıyla. Kimlikler UUID v7 (zamana göre sıralı), tüm zamanlar `timestamptz`.

| Tablo | Önemli sütunlar | Not |
| --- | --- | --- |
| `users` | `id`, `username` (citext, unique), `password_hash`, `role` (player / admin), `polygraph_opt_in`, `created_at`, `last_login_at` | E-posta toplanmıyor; ileride parola sıfırlama gerekirse eklenir |
| `guests` | `id`, `token_hash` (unique), `created_at`, `merged_into_user_id` | Misafir kayıt olunca geçmişi kullanıcıya taşınır |
| `refresh_tokens` | `id`, `user_id`, `family_id`, `token_hash` (unique), `expires_at`, `used_at`, `revoked_at`, `user_agent` | Rotation ve tekrar kullanım tespiti buradan |
| `api_keys` | `id`, `user_id`, `name`, `prefix` (unique), `key_hash`, `scopes` (text\[\]), `last_used_at`, `revoked_at` | Sır asla saklanmaz |
| `sources` | `id`, `lang`, `title`, `url`, `oldid`, `fetched_at` | Vikipedi revizyonu sabitlenir |
| `daily_sets` | `id`, `number` (int, unique; paylaşımdaki “#42”), `publish_date` (date, unique), `status` (draft / approved / published / revealed / rejected), `lie_position`, `difficulty`, `approved_by`, `approved_at` | `lie_position` sadece açılıştan sonra API’den döner |
| `cards` | `id`, `set_id`, `position` (1–5), `text`, `is_lie`, `true_text`, `source_id`, `source_quote`, `mutation_type`, `category` | `true_text` sadece yalan kartta dolu |
| `submissions` | `id`, `set_id`, `user_id` veya `guest_id`, `confidences` (smallint\[5\]), `dwell_ms` (int\[5\], opsiyonel), `score`, `submitted_at` | CHECK: güvenlerin toplamı 100; set başına kişi başı tek kayıt; puan açılışta hesaplanır |
| `tables` + `table_members` | `id`, `code` (unique), `name`, `owner_id` / `table_id`, `user_id`, `joined_at` | Masa (arkadaş grubu) özelliği |
| `card_reports` | `id`, `card_id`, `user_id` veya `guest_id`, `reason` (text, ≤500), `status` (open / accepted / dismissed), `created_at` | “Hata bildir” düğmesi; admin panelinde listelenir |
| `generation_runs` | `id`, `started_at`, `finished_at`, `status`, `log` (jsonb), `tokens_in`, `tokens_out` | Üretim hattının geçmişi ve maliyet takibi |

İstatistikler (kalibrasyon kovaları, seri, kandırma oranı) açılış anında hesaplanıp `user_stats` ve `set_stats` tablolarına yazılır, her sayfa açılışında yeniden hesaplanmaz.

## API uç noktaları

Tüm uçlar `/api/v1` altında. FastAPI’nin OpenAPI şeması `/api/docs` adresinde, üretimde sadece admin’e açık.

| Yöntem | Yol | Yetki | Ne yapar |
| --- | --- | --- | --- |
| POST | `/auth/register` | herkes | Kullanıcı adı + parola ile kayıt, varsa misafir geçmişini taşır |
| POST | `/auth/login` | herkes | Access token döner, refresh çerezini yazar |
| POST | `/auth/refresh` | refresh çerezi | Token döndürür, yeni access token döner |
| POST | `/auth/logout` | access | Mevcut oturum ailesini iptal eder |
| POST | `/auth/logout-all` | access | Kullanıcının tüm oturumlarını iptal eder |
| POST | `/guests` | herkes | Misafir kimliği oluşturur |
| GET | `/sets/today` | herkes | Bugünün beş kartı, cevapsız; oyuncu oynadıysa kendi dağılımı |
| POST | `/sets/today/submission` | access veya misafir | Güven dağılımını ve opsiyonel duraksama sürelerini mühürler |
| GET | `/sets/{date}` | herkes | Geçmiş set; açıldıysa cevap, gerçek metin, kaynaklar, kandırma oranı |
| GET | `/sets` | herkes | Arşiv listesi (sayfalı) |
| GET | `/me/stats` | access | Kalibrasyon kovaları, seri, mutasyon türüne göre başarı |
| PATCH | `/me` | access | Ayarlar (`polygraph_opt_in`) |
| DELETE | `/me` | access | Hesabı ve tüm verisini siler (KVKK) |
| POST | `/sets/{date}/cards/{position}/report` | access veya misafir | “Hata bildir” |
| GET / POST / DELETE | `/me/api-keys` | access | Kişisel `read:public` anahtarlarını listele, üret, iptal et |
| POST | `/tables` · `/tables/{code}/join` | access | Masa kur, masaya katıl |
| GET | `/tables/{code}` | access (üye) | Masanın haftalık sıralaması |
| GET | `/share/{date}/{submission_id}.png` | herkes | Paylaşım için Open Graph görseli (cevapsız) |
| GET | `/admin/sets` | admin | Onay bekleyen setler |
| PATCH | `/admin/sets/{id}` | admin | Kartı düzenle, onayla, reddet |
| GET / PATCH | `/admin/reports` | admin | Hata bildirimlerini listele, kabul et / reddet |
| POST | `/admin/generate` | admin (API key) | Üretim hattını elle tetikler |
| GET | `/health` | herkes | Uygulama ve veritabanı durumu |

## Sunucu ve dağıtım

Her şey tek bir Oracle Ampere A1 makinesinde, Docker Compose ile çalışır. Kod GitHub’da durur, GitHub Actions imajları derleyip sunucuya dağıtır.

**Makine:** `VM.Standard.A1.Flex`, 2 OCPU, 12 GB RAM, Ubuntu 24.04 (ARM64), 50 GB boot volume. Always Free makineler yalnızca hesabın ana bölgesinde (home region) açılabiliyor. “Out of host capacity” hatası alınırsa başka bir availability domain denenir ya da bir süre sonra tekrar denenir. İmajlar ARM64 için derlenmeli.

**Konteynerler**

| Servis | İmaj | Görevi |
| --- | --- | --- |
| `caddy` | caddy:2 | Otomatik HTTPS (Let’s Encrypt), derlenmiş frontend’i servis eder, `/api` isteklerini API’ye yönlendirir, güvenlik başlıkları |
| `api` | kendi imajımız | FastAPI, gunicorn + 2 uvicorn worker |
| `scheduler` | aynı imaj, farklı komut | APScheduler (Europe/Istanbul): 09.00 yayın ve açılış istatistikleri, Pazar 22.00 haftalık üretim, 12.00 yedek set kontrolü. Tüm işler tekrar çalıştırılabilir (idempotent). Gece 03.00 veritabanı yedeği sunucu cron'unda (`deploy/backup.sh`) çalışır: `pg_dump` ve OCI CLI scheduler imajında yok |
| `db` | postgres:16 | Veri `pgdata` volume’ünde, port dışarı açılmaz |

**Alan adı:** HTTPS için bir alan adı şart. Ücretsiz seçenek DuckDNS alt alan adı (`gununyalani.duckdns.org`). Kalıcı bir ürün için yıllık ucuz bir `.com` daha iyi görünür.

**Sunucu kurulumu**

1. OCI Security List’te 80 ve 443 portlarını aç. Oracle’ın Ubuntu imajında ayrıca `iptables` kuralları portları kapatır, onları da aç (sık yapılan hata).
2. SSH sadece anahtarla, parola ile giriş ve root girişi kapalı. `fail2ban` ve `unattended-upgrades` kurulu.
3. Docker ve Compose eklentisini kur, `deploy` adlı bir kullanıcı oluştur.
4. `.env` dosyasını sunucuda elle oluştur (`chmod 600`), repodan gelmez.

**Boşta kalma riski:** Oracle, 7 gün boyunca 95. yüzdelik CPU kullanımı %20’nin altında kalan Always Free makineleri “boşta” sayıp geri alabiliyor. Az ziyaretçisi olan bu uygulama kolayca o sınırın altında kalır. Önlem: hesabı Pay As You Go’ya yükseltmek (Always Free kaynaklar ücretsiz kalmaya devam eder, bir bütçe uyarısı kurulur) ve her ihtimale karşı yedekleri makinenin dışında tutmak. Sahte CPU yükü üreten scriptler önerilmez.

**Yedekleme:** Her gece `pg_dump` alınır, sıkıştırılıp OCI Object Storage’a yüklenir, 14 gün saklanır. Ayda bir yedeğin gerçekten geri yüklenebildiği boş bir veritabanında test edilir.

**CI/CD (GitHub Actions)**

1. Her push: `ruff`, `mypy`, `pytest` (testcontainers ile gerçek Postgres), frontend `svelte-check` ve derleme.
2. `main` dalı: `docker buildx` ile ARM64 imajı derlenip GitHub Container Registry’ye gönderilir.
3. SSH ile sunucuda: `docker compose pull && docker compose run --rm api alembic upgrade head && docker compose up -d`.

**İzleme:** `/health` uç noktası UptimeRobot’un ücretsiz planıyla 5 dakikada bir kontrol edilir. Docker logları boyut sınırlı döndürülür. Üretim hattı başarısız olursa ya da yedekte 3’ten az onaylı set kalırsa admin’e e-posta veya Telegram bildirimi gider.

## Fazlar

Yol haritası sekiz fazdan oluşur. Her fazın sonunda bir kapı var: kabul kriteri geçmeden bir sonraki faza başlanmaz. İlk hedef F6 sonundaki kapalı beta. Tarih verilmedi, sıra ve bağımlılıklar sabit.

*Diagram: Yedi kapı: kabul kriteri geçmeden sonraki faza başlanmaz (fazlar ve kapılar · 8 faz, 7 kapı)*

Backend (F1–F3) arayüzden önce gelir ama F2 bitince F4 paralel başlayabilir: F2’nin elle girilmiş setleri arayüz geliştirmek için yeterli.

### F0 · Temel

- [ ] Monorepo, `backend/` (uv) ve `frontend/` (SvelteKit) iskeletleri
- [ ] Geliştirme için `docker-compose.yml`: api, db, frontend dev sunucusu
- [ ] `.env.example`, `.gitignore`, `pre-commit` + `gitleaks`
- [ ] CI: ruff, mypy, pytest, svelte-check

### F1 · Kimlik ve güvenlik

- [ ] `users`, `guests`, `refresh_tokens`, `api_keys` modelleri ve ilk migration
- [ ] Argon2id parola hash’leme, kayıt ve giriş
- [ ] `kid`’li JWT üretimi ve doğrulaması, 10 dk ömür
- [ ] Refresh token rotation, tekrar kullanım tespiti, çıkış ve tüm cihazlardan çıkış
- [ ] API anahtarı üretme, doğrulama, önbellek, kapsamlar; `create-admin-key` ve `rotate-jwt-key` komutları
- [ ] Hız sınırları ve tüm bunların testleri

### F2 · Oyun çekirdeği

- [ ] `sources`, `daily_sets`, `cards`, `submissions` modelleri
- [ ] Elle yazılmış 7 setlik başlangıç verisi (seed)
- [ ] `/sets/today` (cevapsız) ve mühürleme uç noktası, toplam=100 doğrulaması
- [ ] Brier puanlaması, açılış işi, `user_stats` ve `set_stats`
- [ ] “Cevap yayından önce sızmaz” testi
- [ ] “Hata bildir” ucu, `PATCH /me` ve `DELETE /me`

### F3 · İçerik motoru

- [ ] Vikipedi istemcisi (kategori filtresi, `oldid` sabitleme)
- [ ] Gerçek çıkarma ve birebir alıntı kontrolü
- [ ] Mutasyon, çelişki kontrolü, kör çözücü, zorluk puanı
- [ ] `generation_runs` kaydı ve token takibi
- [ ] Admin onay uçları, hata bildirimleri listesi ve sade admin sayfası
- [ ] Pazar 22.00 işi ve “yedekte 3’ten az set” uyarısı

### F4 · Yalan Makinesi arayüzü

- [ ] `tokens.css`, yazı tipleri, kağıt dokusu, karanlık oda modu
- [ ] `Needle` (canlı iğne), `InkWell` (mürekkep hokkası), `Stamp`, `TearReveal` bileşenleri
- [ ] Bugün ve Açılış ekranları
- [ ] API istemcisi: bellekte token, sessiz yenileme, misafir akışı
- [ ] Klavye kullanımı, ekran okuyucu metinleri, `prefers-reduced-motion`

### F5 · Sicil ve paylaşım

- [ ] Sicil ekranı ve kalibrasyon eğrisi
- [ ] Arşiv takvimi ve puansız oynama
- [ ] Open Graph paylaşım görselleri
- [ ] Arka oda sayfası

### F6 · Yayın

Kod tarafındaki her şey (üretim Compose, Caddyfile, deploy iş akışı, yedek scripti, kurulum rehberi `docs/DEPLOY.md`) repoda hazırlanır. Oracle hesabı, alan adı ve beta oyuncuları proje sahibinin elinde; o adımlar rehberle birlikte ona bırakılır.

- [ ] Oracle makinesi, portlar, SSH sertleştirme, Pay As You Go ve bütçe uyarısı
- [ ] Alan adı, Caddy, üretim Compose dosyası
- [ ] Deploy iş akışı (ARM64 imaj, GHCR, SSH)
- [ ] Gece yedeği ve ilk geri yükleme testi
- [ ] UptimeRobot, KVKK aydınlatma metni
- [ ] 7 günlük kapalı beta, en az 20 oyuncu, kandırma oranı ve hata bildirimleri incelenir

### F7 · Sonrası

- [ ] Masa (arkadaş grubu sıralaması)
- [ ] `read:public` anahtarıyla Telegram botu
- [ ] Ses efektleri
- [ ] İngilizce sürüm

## Riskler ve önlemler

En büyük risk teknik değil: doğru diye sunulan bir kartın aslında yanlış çıkması. O yüzden ilk sıradaki önlemler içerik kalitesiyle ilgili.

| Risk | Etkisi | Önlem |
| --- | --- | --- |
| “Doğru” bir kart aslında yanlış | Uygulama yanlış bilgi yayar, güven kaybolur | Kaynakta birebir alıntı kontrolü, insan onayı, her kartta “Hata bildir” düğmesi. Doğrulanan hata için setin altında açık bir düzeltme notu yayınlanır ve puanlar yeniden hesaplanır |
| Yalan biçiminden belli oluyor (daha uzun, daha kesin, daha süslü) | Oyun sıkıcılaşır | Aynı uzunluk ve üslup kuralı, kör çözücü, kandırma oranı takibi. Hedef: yalan oyuncuların %35–60’sını kandırsın |
| Yalan ekran görüntüsüyle bağlamından kopar | Gerçek dünyada yanlış bilgi | Kart filigranı, yasak konular listesi, açılışta kalıcı “YALAN” damgası |
| Oracle makineyi boşta sayar ya da kapatır | Site kapanır | Pay As You Go hesap, makine dışında yedek, Compose ile 30 dakikada yeniden kurulum |
| LLM API kesintisi ya da maliyet artışı | Yeni set üretilemez | Haftalık toplu üretim, en az 3 onaylı yedek set, `generation_runs` ile token takibi, API tarafında aylık harcama limiti |
| Vikipedi lisansı (CC BY-SA) | Lisans ihlali | Açılışta her kartın kaynağına link ve atıf, Arka oda sayfasında lisans açıklaması |
| Canlı iğne ve mürekkep animasyonu eski telefonlarda takılır | Kötü ilk izlenim | Kare hızı düşünce 30 fps’e ve basit çizime geçiş, `prefers-reduced-motion` desteği, canvas’ı görünmezken durdurma |
| Duraksama süresi kişisel veri sayılabilir | KVKK uyumu | Sadece kart başına toplam saniye, ayarlardan kapatılabilir, KVKK aydınlatma metni, hesap silinince tüm veriler silinir |
| Çoklu hesapla sıralama şişirme | Adaletsiz sıralama | Kayıt ve cevap hız sınırları, sıralama sadece kayıtlı ve en az 7 gün oynamış hesaplar için |

## Klasör yapısı ve kodlama ajanı için notlar

Tek bir monorepo. Bu belge Markdown olarak dışa aktarılıp repoya `docs/ROADMAP.md` olarak konabilir ve kodlama ajanına verilebilir.

```
gunun-yalani/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI uygulaması, router kayıtları
│   │   ├── config.py          # pydantic-settings, .env okuma
│   │   ├── db.py              # async engine, session
│   │   ├── models/            # SQLAlchemy modelleri
│   │   ├── schemas/           # Pydantic istek/yanıt şemaları
│   │   ├── api/               # auth, sets, me, tables, admin, share
│   │   ├── security/          # jwt.py, passwords.py, api_keys.py, deps.py
│   │   ├── game/              # scoring.py, stats.py, calendar.py
│   │   ├── content/           # wiki.py, extract.py, mutate.py, verify.py, pipeline.py
│   │   ├── llm/               # provider.py, anthropic_provider.py
│   │   ├── scheduler.py       # APScheduler işleri
│   │   └── cli.py             # create-admin-key, rotate-jwt-key, generate
│   ├── prompts/               # sürümlü LLM istemleri
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml         # uv ile yönetilir
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── routes/            # +page.svelte dosyaları (Bugün, Dosya, Sicil, Arşiv, Masa, Arka oda)
│   │   ├── lib/instruments/   # Needle.svelte, InkWell.svelte, Stamp.svelte, TearReveal.svelte
│   │   ├── lib/api/           # fetch sarmalayıcı, token yenileme
│   │   └── lib/styles/        # tokens.css (renkler, tipografi, aralıklar)
│   └── static/fonts/
├── deploy/
│   ├── docker-compose.yml
│   ├── Caddyfile
│   └── backup.sh
├── .github/workflows/        # ci.yml, deploy.yml
├── .env.example
├── .gitignore
└── .pre-commit-config.yaml
```

**Ajana kurallar**

- Her faz ayrı bir dalda yapılır ve fazdaki kabul kriterleri geçmeden bir sonraki faza geçilmez.
- Önce test: puanlama, token dönüşü, tekrar kullanım tespiti ve “cevap yayından önce sızmaz” testleri kodlardan önce yazılır.
- Sırlar asla koda, loglara ya da test fikstürlerine yazılmaz. Testler kendi geçici anahtarlarını üretir.
- LLM çağrıları testlerde gerçek API’ye gitmez, kayıtlı yanıtlarla (fixture) taklit edilir.
- Frontend’de hazır bileşen kütüphanesi (Tailwind UI, shadcn, Material) kullanılmaz. Görsel dil `tokens.css` ve enstrüman bileşenlerinden gelir. Hareket için GSAP ve canvas.
- Arayüz metinleri Türkçe ve kısa. Her metin `src/lib/i18n/tr.json` içinde durur, ileride başka dil eklenebilsin.
- Erişilebilirlik: tüm etkileşimler klavyeyle yapılabilir, kontrast WCAG AA, animasyonlar `prefers-reduced-motion`’a uyar.

## Kaynaklar

- [Oracle Cloud: Always Free Resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm): ana bölge kuralı, kapasite hatası, boşta kalan makinelerin geri alınması
- [InfoQ: Oracle Cloud free tier limits (Temmuz 2026)](https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/): Ampere A1 sınırının 2 OCPU / 12 GB’a düşmesi
- [Supabase: Project Pausing](https://supabase.com/docs/guides/platform/free-project-pausing): ücretsiz projelerin 7 gün sonra duraklatılması
