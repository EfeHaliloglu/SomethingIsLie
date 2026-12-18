<script lang="ts">
	import TopBar from '#lib/components/TopBar.svelte';
	import { t } from '#lib/i18n/index.ts';
</script>

<svelte:head>
	<title>{t('backroom.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<article class="prose-sheet">
			<header class="sheet-head">
				<span class="kicker">{t('backroom.kicker')}</span>
				<h1 class="title">{t('backroom.heading')}</h1>
				<p class="lead">
					Günün Yalanı'nda her gün beş ifade görürsün: dördü gerçek, biri yalan. Yanlış bilgi
					yaymamak için bu beş kartın nasıl toplandığını, nasıl denetlendiğini ve nasıl
					puanlandığını açıkça yazıyoruz.
				</p>
			</header>

			<section class="prose-section" aria-labelledby="sec-sources">
				<h2 id="sec-sources">1. Kaynak: Vikipedi'nin sabit revizyonları</h2>
				<p>
					İçerik havuzu MediaWiki API aracılığıyla Türkçe ve İngilizce Vikipedi'nin izinli
					kategorilerindeki seçkin ve kaliteli maddeleri ile "Bunları biliyor muydunuz?" arşivinden
					toplanır.
				</p>
				<p>
					Her kaynak, madde bağlantısı ve sabit revizyon numarası (<code>oldid</code>) ile birlikte
					saklanır. Böylece açılış ekranında verdiğimiz bağlantı, madde ileride değişse bile kartın
					üretildiği günkü metni göstermeye devam eder.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-truth">
				<h2 id="sec-truth">2. Doğru kartlar modelin hafızasından gelmez</h2>
				<p>
					Doğru kartların gerçekten doğru olması uygulamanın en kritik şartıdır. Bu yüzden hiçbir
					doğru ifade bir dil modelinin kendi hafızasına güvenilerek üretilmez. Her iddia, kaynak
					maddede kelimesi kelimesine geçen bir alıntıya bağlanır.
				</p>
				<p>
					Bu alıntının kaynak metinde birebir yer alıp almadığını başka bir model değil,
					<strong>kod</strong> kontrol eder. Kaynakta birebir doğrulanamayan adaylar doğrudan elenir.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-lie">
				<h2 id="sec-lie">3. Yalan: gerçek bir bilginin kontrollü bozulması</h2>
				<p>
					Yalan kartı sıfırdan uydurulmaz; kaynakla doğrulanmış gerçek bir ifadenin tek bir
					noktasının kontrollü biçimde değiştirilmesiyle üretilir. Açılışta hem yalan damgalanır
					hem de gerçeği kaynak bağlantısıyla birlikte gösterilir.
				</p>

				<div class="table-scroll">
					<table class="dossier-table">
						<thead>
							<tr>
								<th scope="col">Mutasyon türü</th>
								<th scope="col">Gerçek</th>
								<th scope="col">Yalan örneği</th>
							</tr>
						</thead>
						<tbody>
							<tr>
								<td><strong>Sayı</strong></td>
								<td>Ahtapotun üç kalbi vardır.</td>
								<td>Ahtapotun dört kalbi vardır.</td>
							</tr>
							<tr>
								<td><strong>Tarih</strong></td>
								<td>Lale 16. yüzyılda Osmanlı'dan Hollanda'ya gitti.</td>
								<td>Lale 18. yüzyılda Osmanlı'dan Hollanda'ya gitti.</td>
							</tr>
							<tr>
								<td><strong>Yer</strong></td>
								<td>Lale Hollanda'ya 16. yüzyılda Osmanlı'dan gitti.</td>
								<td>Lale Osmanlı'ya 16. yüzyılda Hollanda'dan geldi.</td>
							</tr>
							<tr>
								<td><strong>Kişi</strong></td>
								<td>Keşif ya da eserle ilişkili gerçek kişi adı korunur.</td>
								<td>Olayla ilişkili kişi adı başka bir gerçek kişiyle değiştirilir.</td>
							</tr>
							<tr>
								<td><strong>En'lik</strong></td>
								<td>Venüs Güneş Sistemi'nin en sıcak gezegenidir.</td>
								<td>Merkür Güneş Sistemi'nin en sıcak gezegenidir.</td>
							</tr>
							<tr>
								<td><strong>Neden-sonuç</strong></td>
								<td>Flamingolar pembe rengini besinlerindeki karotenoidlerden alır.</td>
								<td>Flamingolar pembe rengini tüylerindeki bir bakteriden alır.</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<section class="prose-section" aria-labelledby="sec-checks">
				<h2 id="sec-checks">4. Çift denetim, kör çözücü ve insan onayı</h2>
				<ul class="dossier-list">
					<li>
						<strong>Alıntı denetimi:</strong> Türkçe kartlar yazıldıktan sonra her kart kendi
						kaynak alıntısıyla tekrar karşılaştırılır. Doğru kart alıntıyla desteklenmeli, yalan
						kart alıntıyla açıkça çelişmelidir.
					</li>
					<li>
						<strong>Kör çözücü:</strong> Ayrı ve daha küçük bir model beş kartı cevabı bilmeden
						çözmeye çalışır. Yalanı yüksek güvenle hemen bulursa set fazla kolay sayılır ve yalan
						yeniden üretilir.
					</li>
					<li>
						<strong>İnsan onayı:</strong>
						<strong>Her set yayından önce bir insan tarafından incelenir ve onaylanır.</strong>
						Onaylanmayan hiçbir set yayınlanmaz.
					</li>
				</ul>
			</section>

			<section class="prose-section" aria-labelledby="sec-reports">
				<h2 id="sec-reports">5. Hata bildirimleri ve düzeltme notları</h2>
				<p>
					Açılış ekranında her kartın altında "Hata bildir" düğmesi yer alır. Kaynakla çelişen,
					belirsiz ya da hatalı görünen bir ifadeyi doğrudan bildirebilirsin. Doğrulanan hatalar
					için ilgili setin üstünde açık bir <strong>düzeltme notu</strong> yayınlanır.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-forbidden">
				<h2 id="sec-forbidden">6. Yasak konular ve nedeni</h2>
				<p>
					Aşağıdaki alanlardan hiçbir şekilde kart üretilmez:
				</p>
				<ul class="dossier-list">
					<li>Sağlık, tıp, ilaç ve beslenme</li>
					<li>Güncel siyaset</li>
					<li>Yaşayan kişiler</li>
					<li>Din</li>
					<li>Savaş, terör ve felaketler</li>
					<li>Etnik gruplar</li>
				</ul>
				<p>
					<strong>Nedeni basit:</strong> Bu konularda yazılan bir yalan ekran görüntüsüyle
					bağlamından koparılırsa gerçek dünyada zarar verebilir. Ayrıca her kartın altında
					<em>"Bu kartlardan biri yalan · gununyalani"</em> filigranı bulunur ve paylaşım
					kartlarında hiçbir ifade metni yer almaz.
				</p>
				<p class="muted-line">
					İzinli alanlar: doğa ve hayvanlar, uzay, fizik ve kimya, tartışmasız coğrafya, antik ve
					bilim tarihi, icatlar, dil ve etimoloji, sanat tarihi.
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-scoring">
				<h2 id="sec-scoring">7. Puanlama (Brier) ve kalibrasyon</h2>
				<p>
					Puan, Brier skorundan türetilir:
					<code>puan = 100 × (1 − Σ(pᵢ − yᵢ)² / 2)</code>. Burada <code>pᵢ</code> bir karta
					verdiğin güven oranı (0 ile 1 arasında), <code>yᵢ</code> ise o kart yalansa 1, doğruysa
					0'dır.
				</p>
				<p>
					Bu formül bir <em>proper scoring rule</em>'dur: uzun vadede en yüksek puanı almak için en
					iyi strateji, gerçekten ne kadar eminsen onu girmektir.
				</p>

				<div class="table-scroll">
					<table class="dossier-table compact">
						<thead>
							<tr>
								<th scope="col">Dağıtım</th>
								<th scope="col">Yalanı bulduysa</th>
								<th scope="col">Bulamadıysa</th>
							</tr>
						</thead>
						<tbody>
							<tr>
								<td>100 puanın hepsi tek karta</td>
								<td>100</td>
								<td>0</td>
							</tr>
							<tr>
								<td>60 bir karta, 10'ar diğerlerine</td>
								<td>90</td>
								<td>40</td>
							</tr>
							<tr>
								<td>20'şer eşit dağıtım</td>
								<td>60</td>
								<td>60</td>
							</tr>
						</tbody>
					</table>
				</div>

				<p>
					<strong>Kalibrasyon</strong> ise zamanla biriken doğruluk ölçüsüdür: "yüzde 70 eminim"
					dediğin kartların gerçekten yüzde 70'e yakın oranda yalan çıkıp çıkmadığını gösterir. En az
					3 puanlanmış dosyadan sonra sicilinde kalibrasyon notun (<code>A+</code> ile
					<code>D</code> arası) oluşur.
				</p>
			</section>

			<section id="lisans" class="prose-section" aria-labelledby="sec-license">
				<h2 id="sec-license">8. Lisanslar ve atıf</h2>
				<p>
					Kart metinleri ve kaynak alıntıları Vikipedi içeriğine dayanır ve
					<strong>Creative Commons Atıf-BenzerPaylaşım 4.0 Uluslararası (CC BY-SA 4.0)</strong>
					lisansı altında sunulur. Açılan her kartta ilgili Vikipedi maddesine ve sabit revizyon
					numarasına (<code>oldid</code>) doğrudan bağlantı verilir.
				</p>
				<p>
					Arayüzde kullanılan yazı tipleri (Fraunces, Newsreader ve IBM Plex Mono)
					<strong>SIL Open Font License (SIL OFL)</strong> kapsamındadır ve üçüncü taraf CDN
					kullanılmadan kendi sunucumuzdan servis edilir.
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
		font-size: clamp(1.55rem, 4.2vw, 2.1rem);
		font-weight: 700;
		line-height: 1.18;
		color: var(--ink);
	}

	.lead {
		margin: var(--space-3) 0 0;
		font-family: var(--font-body);
		font-size: 1.12rem;
		line-height: 1.65;
		color: var(--ink-muted);
	}

	.prose-section {
		margin-top: var(--space-6);
		padding-top: var(--space-5);
		border-top: 1px dashed var(--border-hairline);
		scroll-margin-top: 24px;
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
		font-size: 1.28rem;
		font-weight: 600;
		color: var(--ink);
		line-height: 1.3;
	}

	p {
		margin: 0 0 var(--space-3);
		font-family: var(--font-body);
		font-size: 1.05rem;
		line-height: 1.72;
		color: var(--ink);
	}

	p:last-child {
		margin-bottom: 0;
	}

	.muted-line {
		font-size: 0.96rem;
		color: var(--ink-muted);
	}

	code {
		font-family: var(--font-mono);
		font-size: 0.85em;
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
		font-size: 1.03rem;
		line-height: 1.66;
		color: var(--ink);
	}

	.table-scroll {
		margin: var(--space-4) 0;
		overflow-x: auto;
	}

	.dossier-table {
		width: 100%;
		border-collapse: collapse;
		font-family: var(--font-body);
		font-size: 0.96rem;
		background: var(--paper);
		border: 1px solid var(--border-strong);
	}

	.dossier-table th,
	.dossier-table td {
		padding: 9px 11px;
		border: 1px solid var(--border-hairline);
		text-align: left;
		vertical-align: top;
		line-height: 1.48;
	}

	.dossier-table th {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		background: var(--paper-recessed);
	}

	.dossier-table.compact td:nth-child(2),
	.dossier-table.compact td:nth-child(3) {
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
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
