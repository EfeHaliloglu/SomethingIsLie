<script lang="ts">
	import TopBar from '#lib/components/TopBar.svelte';
	import { localeState, t } from '#lib/i18n/index.ts';

	const isEnglish = $derived(localeState.locale === 'en');
</script>

<svelte:head>
	<title>{t('kvkk.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<article class="prose-sheet">
			{#if isEnglish}
				<aside class="en-summary" aria-labelledby="kvkk-en-summary">
					<h2 id="kvkk-en-summary" class="en-summary-title">{t('kvkk.enNoticeTitle')}</h2>
					<p>{t('kvkk.enNoticeIntro')}</p>
					<ul class="dossier-list">
						<li>{t('kvkk.enSummary1')}</li>
						<li>{t('kvkk.enSummary2')}</li>
						<li>{t('kvkk.enSummary3')}</li>
						<li>{t('kvkk.enSummary4')}</li>
						<li>{t('kvkk.enSummary5')}</li>
					</ul>
				</aside>
			{/if}

			<div lang="tr">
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
				<div class="table-wrap">
					<table class="kvkk-table">
						<thead>
							<tr>
								<th scope="col">Veri</th>
								<th scope="col">Ne zaman</th>
								<th scope="col">Neden</th>
							</tr>
						</thead>
						<tbody>
							<tr>
								<td>Kullanıcı adı ve parolanın tek yönlü özeti (argon2id)</td>
								<td>Hesap açarsanız</td>
								<td>Hesabınıza giriş</td>
							</tr>
							<tr>
								<td>Misafir kimliği (rastgele bir belirtecin özeti)</td>
								<td>Hesapsız oynarsanız</td>
								<td>Aynı gün iki kez oynanmasını önlemek, sonuçlarınızı göstermek</td>
							</tr>
							<tr>
								<td>Oyun kayıtları: güven dağılımınız, mühür zamanı, puan</td>
								<td>Her oyunda</td>
								<td>Puanlama, seri, kalibrasyon ve sicil istatistikleri</td>
							</tr>
							<tr>
								<td>Kart başına toplam okuma süresi (saniye)</td>
								<td>Ayarlardan kapatmadıysanız</td>
								<td>"Senin poligrafın" özelliği ve toplu istatistikler</td>
							</tr>
							<tr>
								<td>Oturum kayıtları: oturum belirtecinin özeti, tarayıcı bilgisi (User-Agent)</td>
								<td>Giriş yaptığınızda</td>
								<td>
									Oturumu güvenle yenilemek, şüpheli kullanımı fark etmek; süresi dolan kayıtlar en
									geç 30 gün sonra silinir
								</td>
							</tr>
							<tr>
								<td>Hata bildirimi metni</td>
								<td>Bir kartı bildirirseniz</td>
								<td>İçeriğin düzeltilmesi</td>
							</tr>
							<tr>
								<td>Masa üyelikleri: masa adı, katılma zamanı</td>
								<td>Bir masa kurar ya da katılırsanız</td>
								<td>
									Arkadaş grubu sıralaması. Aynı masadaki üyeler <strong>kullanıcı adınızı</strong>,
									haftalık toplam puanınızı ve o hafta oynadığınız dosya sayısını görür; güven
									dağılımınız ya da okuma süreniz gösterilmez
								</td>
							</tr>
							<tr>
								<td>Telegram sohbet kimliği</td>
								<td>Telegram botunda <code>/abone</code> derseniz</td>
								<td>
									Günlük duyuruyu göndermek; <code>/abonelik_iptal</code> ile ya da botu
									engellediğinizde silinir
								</td>
							</tr>
							<tr>
								<td>IP adresi</td>
								<td>Her istekte, kısa süreli</td>
								<td>Güvenlik ve kötüye kullanımı önleme (hız sınırı); kalıcı olarak saklanmaz</td>
							</tr>
							<tr>
								<td>Sunucu kayıtları (zaman, istek yolu, durum kodu)</td>
								<td>Her istekte</td>
								<td>
									Hizmetin işletilmesi ve hata ayıklama; boyutu sınırlıdır (servis başına en fazla
									30 MB), eskiyen kayıtlar otomatik silinir
								</td>
							</tr>
						</tbody>
					</table>
				</div>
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
						Okuma süresi: meşru menfaat (m. 5/2-f); <a href="/sicil">ayarlardan</a> dilediğiniz
						zaman kapatabilirsiniz.
					</li>
				</ul>
			</section>

			<section class="prose-section" aria-labelledby="kvkk-4">
				<h2 id="kvkk-4">4. Çerezler ve yerel depolama</h2>
				<p>
					Yalnızca hizmet için zorunlu, <strong>HttpOnly</strong> ve <strong>Secure</strong>
					çerezler kullanılır: oturum yenileme çerezi (<code>gy_refresh</code>, en fazla 7 gün) ve
					misafir çerezi (<code>gy_guest</code>). Tarayıcının yerel deposunda yalnızca tema
					(açık/karanlık), ses, dil ve okuma süresi tercihleri tutulur. Reklam, analitik ya da üçüncü
					taraf çerezi yoktur.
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
					<li>
						Masa üyeliği: masadan ayrılana, masa sahibi sizi çıkarana ya da hesabınız silinene
						kadar. Üyesi kalmayan masa silinir.
					</li>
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
			</div>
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

	.en-summary {
		margin-bottom: var(--space-6);
		padding: var(--space-4) var(--space-5);
		background: var(--paper);
		border: 1px solid var(--border-strong);
		border-left: 3px solid var(--blue);
		border-radius: var(--radius);
	}

	.en-summary-title {
		margin: 0 0 var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--blue);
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

	.table-wrap {
		margin: 0 0 var(--space-4);
		overflow-x: auto;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		background: var(--paper);
	}

	.kvkk-table {
		width: 100%;
		border-collapse: collapse;
		font-family: var(--font-body);
		font-size: 0.94rem;
		line-height: 1.55;
		color: var(--ink);
	}

	.kvkk-table th,
	.kvkk-table td {
		padding: var(--space-2) var(--space-3);
		text-align: left;
		vertical-align: top;
		border-bottom: 1px solid var(--border-hairline);
	}

	.kvkk-table thead th {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		background: var(--paper-recessed);
		border-bottom: 1.5px solid var(--border-strong);
	}

	.kvkk-table tbody tr:last-child td {
		border-bottom: none;
	}

	.kvkk-table tbody td:first-child {
		font-weight: 600;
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
