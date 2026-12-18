<script lang="ts">
	import TopBar from '#lib/components/TopBar.svelte';
	import { t } from '#lib/i18n/index.ts';
</script>

<svelte:head>
	<title>{t('kvkk.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<article class="prose-sheet">
			<header class="sheet-head">
				<span class="kicker">{t('kvkk.kicker')}</span>
				<h1 class="title">Kişisel Verilerin Korunması Aydınlatma Metni</h1>
				<p class="meta">Son güncelleme: [YAYIN TARİHİ]</p>
			</header>

			<section class="prose-section">
				<p>
					Bu metin, 6698 sayılı Kişisel Verilerin Korunması Kanunu ("KVKK") madde 10 uyarınca
					<strong>Günün Yalanı</strong> ("Uygulama") kullanıcılarını bilgilendirmek için hazırlanmıştır.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-1">
				<h2 id="kvkk-1">1. Veri sorumlusu</h2>
				<p>[VERİ SORUMLUSUNUN ADI SOYADI / UNVANI]<br />İletişim: [İLETİŞİM E-POSTA ADRESİ]</p>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-2">
				<h2 id="kvkk-2">2. Hangi verileri işliyoruz?</h2>
				<ul class="dossier-list">
					<li>
						<strong>Kullanıcı adı ve parolanın tek yönlü özeti (argon2id)</strong> — hesap açarsanız;
						hesabınıza giriş için.
					</li>
					<li>
						<strong>Misafir kimliği (rastgele bir belirtecin özeti)</strong> — hesapsız oynarsanız;
						aynı gün iki kez oynanmasını önlemek ve sonuçlarınızı göstermek için.
					</li>
					<li>
						<strong>Oyun kayıtları: güven dağılımınız, mühür zamanı, puan</strong> — her oyunda;
						puanlama, seri, kalibrasyon ve sicil istatistikleri için.
					</li>
					<li>
						<strong>Kart başına toplam okuma süresi (saniye)</strong> — ayarlardan kapatmadıysanız;
						"Senin poligrafın" özelliği ve toplu istatistikler için.
					</li>
					<li>
						<strong>Oturum kayıtları: oturum belirtecinin özeti, tarayıcı bilgisi (User-Agent)</strong>
						— giriş yaptığınızda; oturumunuzu güvenle yenilemek ve şüpheli kullanımı fark etmek için.
						Süresi dolan oturum kayıtları en geç 30 gün sonra silinir.
					</li>
					<li>
						<strong>Hata bildirimi metni</strong> — bir kartı bildirirseniz; içeriğin düzeltilmesi
						için.
					</li>
					<li>
						<strong>IP adresi</strong> — her istekte, kısa süreli; güvenlik ve kötüye kullanımı
						önleme (hız sınırı) için. Kalıcı olarak saklanmaz.
					</li>
					<li>
						<strong>Sunucu kayıtları (zaman, istek yolu, durum kodu)</strong> — her istekte; hizmetin
						işletilmesi ve hata ayıklama için. Boyutu sınırlıdır (servis başına en fazla 30 MB),
						eskiyen kayıtlar otomatik silinir.
					</li>
				</ul>
				<p>
					E-posta adresi, gerçek ad, telefon, konum, rehber ya da reklam kimliği
					<strong>toplamıyoruz</strong>. Okuma süresi yalnızca kart başına toplam saniyedir; fare
					hareketi, tuş vuruşu ya da ekran görüntüsü kaydedilmez.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-3">
				<h2 id="kvkk-3">3. Hukuki sebepler</h2>
				<ul class="dossier-list">
					<li>
						Hesap ve oyun verileri: sözleşmenin kurulması ve ifası için gerekli olması (KVKK m.
						5/2-c).
					</li>
					<li>Güvenlik ve oturum kayıtları, IP adresi: veri sorumlusunun meşru menfaati (m. 5/2-f).</li>
					<li>
						Okuma süresi: meşru menfaat (m. 5/2-f); <a href="/sicil">Sicil → Ayarlar</a>'dan
						dilediğiniz zaman kapatabilirsiniz.
					</li>
				</ul>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-4">
				<h2 id="kvkk-4">4. Çerezler ve yerel depolama</h2>
				<p>
					Yalnızca hizmet için zorunlu, <strong>HttpOnly</strong> ve <strong>Secure</strong>
					çerezler kullanılır: oturum yenileme çerezi (<code>gy_refresh</code>, en fazla 7 gün) ve
					misafir çerezi (<code>gy_guest</code>). Tarayıcının yerel deposunda yalnızca tema
					(açık/karanlık) ve okuma süresi tercihi tutulur. Reklam, analitik ya da üçüncü taraf
					çerezi yoktur.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-5">
				<h2 id="kvkk-5">5. Aktarım</h2>
				<p>
					Verileriniz satılmaz ve reklam amacıyla paylaşılmaz. Uygulama, veri sorumlusunun
					kiraladığı bir bulut sunucusunda (Oracle Cloud Infrastructure, [BÖLGE]) barındırılır ve
					yedekler aynı sağlayıcının nesne depolama hizmetinde tutulur; bu nedenle verileriniz yurt
					dışındaki sunucularda işlenebilir (KVKK m. 9). Oyun içerikleri bir yapay zekâ hizmetiyle
					üretilir, ancak bu hizmete <strong>hiçbir kullanıcı verisi gönderilmez</strong>.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-6">
				<h2 id="kvkk-6">6. Saklama süresi</h2>
				<ul class="dossier-list">
					<li>Hesap ve oyun verileri: hesabınız silinene kadar.</li>
					<li>
						Hesabı silmek: <a href="/sicil">Sicil → Ayarlar</a> → "Hesabımı sil". Hesabınız ve ona
						bağlı tüm oyun kayıtları, istatistikler ve oturumlar anında silinir. Silinen veriler en
						fazla <strong>14 gün</strong> içinde yedeklerden de çıkar.
					</li>
					<li>Misafir verileri: son kullanımdan itibaren en fazla 1 yıl.</li>
					<li>Hata bildirimleri: incelendikten sonra en fazla 1 yıl.</li>
				</ul>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-7">
				<h2 id="kvkk-7">7. Haklarınız (KVKK m. 11)</h2>
				<p>
					Kişisel verilerinizin işlenip işlenmediğini öğrenme, bilgi talep etme, amacına uygun
					kullanılıp kullanılmadığını öğrenme, aktarıldığı üçüncü kişileri bilme, eksik ya da
					yanlışsa düzeltilmesini, silinmesini veya yok edilmesini isteme, itiraz etme ve zarara
					uğramanız hâlinde giderilmesini talep etme haklarına sahipsiniz.
				</p>
				<p>
					Başvurularınızı [İLETİŞİM E-POSTA ADRESİ] adresine iletebilirsiniz; en geç
					<strong>30 gün</strong> içinde yanıtlanır. Kişisel Verileri Koruma Kurulu'na şikâyet
					hakkınız saklıdır.
				</p>
			</section>
		</article>
	</main>
</div>

<style>
	.page-shell {
		flex: 1;
		display: flex;
		flex-direction: column;
		overflow-x: clip;
	}

	.desk {
		flex: 1;
		width: 100%;
		max-width: 46rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.prose-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-7) var(--space-6);
	}

	.sheet-head {
		padding-bottom: var(--space-5);
		margin-bottom: var(--space-6);
		border-bottom: 2px solid var(--border-strong);
	}

	.kicker {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.12em;
		color: var(--red-text);
		margin-bottom: 6px;
	}

	.title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.5rem, 4vw, 2rem);
		font-weight: 700;
		line-height: 1.2;
		color: var(--ink);
	}

	.meta {
		margin: var(--space-2) 0 0;
		font-family: var(--font-mono);
		font-size: 0.76rem;
		color: var(--ink-muted);
	}

	.prose-section {
		margin-top: var(--space-6);
		padding-top: var(--space-5);
		border-top: 1px dashed var(--border-hairline);
	}

	.prose-section:first-of-type {
		margin-top: 0;
		padding-top: 0;
		border-top: none;
	}

	h2 {
		margin: 0 0 var(--space-3);
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: 1.22rem;
		font-weight: 600;
		color: var(--ink);
	}

	p {
		margin: 0 0 var(--space-3);
		font-family: var(--font-body);
		font-size: 1.03rem;
		line-height: 1.72;
		color: var(--ink);
	}

	p:last-child {
		margin-bottom: 0;
	}

	a {
		color: var(--blue);
		text-underline-offset: 3px;
	}

	code {
		font-family: var(--font-mono);
		font-size: 0.84em;
		padding: 1px 5px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		border-radius: 2px;
	}

	.dossier-list {
		margin: 0 0 var(--space-3);
		padding-left: 1.25rem;
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
		font-family: var(--font-body);
		font-size: 1rem;
		line-height: 1.66;
		color: var(--ink);
	}

	@media (max-width: 600px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.prose-sheet {
			padding: var(--space-5) var(--space-4);
		}
	}
</style>
