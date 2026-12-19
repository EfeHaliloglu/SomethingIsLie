# Kişisel Verilerin Korunması Aydınlatma Metni

*Son güncelleme: [YAYIN TARİHİ]*

Bu metin, 6698 sayılı Kişisel Verilerin Korunması Kanunu ("KVKK") madde 10 uyarınca
**Günün Yalanı** ("Uygulama") kullanıcılarını bilgilendirmek için hazırlanmıştır.

## 1. Veri sorumlusu

[VERİ SORUMLUSUNUN ADI SOYADI / UNVANI]
İletişim: [İLETİŞİM E-POSTA ADRESİ]

> Bu metin arayüzde `/kvkk` sayfasında (`frontend/src/routes/kvkk/+page.svelte`) gösterilir; değiştirirken ikisini birlikte güncelleyin.

## 2. Hangi verileri işliyoruz?

| Veri | Ne zaman | Neden |
| --- | --- | --- |
| Kullanıcı adı ve parolanın tek yönlü özeti (argon2id) | Hesap açarsanız | Hesabınıza giriş |
| Misafir kimliği (rastgele bir belirtecin özeti) | Hesapsız oynarsanız | Aynı gün iki kez oynanmasını önlemek, sonuçlarınızı göstermek |
| Oyun kayıtları: güven dağılımınız, mühür zamanı, puan | Her oyunda | Puanlama, seri, kalibrasyon ve sicil istatistikleri |
| Kart başına toplam okuma süresi (saniye) | Ayarlardan kapatmadıysanız | "Senin poligrafın" özelliği ve toplu istatistikler |
| Oturum kayıtları: oturum belirtecinin özeti, tarayıcı bilgisi (User-Agent) | Giriş yaptığınızda | Oturumu güvenle yenilemek, şüpheli kullanımı fark etmek; süresi dolan kayıtlar en geç 30 gün sonra silinir |
| Hata bildirimi metni | Bir kartı bildirirseniz | İçeriğin düzeltilmesi |
| Masa üyelikleri: masa adı, katılma zamanı | Bir masa kurar ya da katılırsanız | Arkadaş grubu sıralaması. Aynı masadaki üyeler **kullanıcı adınızı**, haftalık toplam puanınızı ve o hafta oynadığınız dosya sayısını görür; güven dağılımınız ya da okuma süreniz gösterilmez |
| Telegram sohbet kimliği | Telegram botunda `/abone` derseniz | Günlük duyuruyu göndermek; `/abonelik_iptal` ile ya da botu engellediğinizde silinir |
| IP adresi | Her istekte, kısa süreli | Güvenlik ve kötüye kullanımı önleme (hız sınırı); kalıcı olarak saklanmaz |
| Sunucu kayıtları (zaman, istek yolu, durum kodu) | Her istekte | Hizmetin işletilmesi ve hata ayıklama; boyutu sınırlıdır (servis başına en fazla 30 MB), eskiyen kayıtlar otomatik silinir |

E-posta adresi, gerçek ad, telefon, konum, rehber ya da reklam kimliği **toplamıyoruz**.
Okuma süresi yalnızca kart başına toplam saniyedir; fare hareketi, tuş vuruşu ya da ekran
görüntüsü kaydedilmez.

## 3. Hukuki sebepler

- Hesap ve oyun verileri: sözleşmenin kurulması ve ifası için gerekli olması (KVKK m. 5/2-c).
- Güvenlik ve oturum kayıtları, IP adresi: veri sorumlusunun meşru menfaati (m. 5/2-f).
- Okuma süresi: meşru menfaat (m. 5/2-f); ayarlardan dilediğiniz zaman kapatabilirsiniz.

## 4. Çerezler ve yerel depolama

Yalnızca hizmet için zorunlu, **HttpOnly** ve **Secure** çerezler kullanılır: oturum yenileme
çerezi (`gy_refresh`, en fazla 7 gün) ve misafir çerezi (`gy_guest`). Tarayıcının yerel
deposunda yalnızca tema (açık/karanlık), ses, dil ve okuma süresi tercihleri tutulur. Reklam, analitik ya da üçüncü taraf
çerezi yoktur.

## 5. Aktarım

Verileriniz satılmaz ve reklam amacıyla paylaşılmaz. Uygulama, veri sorumlusunun kiraladığı
bir bulut sunucusunda (Oracle Cloud Infrastructure, [BÖLGE]) barındırılır ve yedekler aynı
sağlayıcının nesne depolama hizmetinde tutulur; bu nedenle verileriniz yurt dışındaki
sunucularda işlenebilir (KVKK m. 9). Oyun içerikleri bir yapay zekâ hizmetiyle üretilir, ancak
bu hizmete **hiçbir kullanıcı verisi gönderilmez**.

## 6. Saklama süresi

- Hesap ve oyun verileri: hesabınız silinene kadar.
- Hesabı silmek: Sicil → Ayarlar → "Hesabımı sil". Hesabınız ve ona bağlı tüm oyun kayıtları,
  istatistikler ve oturumlar anında silinir. Silinen veriler en fazla **14 gün** içinde
  yedeklerden de çıkar.
- Misafir verileri: son kullanımdan itibaren en fazla 1 yıl.
- Hata bildirimleri: incelendikten sonra en fazla 1 yıl.
- Masa üyeliği: masadan ayrılana, masa sahibi sizi çıkarana ya da hesabınız silinene kadar. Üyesi kalmayan masa silinir.

## 7. Haklarınız (KVKK m. 11)

Kişisel verilerinizin işlenip işlenmediğini öğrenme, bilgi talep etme, amacına uygun kullanılıp
kullanılmadığını öğrenme, aktarıldığı üçüncü kişileri bilme, eksik ya da yanlışsa düzeltilmesini,
silinmesini veya yok edilmesini isteme, itiraz etme ve zarara uğramanız hâlinde giderilmesini
talep etme haklarına sahipsiniz.

Başvurularınızı [İLETİŞİM E-POSTA ADRESİ] adresine iletebilirsiniz; en geç **30 gün** içinde
yanıtlanır. Kişisel Verileri Koruma Kurulu'na şikâyet hakkınız saklıdır.
