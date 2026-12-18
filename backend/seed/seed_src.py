# Kaynak: her kart (kategori, metin, makale, [birebir alıntı parçaları], yalan bilgisi)
L = lambda mutation, true_text, why: {
    "mutation_type": mutation,
    "true_text": true_text,
    "why_plausible": why,
}
SETS = [
    # SET 1 — yalan 3
    [
        (
            "doga",
            "Ahtapotların üç kalbi vardır: biri kanı tüm vücuda pompalayan ana kalp, diğer ikisi kanı iki solungaçtan geçiren solungaç kalpleridir.",
            "Octopus",
            [
                "They have three hearts; a systemic or main heart that circulates blood around the body and two branchial or gill hearts that pump it through the two gills."
            ],
            None,
        ),
        (
            "uzay",
            "Venüs kendi ekseni etrafındaki bir turunu 243 Dünya gününde tamamlar, Güneş çevresindeki turu ise 224,7 gün sürer. Yani orada bir gün bir yıldan uzundur.",
            "Venus",
            [
                "Therefore, Venusian sidereal day, 243 Earth days, lasts longer than a Venusian year, 224.7 Earth days."
            ],
            None,
        ),
        (
            "cografya",
            "Sibirya'daki Baykal Gölü, yüzey alanı bakımından dünyanın en büyük tatlı su gölüdür; Kuzey Amerika'daki Büyük Göller'in toplamından daha geniş bir alanı kaplar.",
            "Lake Baikal",
            [
                "At 31,722 km2 (12,248 sq mi)",
                "is the world's seventh-largest lake by surface area",
                "However, because it is also the deepest lake, with a maximum depth of 1,642 metres (5,387 feet), Lake Baikal is the world's largest freshwater lake by volume",
                "more than all of the North American Great Lakes combined.",
            ],
            L(
                "superlative",
                "Baykal yüzey alanında dünyada yedinci sıradadır. Rekoru hacimdedir: dünyanın en derin ve hacimce en büyük tatlı su gölüdür, Büyük Göller'in toplamından fazla su taşır.",
                "Baykal'ın 'en büyük tatlı su gölü' olduğu doğru, ama hacim bakımından. Büyük Göller karşılaştırması da gerçekte su hacmi için geçerli; yalan yalnızca ölçütü değiştiriyor.",
            ),
        ),
        (
            "icat",
            "Cırt cırtı 1941'de İsviçreli mühendis George de Mestral tasarladı. Fikir, giysisine ve köpeğinin tüylerine yapışan dulavratotu dikenlerini yakından incelerken doğdu.",
            "Velcro",
            [
                "The original hook-and-loop fastener was conceived in 1941 by Swiss engineer George de Mestral, which he named velcro.",
                "He took a close look at the burs of burdock that kept sticking to his clothes and his dog's fur.",
            ],
            None,
        ),
        (
            "dil",
            "'Turkuaz' kelimesi Eski Fransızcada 'Türk' anlamına gelen turquois'dan gelir; taş Avrupa'ya Osmanlı üzerinden ulaştığı için. Oysa taşın kaynağı İran'daki madenlerdi.",
            "Turquoise",
            [
                'The word turquoise dates to the 16th century and is derived from the Old French turquois meaning "Turkish" because the mineral was first brought to Europe through the Ottoman Empire from the mines in the historical Khorasan province of Iran (Persia).'
            ],
            None,
        ),
    ],
    # SET 2 — yalan 1
    [
        (
            "doga",
            "Flamingoların pembe rengi tüylerinde yaşayan bir bakteri türünden gelir. Bu yüzden yavrular grimsi doğar ve bakteri yerleştikçe tüyleri yavaş yavaş pembeleşir.",
            "Flamingo",
            [
                "The pink or reddish colour of flamingos comes from carotenoids in their diet of animal and plant plankton.",
                "Captive flamingos are a notable exception; even if adequately nourished, they may turn a pale pink if they are not fed carotene at levels comparable to the wild.",
            ],
            L(
                "cause",
                "Flamingoların pembe-kırmızı rengi, besledikleri hayvansal ve bitkisel planktondaki karotenoidlerden gelir. Esarette yeterli karoten almayan flamingolar soluk kalır.",
                "Yavruların gri doğup sonradan pembeleştiği doğru; bu gerçek ayrıntı, uydurma 'bakteri' açıklamasını inandırıcı kılıyor.",
            ),
        ),
        (
            "uzay",
            "Satürn, Güneş Sistemi'nde yoğunluğu sudan düşük olan tek gezegendir: ortalama yoğunluğu sudan yaklaşık %30 daha azdır. Kütlesi ise Dünya'nın 95 katından fazladır.",
            "Saturn",
            [
                "It has an eighth of the average density of Earth, but is over 95 times more massive.",
                "Saturn is the only planet of the Solar System that is less dense than water\u2014about 30% less.",
            ],
            None,
        ),
        (
            "tarih",
            "Dünya'nın çevresini hesapladığı bilinen ilk kişi Yunan bilgin Eratosthenes'tir. Hesabının sonunda Dünya'nın çevresini yaklaşık 250.000 stadion olarak bulmuştur.",
            "Eratosthenes",
            [
                "He is best remembered as the first known person to calculate the Earth's circumference.",
                "Eratosthenes multiplied this number by 50 and arrived at a total of roughly 250,000 stadia for the Earth's circumference.",
            ],
            None,
        ),
        (
            "cografya",
            "Şili'deki Atacama Çölü, kutuplar dışındaki en kurak çöldür. Genel sıralamada ise Antarktika'daki McMurdo Kuru Vadileri'nin bazı noktalarının ardından ikinci gelir.",
            "Atacama Desert",
            [
                "The Atacama Desert is the driest nonpolar desert in the world, and the second driest overall, behind some specific spots within the McMurdo Dry Valleys."
            ],
            None,
        ),
        (
            "icat",
            "Mikrodalganın ısıtma etkisi 1945'te tesadüfen keşfedildi: Raytheon'da çalışan Percy Spencer, üzerinde çalıştığı radarın cebindeki şekerlemeyi erittiğini fark etti.",
            "Microwave oven",
            [
                "In 1945, the heating effect of a high-power microwave beam was independently and accidentally discovered by Percy Spencer",
                "While employed at Raytheon, he noticed that microwaves from an active radar set he was working on started to melt a candy bar he had in his pocket.",
            ],
            None,
        ),
    ],
    # SET 3 — yalan 4
    [
        (
            "doga",
            "Vombatlar küp biçiminde dışkı bırakır. Bölge işaretlerken bu şeklin dışkının yuvarlanmasını önlediği düşünülür; konu 2019'da Ig Nobel Fizik Ödülü'ne değer görüldü.",
            "Wombat",
            [
                "Wombats leave distinctive cube-shaped faeces.",
                "it is believed that the cubic shape makes them more stackable and less likely to roll",
                "In 2019, the production of cube-shaped wombat feces was the subject of the Ig Nobel Prize for Physics",
            ],
            None,
        ),
        (
            "uzay",
            "Merkür, Güneş'e en yakın ve Güneş Sistemi'nin en küçük gezegenidir. Güneş çevresindeki bir turu, yani bir Merkür yılı, yalnızca 88 Dünya günü sürer.",
            "Mercury (planet)",
            [
                "Mercury is the first planet from the Sun and the smallest in the Solar System.",
                "Mercury's sidereal year (88.0 Earth days)",
            ],
            None,
        ),
        (
            "sanat",
            "Mona Lisa 21 Ağustos 1911'de Louvre'dan çalındı. Hırsız, tablonun cam kasasını yapmaya yardım etmiş bir müze çalışanı olan Vincenzo Peruggia'ydı.",
            "Mona Lisa",
            [
                "On 21 August 1911, the painting was stolen from the Louvre.",
                "The real culprit was Louvre employee Vincenzo Peruggia, who had helped construct the painting's glass case.",
            ],
            None,
        ),
        (
            "doga",
            "Çita dünyanın en hızlı kara hayvanıdır: güvenilir ölçümlere göre saatte 130 kilometreye kadar koşabilir ve 0'dan 97 km/sa hıza üç saniyeden kısa sürede çıkar.",
            "Cheetah",
            [
                "The highest reliably reported running speed is 104 km/h (65 mph).",
                "A popular figure of 114 km/h (71 mph) has been discredited due to a faulty measurement method.",
                "But the cheetah has an exceptional acceleration, from 0 to 97 km/h (0 to 60 mph) in less than 3 seconds.",
            ],
            L(
                "number",
                "Çita dünyanın en hızlı kara hayvanıdır, ama güvenilir biçimde ölçülen en yüksek hızı saatte 104 km'dir. Sık duyulan 114 km/sa rakamı hatalı bir ölçüme dayanır.",
                "Çitanın hızı için abartılı rakamlar yaygın olarak dolaşır; karttaki ivmelenme bilgisi gerçek olduğu için yanındaki sahte sayıya da güven taşır.",
            ),
        ),
        (
            "dil",
            "İngilizcedeki 'coffee' kelimesi dile 1582'de Felemenkçe koffie üzerinden girdi. Felemenkçe onu Osmanlı Türkçesindeki 'kahve'den, kahve de Arapça qahwah'tan almıştı.",
            "Coffee",
            [
                "The word coffee entered the English language in 1582 via the Dutch koffie, borrowed from the Ottoman Turkish kahve (قهوه), borrowed from the Arabic qahwah (قَهْوَة)."
            ],
            None,
        ),
    ],
    # SET 4 — yalan 2
    [
        (
            "bilim",
            "Helyumun ilk izi Dünya'da değil Güneş'te bulundu: 1868'deki bir güneş tutulmasında, güneş ışığının tayfında kimsenin tanımadığı sarı bir çizgi olarak görüldü.",
            "Helium",
            [
                "Helium was first detected as an unknown, yellow spectral line signature in sunlight during a solar eclipse in 1868"
            ],
            None,
        ),
        (
            "tarih",
            "Piri Reis'in 1513 tarihli dünya haritasının ancak yarısı günümüze ulaşabildi. Ceylan derisinden parşömene çizilmiş bu parça İstanbul'da, Topkapı Sarayı'nda saklanıyor.",
            "Piri Reis map",
            [
                "Approximately one third of the map survives, housed in the Topkapı Palace in Istanbul.",
                "the map is the remaining western third of a world map drawn on gazelle-skin parchment",
            ],
            L(
                "number",
                "Piri Reis'in 1513 tarihli haritasının yalnızca yaklaşık üçte biri, yani batı kısmı günümüze ulaştı. Ceylan derisi parşömene çizilmiş bu parça Topkapı Sarayı'ndadır.",
                "Tarih, malzeme ve saklandığı yer doğru; kayıp oranını hatırlayan pek az kişi var. Tek değişen 'üçte bir' yerine 'yarısı'.",
            ),
        ),
        (
            "cografya",
            "Venezuela'daki Angel Şelalesi, 979 metreyle dünyanın kesintisiz en yüksek şelalesidir. Bu yüksekliğin 807 metresi, tek parça bir serbest düşüştür.",
            "Angel Falls",
            [
                "It is the world's tallest uninterrupted waterfall, with a height of 979 metres (3,212 ft), and a plunge of 807 m (2,648 ft)."
            ],
            None,
        ),
        (
            "doga",
            "Yarasalar, gerçek ve sürekli uçuş yapabilen tek memelilerdir. Uçan sincaplar gibi 'uçan' diye bilinen diğer memeliler aslında yalnızca süzülebilir.",
            "Bat",
            [
                "Bats are the only mammals capable of sustained flight, as opposed to the gliding of flying squirrels, colugos and sugar gliders."
            ],
            None,
        ),
        (
            "tarih",
            "Antikythera düzeneği, MÖ 2. yüzyılda yapılmış ve 1901'de bulunmuş elle çalışan bir Yunan gökyüzü modelidir. Bilinen en eski analog bilgisayar örneğidir.",
            "Antikythera mechanism",
            [
                "is an ancient Greek hand-powered orrery (model of the Solar System) built in the 2nd century BC and discovered in 1901.",
                "It is the oldest known example of an analogue computer.",
            ],
            None,
        ),
    ],
    # SET 5 — yalan 5
    [
        (
            "uzay",
            "Plüton 1930'da Clyde Tombaugh tarafından keşfedildi. 2006'da Uluslararası Astronomi Birliği gezegen tanımını değiştirince cüce gezegenler arasına alındı.",
            "Pluto",
            [
                "Pluto was discovered in 1930 by Clyde W. Tombaugh",
                "In 2006, the International Astronomical Union (IAU) formally redefined the term planet to exclude dwarf planets such as Pluto.",
            ],
            None,
        ),
        (
            "doga",
            "Kutup ayılarının kürkü beyaz görünür ama derileri siyahtır. Saydam koruyucu kılları, ışığı kürkle deri arasında dağıtarak vücut ısısını korumaya yardım eder.",
            "Polar bear",
            [
                "The polar bear is white or yellowish-furred with black skin and a thick layer of fat.",
                "The transparent guard hairs forward scatter ultraviolet light between the underfur and the skin, leading to a cycle of absorption and re-emission, keeping them warm.",
            ],
            None,
        ),
        (
            "cografya",
            "Nevşehir'deki Derinkuyu yeraltı şehri yaklaşık 85 metre derinliğe iner; hayvanları ve erzakıyla birlikte 20.000 kişiyi barındırabilecek büyüklüktedir.",
            "Derinkuyu underground city",
            [
                "extending to a depth of approximately 85 metres (280 ft)",
                "It is large enough to have housed as many as 20,000 people together with their livestock and food stores.",
            ],
            None,
        ),
        (
            "tarih",
            "Eyfel Kulesi tamamlandığında Washington Anıtı'nı geçip dünyanın en yüksek insan yapımı yapısı oldu; bu unvanı 1930'da Chrysler Binası bitene kadar 41 yıl korudu.",
            "Eiffel Tower",
            [
                "During its construction, the Eiffel Tower surpassed the Washington Monument to become by far the tallest human-made structure in the world, a title it held for 41 years until the Chrysler Building in New York City was finished in 1930."
            ],
            None,
        ),
        (
            "tarih",
            "Bilinen en eski bal kalıntıları Mısır'da, bir firavun mezarındaki kaplarda bulundu. Yaklaşık 5.000 yıllık bu bal, bozulmadan günümüze ulaşmıştı.",
            "Honey",
            [
                "The oldest known honey remains were found in Georgia during the construction of the Baku–Tbilisi–Ceyhan pipeline: archaeologists found honey remains on the inner surface of clay vessels unearthed in an ancient tomb, dating back between 4,700 and 5,500 years.",
                "(However, no edible honey has been found in Egyptian tombs; all such cases have been proven to be other substances or only chemical traces.)",
            ],
            L(
                "place",
                "Bilinen en eski bal kalıntıları Gürcistan'da, Bakü–Tiflis–Ceyhan boru hattı inşaatı sırasında bir mezardaki kil kaplarda bulundu ve 4.700–5.500 yıllıktır. Mısır mezarlarında bozulmamış bal bulunmadı.",
                "'Firavun mezarındaki bozulmamış bal' çok yaygın bir anlatıdır ve balın bozulmadığı da genel olarak doğrudur; yalan bu iki tanıdık parçayı birleştiriyor.",
            ),
        ),
    ],
    # SET 6 — yalan 3
    [
        (
            "dil",
            "'Yoğurt' kelimesi Osmanlı Türkçesinden dünya dillerine geçti. Kökündeki 'yog' sözcüğü 'koyulaşmak' anlamıyla, yoğurmak fiiliyle ilişkilendirilir.",
            "Yogurt",
            [
                'The word, yogurt (also yoghurt with variations), is derived from Ottoman Turkish for yugurt or yoğurt, having its root yog meaning "to condense" as related to yogur (to "knead").'
            ],
            None,
        ),
        (
            "doga",
            "Baykuşlar gözlerini yuvalarında oynatamaz; bunun yerine başlarını yaklaşık 270 derece çevirirler. Boyunlarında 14 omur vardır, insanlarda ise yalnızca 7.",
            "Owl",
            [
                "they must rotate their entire heads to change the focus of their view because, like most birds, their eyes are fixed in their sockets.",
                "Owls can rotate their heads and necks as much as 270°.",
                "Owls have 14 neck vertebrae—humans have only seven",
            ],
            None,
        ),
        (
            "tarih",
            "Şanlıurfa'daki Göbekli Tepe'nin en eski yapıları yaklaşık MÖ 5500'de inşa edildi. T biçimli dikili taşları, dünyanın bilinen en eski megalitleri arasında sayılır.",
            "Göbekli Tepe",
            [
                "Radiocarbon dating shows that the earliest exposed structures at Göbekli Tepe were built between 9500 and 9000 BCE",
                "The pillars are the oldest known megaliths in the world.",
            ],
            L(
                "date",
                "Göbekli Tepe'nin en eski yapıları MÖ 9500 ile 9000 arasına tarihlenir, yani yaklaşık 11.500 yıllıktır. Dikili taşları dünyanın bilinen en eski megalitleridir.",
                "MÖ 5500 de son derece eski bir tarih ve piramitlerden önceye denk geliyor; 'en eski megalit' bilgisi gerçek olduğu için tarih de doğru gibi duruyor.",
            ),
        ),
        (
            "bilim",
            "Çileğin dışındaki 'tohum' sandığımız noktacıklar aslında akendir: her biri, içinde tek bir tohum taşıyan ayrı bir botanik meyvedir.",
            "Strawberry",
            [
                "Each apparent seed on the outside of the strawberry is actually an achene, a botanical fruit with a seed inside it."
            ],
            None,
        ),
        (
            "cografya",
            "Pamukkale'nin beyaz terasları, sıcak su kaynaklarından çıkan mineralli suyun bıraktığı kalsiyum karbonatın zamanla traverten taşına dönüşmesiyle oluştu.",
            "Pamukkale",
            [
                "Pamukkale's terraces are made of travertine, a sedimentary rock deposited by mineral water from the hot springs.",
                "Calcium carbonate is deposited by the water as a soft gel which eventually crystallizes into travertine.",
            ],
            None,
        ),
    ],
    # SET 7 — yalan 2
    [
        (
            "doga",
            "Ördek gagalı platipus yumurtlayan bir memelidir. Zehirli birkaç memeliden biridir: erkeklerin arka ayaklarındaki mahmuzlar çok acı veren bir zehir taşır.",
            "Platypus",
            [
                "is a semiaquatic, egg-laying mammal endemic to eastern Australia, including Tasmania.",
                "It is one of the few species of venomous mammals, as the male platypus has a spur on each hind foot that delivers an extremely painful venom.",
            ],
            None,
        ),
        (
            "uzay",
            "Halley Kuyruklu Yıldızı, Dünya'dan çıplak gözle düzenli olarak görülebilen bilinen tek kısa dönemli kuyruklu yıldızdır ve yaklaşık 56 yılda bir geri döner.",
            "Halley's Comet",
            [
                "Halley's Comet is the only known short-period comet that is consistently visible to the naked eye from Earth, appearing roughly every 74–79 years."
            ],
            L(
                "number",
                "Halley Kuyruklu Yıldızı çıplak gözle düzenli görülebilen bilinen tek kısa dönemli kuyruklu yıldızdır ve yaklaşık 74–79 yılda bir geri döner.",
                "Kartın ilk yarısı tamamen doğru; döngü süresi ise çoğu insanın kesin hatırlamadığı bir sayı. Bir insan ömründe bir kez görülmesi 76 yıl ile de 56 yıl ile de uyumlu görünüyor.",
            ),
        ),
        (
            "bilim",
            "Vanilya bir orkideden elde edilir: Vanilla cinsi orkidelerin tohum kapsüllerinden. Yetiştirilen başlıca türlerin hepsi kökeni Mezoamerika'ya dayanan bir türden gelir.",
            "Vanilla",
            [
                "Vanilla is a spice derived from orchids of the genus Vanilla, primarily obtained from the seed pods",
                "Three major species of vanilla currently are grown globally, all derived from a species originally found in Mesoamerica",
            ],
            None,
        ),
        (
            "cografya",
            "Van Gölü Türkiye'nin en büyük gölüdür. Tuzlu bir soda gölüdür ve suyunu çevresindeki dağlardan inen çok sayıda küçük dereden alır.",
            "Lake Van",
            [
                "is the largest lake in Turkey.",
                "It is a saline soda lake, receiving water from many small streams that descend from the surrounding mountains.",
            ],
            None,
        ),
        (
            "bilim",
            "Safran, Crocus sativus çiğdeminin kırmızı tepeciklerinden elde edilir. Bir kilogram safran için yaklaşık 440.000 tepeciğin tek tek elle toplanması gerekir.",
            "Saffron",
            [
                "The vivid crimson stigma and styles (in industry jargon: 'threads') are collected and dried",
                "which require some 440,000 hand-picked saffron stigmas per kilogram",
            ],
            None,
        ),
    ],
]
