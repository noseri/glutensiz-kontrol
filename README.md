# Glutensiz Kontrol

İstanbul ve Ankara çölyak derneklerinin glutensiz onay listelerini tek aramada birleştiren, telefonda internetsiz de çalışan sayfa. Üçüncü bir dernek listesi (Çölyak Hastaları Derneği) bilgi olarak, glutensiz mekânlar ve belediye kafeleri de aranabilir olarak eklidir.

**Sayfa:** https://noseri.github.io/glutensiz-kontrol/

Her ürün satırı için iki listeye bakar:

- **Yeşil:** ürün iki listede de var, onayın şartı yok.
- **Sarı:** yalnızca bir listede, onay şartlı ya da markanın bazı ürünleri tek listede; satırı okuyun, paketi inceleyerek alın.
- **Kırmızı:** hiçbir listede yok, açıkça hariç tutulmuş ya da gluten uyarısı var.
- **Mavi (Bizim listemiz):** sizin eklediğiniz ürün. Dernek onayı değildir; kimin, ne zaman eklediği yazılıdır. Yalnızca giriş yapılmış telefonda görünür.

Kartın rengi **aranan ürünü gerçekten yazan satırlardan** çıkar; markanın başka bir ürünü iki listede diye aranan ürün yeşil olmaz:

- Yeşil kart, aranan ürünü iki liste de adıyla, o başlıkta markanın tümünü sayarak ya da “tüm markalar serbesttir” diyerek onaylıyorsa ve onayın şartı yoksa çıkar. Marka adı, başlıktaki parantez ya da benzeyen bir sözcük onay sayılmaz: “Pınar Salamuralı Peynir” salamı, “Soslar (soya sosu dahil)” başlığı Pınar soya sosunu onaylamaz. Ürünlerin bir kısmı tek listedeyse kart sarı **Karışık** olur.
- **Hariç tutulan ürün** (“Sütaş, krem peynir hariç”) aranınca kart kırmızıdır ve hangi derneğin neyi hariç tuttuğunu yazar.
- Onaylı ürünlerin yanında gluten uyarısı da varsa (Kinder, Mabel) marka kartı kırmızı **Dikkat: bazı ürünleri glutenli** der.
- “Ambalajı okumadan almayınız” gibi satırlar onay değil, **etiketi oku** kuralıdır; iki listede yazması ürünü yeşil yapmaz.
- “Hariç, sadece, işlenmemiş olması koşuluyla” gibi bir şart varsa kart sarı **İki listede, şartlı** olur, şart altı çizili görünür. Derleyicinin çözemediği yeni bir şart cümlesi de (son ağ, `sart.SUPHE`) sarı sayılır, yeşil olmaz.
- **Buğdaylı olabilen türler** (un, ekmek, bisküvi, makarna, bira …): liste yalnız “glutensiz” çeşidini onaylıyorsa kart sarı **Yalnız paketinde “glutensiz” yazan çeşidi** der (Barilla, Efes, Söke Un). Liste tek bir ürünü adıyla onaylıyorsa markanın öteki ürünleri onaylı sayılmaz (Eti Bisküvi).
- **Kategorinin genel uyarısı:** dernek meyve suyu, konserve ya da karabuğday için bütün markalara “ambalajı okuyun” yazdıysa oradaki onaylar sarı **şartlı** olur.
- **Adı yazmayan çeşit** (“eker süzme yoğurt”, “sek kaşar”): dernekler markanın o türdeki bütün ürünlerini onaylıyorsa kart sarıdır, **Çeşidin adı listede yazmıyor** der; hiçbir zaman yeşil olmaz. Yalnız `liste.js` içindeki `CESITLER` tablosunda sayılan, unla ilgisi olmayan çeşitler için geçerlidir; bilinmeyen ya da unlu sözcükte (“bisküvili”, “panelenmiş”) kart kırmızı kalır ve markanın öteki satırlarını gösterir. Meyve adı “meyveli” sayılır: “sütaş çilekli yoğurt” hariç tutulan üründür. Adını yalnız üçüncü listenin yazdığı çeşit de sarıdır. Onay kısıtlıysa kart onu yazar (Ankara Koska’nın **yalnız organik** reçellerini onaylıyor); başlığı “garnitürsüz” diyen Dardanel onayı mısırlı tonu kapsamaz.
- **Satır aranandan darsa** kart sarıdır, **yalnız adı yazan ürün** der: “barilla sos” arandı, İstanbul yalnız Arrabiata, Napolitana ve Peynirli Cevizli sosu yazıyor; “peyman karışık kuruyemiş” arandı, iki liste de “Çiğ Karışık Kuruyemiş” diyor; “tariş lokum” arandı, iki listede de yalnız incir lokumu var. Ürün adıyla aranınca (“barilla arrabiata sos”) kart yeşildir. Satır türün bütün çeşitlerini sayıyorsa (“domates ve biber salçası”) tür araması da yeşildir. Her liste kendi satırıyla ölçülür ve aranan sözcükler satırın aynı ürününde olmalıdır: “polonez hindi jambon” yeşil değildir, çünkü iki satır da jambonu ve **hindi füme etini** ayrı ayrı yazar; “gülsan tahinli pekmez” de öyle (satır üzüm pekmezi ve tahin diyor).
- **Genel söz ürünün adı yerine geçmez:** iki liste de “Sek’in tüm ürünleri” dese bile adı hiçbir satırda yazmayan ürün (“sek labne”) yeşil olmaz; kart sarıdır ve dayanağını yazar. Sade ürün ile çeşnilisi ayrı yazıldıysa (“eker yoğurt”, “sek süt”) kart sade ürün içindir, çeşnilisinin durumu yanında yazar.
- **Yazılan marka** aranan türde listede yoksa başka markanın ürünü onun yerine geçmez: “tat helva” önce Tat için “listede yok” der, Tatlıcı’nın helvası onun altında kalır. Yazılan ad başka markanın ürün adındaysa o ürün gösterilir (“stevia çikolata” → Aroha Stevia).
- **Adı başka markanın satırında geçen ürün:** İstanbul “Danone Yoğurt (ACTİVİA Gluten İÇERİYOR)” dediği için “activia” araması da onay göstermez.
- Ayrı, bitişik ya da birkaç harfi farklı yazım fark etmez: “murat bey” Muratbey’i, “keçiboynuzu” listedeki “Keçi Boynuzu”nu, “eliza gold” Elisa Gold’un bütün satırlarını bulur. Marketteki yazılış listedekinden başkaysa `liste.js` içindeki `YAZIM` tablosu çevirir: “tere yağı”, “ayçekirdeği”, “sürpriz yumurta”, “soğuk çay” (ice tea), “3ü1 arada”.
- **Bütün markalar serbest** notu olan türde (maden suyu, tereyağı, toz şeker) markası listede olmayan ürün, derneğin notuyla birlikte sarı görünür; tür aramanın son sözcüğü olmalıdır (“süt burger”, “soğuk çay” bu nota girmez). Marka öteki listede yazıyorsa ve not şartsızsa ürün iki listede de onaylıdır: “Özgüllü Tereyağı” İstanbul’da yazar, Ankara’nın “Tüm markalar serbesttir” notu onu da kapsar. Not şartlıysa (“Üzeri okunmak suretiyle tüm sütler serbest”) ya da dernek o marka için ayrıca “etiketini okuyun” diyorsa (Sana, Becel) ürün iki listede ama **şartlıdır**: kart sarı olur, not altında yazar. Yalnız bir çeşidi anlatan not (“çekirdek halde satılan kahveler”) hazır ürünü kapsamaz; dernek marka için gluten uyarısı yazmışsa hiçbir not geçmez.
- **İlaçta biçim** ayrıdır: “Zinnat Tablet” onayı şurubu kapsamaz.
- Listede olmayan **ilaç** için “almayın” denmez; doktorun verdiği ilaç bu yüzden bırakılmaz.
- Her sekmenin başında iki listenin tarihi yazar; bir yıldan eskiyse sarıdır.

Bu kurallar her yayından önce gerçek listenin bütün satırlarında ve bütün marka + tür aramalarında denenir (`tests/duman.py`, `tests/test_sart.py`, `tests/test_esles.py`).

`data.json` satır alanları: `i` sıra, `u` kalıcı numara, `s` liste, `c` kategori, `t` özgün metin, `h` başlık, `k` tür (`ok` onay, `read` etiketi oku, `warn` uyarı, `note`, `info`), `b` marka, `st` eşleşme (`both`, `part`, `one`), `p` karşı listedeki eşler, `g` markanın o türdeki tümü (2: satırda yalnız marka adı var), `n` hariç tutulan ürünler, `w` şart (`r`: şart öteki listenin satırında), `f` onayı veren “tüm markalar serbest” notu, `o` markanın bütün sade süt ürünlerini onaylayan satır, `z` yalnız “glutensiz” çeşidi, `y` buğdaylı türde yalnız adı yazan ürün (`a` serinin adı), `af` serbest notu, `x` çelişen satırlar, `e` etiketteki uyarı geçerli.

## İki listenin eşleştirilmesi

İki dernek aynı ürünü başka başlıkta ve başka sözlerle yazar. Eşleştirme (`scripts/derle/esles.py`) temkinlidir: emin olamadığında “tek listede” der.

- **Aynı ürün:** gramaj, sözcük sırası, “glutensiz”, “çeşitleri” gibi sözler ve listelerdeki yazım hataları (“Gluensiz”) önemsizdir. Türü başlık da söyleyebilir: Ankara’da NOHUT UNU başlığındaki “Kenton”, İstanbul’daki “Kenton Ön Pişirilmiş Nohut Unu”dur. Çeşnisi ya da türü farklı ürün aynı sayılmaz (ballı fındık ezmesi, fındık ezmesi; sucuk, köfte; rakı, votka). “Eker Yoğurt” meyvelisini onaylamaz, çünkü Ankara “meyveli olanlara lütfen dikkat edilsin” diyor.
- **Kapsayan söz:** “Dost Süt ürünleri”, “Otat tüm ürünleri” markanın sade süt ürünlerinin hepsini onaylar; “bisküvili” gibi çeşitleri ve satırın “hariç” ya da “gluten içeriyor” dediği ürünü onaylamaz. Söz başka başlıktaysa onay kesin sayılmaz, çünkü ürünün adı orada yazmaz (aynı liste “Atatürk Orman Çiftliği tüm ürünleri” derken dondurmasını “kapalı plastik” diye ayırıyor): “Dost” tereyağı iki listede ama **şartlıdır**, kartta onayın hangi sözden geldiği yazar. PEYNİR başlığındaki söz loru ve labneyi de şartsız kapsar. Aramada da böyledir: “özgüllü kaymak” listede ayrıca yazmaz, ama İstanbul markanın bütün süt ürünlerini onayladığı için kart kırmızı değil sarıdır ve nedenini yazar. “Otat tüm peynir çeşitleri” yalnız peynirdir. GLUTENSİZ UNLAR başlığındaki çıplak “Wefood” bütün unlarını onaylar, tane tahılını onaylamaz; “Slimini Glutensiz Un” yalnız o undur, kek karışımını onaylamaz.
- **Birden çok markalı satır** (“Penguen ve Tat Turşuları”) her marka için ayrı yazılır (`ayristir.COK_MARKA`); farklı yazılan marka adları `markalar.py` içindedir (“Seyitoğlu” = Seyidoğlu, “Crunch Wavy” = Cipsaş). İki ayrı markadan biri olabilecek yazım birleştirilmez: Ankara’nın tereyağı listesindeki “Orsat” Otat da Ortat da olabilir. Satırda markanın adı hiç geçmiyorsa nedeni kartta yazar (`MARKA_NOT`; `data.json` içinde `marka_not`). Listedeki öteki yazılış aramada da asıl markayı açar (`takma`: “seyitoğlu helva” → Seyidoğlu).
- **Elle eşler** `raw/esler.json` içindedir: kuralların çözemediği satırlar okunup karara bağlanmıştır, her kaydın gerekçesi yanındadır. Onayı öteki derneğin notu veriyorsa kayıt nota bağlanır (`ank_not`: “Gedik Piliç” ↔ “diğer markaları da soslu ve işlem görmüşler hariç …”). Satırlardan birinin metni listede değişirse kayıt onay vermez, ama “kısmen” (`kismi`) dediği satır kısmen kalır; düşen kayıt GitHub’daki güncelleme bildiriminde sayısıyla yazar. Dosya eksik ya da bozuksa derleme durur, yanlış karar yayınlanmaz.
- **Kategori sayfasındaki bölümler:** “İki listede de”; “yalnız adı yazan ürünler” (bir liste markanın tümünü, öteki belirli ürünlerini onaylıyor); “Karışık” (ürünlerin ya da satırın yalnız bir kısmı iki listede; “Kale Pestil Köme, … Pestil Tatlısı”); “Marka iki listede, ürünler farklı” (iki liste de markayı **bu türde** yazıyor ama ürünler başka); “Sadece İstanbul / Ankara”. Marka öteki listede yalnız başka bir türüyle geçiyorsa (Bahçıvan: İstanbul’da peynir, Ankara’da tereyağı) tek listede sayılır; markaya dokununca öteki listenin ne yazdığı görünür. İki liste aynı sözü yazıyorsa satırın altında bir kez yazılır.

## Doğal ürünler

Biftek, ıspanak, mercimek gibi marka taşımayan ürünler dernek listelerinde satır olarak geçmez; onlara “hiçbir listede yok” denmez. Ad aranınca listeden ayrı bir kart çıkar ve kararı yine dernekler verir: İstanbul’un ve Ankara’nın beslenme sayfasında o ürün için ne yazdığı, kendi sözüyle.

- **Yeşil “Doğal hâliyle glutensiz”** (et, balık, sebze, meyve, yumurta …), **sarı “Dikkatle”** (kendisi glutensiz, ama un katılmış ya da buğday karışmış olabilir: bakliyat, pirinç, kıyma, çiğ kuruyemiş, baharat …), **kırmızı “Glutenli: yemeyin”** (buğday, bulgur, siyez, arpa, çavdar, irmik …; sıradan yulaf). Kartta önce ne yapılacağı, altında derneklerin sözü yazar; koştukları şart altı çizilidir. Derneğin adını anmadığı ürüne (karides, sakatat) sözü yazılmaz, kart bunu söyler.
- **Yalnız ürünün kendi adında çıkar.** Aramada bir marka, işlenmiş hâli ya da bilinmeyen tek bir sözcük varsa (“namet biftek”, “elma suyu”, “mercimek çorbası”, “dilimli tavuk göğsü”) çıkmaz; arama her zamanki gibi listelere bakar. “eti” markadır, “et” kırmızı et kartını açar.
- Aynı üründen satan markalar kartın altında, kendi listeleriyle görünür. “glutensiz bulgur” araması doğrudan listedeki glutensiz bulgurları açar.
- Yazarken (“bift”), yazım hatasında (“domatez”) ya da bilinmeyen bir sözcükle (“yafa portakal”, “tavuk şiş”) kart kırmızı değil gridir: işlenmiş ya da paketli olanı için kuralı, sade hâli için öneriyi yazar. Unlu ya da işlenmiş bir şey anlatan sözcükte (“çorba”, “nugget”, “tava”) kırmızı kalır.
- Kategorilerin başındaki **Doğal ürünler** sayfası bütün grupları gösterir.
- Tablo `site/js/dogal.js` içindedir (elle yazılmış; derneklerin sayfasının okunduğu gün `DG_TARIH`). Dernek sayfası değişirse tablo elle güncellenir.

## Üçüncü liste: Çölyak Hastaları Derneği (bilgi)

Çölyak Hastaları Yardımlaşma ve Dayanışma Derneği’nin (İstanbul) yiyecek, içecek ve ilaç listeleri **bilgi amaçlıdır**: yeşil/sarı/kırmızı kararı yalnızca İstanbul (Çölyakla Yaşam) ve Ankara listelerinden çıkar.

- **Kartta:** bu derneğin satırları gri “ÇHD” etiketiyle, iki derneğin satırlarının altında görünür; çok satır varsa ilk ikisi görünür, kalanı “… satır daha” ile açılır. Kararın yanında “Çölyak Hastaları listesinde de var” yazar.
- **Yalnızca bu listede olan ürün:** gri **Bilgi** kartıyla gösterilir (“İstanbul ve Ankara listelerinde yok, paketi inceleyerek alın”); yeşil ya da sarı sayılmaz.
- **Güvenlik istisnası:** bu dernek bir ürün için açıkça “gluten içerir” diyorsa (uyarı satırı), iki listedeki aynı ürünün satırına kırmızı üçgen ve derneğin sözü eklenir, kart **Dernekler çelişiyor** der; o ürün yeşil görünmez. Temkin: iki listedeki satır ürünü zaten hariç tutuyorsa (“… hariç”) ya da aynı liste o marka için kendi uyarısını yazıyorsa çelişki sayılmaz. Aranan ürün yalnızca bu derneğin uyarı satırıyla eşleşiyorsa kart “Gluten uyarısı var” der. Tersi de çelişkidir: Ankara “Parafon gluten içermektedir” derken bu derneğin ilaç listesinde Parafon varsa kart kırmızıdır.
- **“Etiketteki uyarıyı dikkate almayın” diyen satırlar** (beş satır) onay sayılmaz; yanlarında “Etiketteki uyarı geçerlidir” yazar.
- **Sayfanın okunması:** bu derneğin sayfası kategori başlıklarını, firma adlarını ve ürünleri iç içe yazıyor. Derleyici sayfayı bloklar hâlinde okur: kategori başlığı (kırmızı/altı çizili ya da büyük harfli “KAHVE:”), firma başlığı (kalın ad ya da “… GLUTENSİZ ÜRÜNLER”), firmanın numaralı ve madde işaretli ürün listesi, satır sonundaki firma adı (“… TEMPO”), “X üretimi Y” (marka Y). Her ürünün kategorisi kendi adından çıkar (“Çikolata sos” → Çikolata sosu, “Dijon hardalı” → Hardal); başlık yalnızca ürün adı bir şey söylemiyorsa kullanılır. Firması yazmayan satırlar ürün sayılmaz, kategoride not olarak görünür. Bu listeye özgü marka yazımları (`Calleabut`, `Skt Frt` …) `scripts/derle/chd_sozluk.py` dosyasındadır.
- **İlaçlar:** 7.500’ü aşkın ilaç, barkoduyla birlikte; barkod numarası yazarak da aranabilir. Barkodla bulunan ilaç iki listede adıyla geçiyorsa karar onlardan gelir, satırları da gösterilir; ama yalnızca adı ve biçimi (tablet, şurup…) uyuşuyorsa: “Abilify Solüsyon” onayı tableti kapsamaz.

## Mekânlar

Sekmelerin sonundaki **Mekânlar**: şehir seçilir (İstanbul, Ankara, İzmir, diğer şehirler, oteller), mekânlar ilçe ilçe sıralanır; arama kutusu bu sekmede semt, mekân adı ya da yemek arar (“Kadıköy”, “mantı”, “pastane”). Kartta **telefon** (dokununca arar) ve **Yol tarifi** (kaynağın harita bağlantısı; yoksa iPhone’da Apple Haritalar’da konum ya da ad ve adresle arama). “Bütün ürünleri glutensiz” diyen işletmeler etiketli; belediye kafeleri kurum adıyla, “tüm şubeleri” denen işletmeler şehrin sonunda. Gıda sekmesinde ilçe ya da mekân adı aranırsa ürün sonuçlarının altında ilk üç mekân ve bu sekmeye geçiş düğmesi çıkar.

Kaynaklar (kartın altındaki kısaltma): **ÇHD** Çölyak Hastaları Derneği (İstanbul mekânları ve belediyelerin glutensiz kafeleri), **ANK** Ankara Çölyak Derneği listesinin mekân ve otel bölümü, **GN** Glutensiz Nokta’nın “Glutensiz Mekanlar” tablosu. Aynı mekân birden çok listede geçiyorsa tek kart olur (aynı ilde aynı telefon, ya da aynı ad ve uyumlu ilçe; bir listenin kendi şubeleri birleşmez). Glutensiz Nokta’nın tablosu sayfa açılırken tarayıcıda yüklendiği için otomatik çekilmez: `raw/glutensiz_nokta.tsv` elle alınmış kopyadır (sayfanın 6 Ağustos 2025 tarihli hâli); yenilemek için aynı sütunlarla yeniden yazılır. Nerede Glutensiz ve GluGuard kullanıcıların eklediği, yorumlu ticari uygulamalar olduğu için verileri kopyalanmaz, sekmenin altında bağlantı olarak durur. Derleme `scripts/derle/mekan.py` içindedir (il ve ilçe çözümü, semt → ilçe, konum denetimi, birleştirme). Derneklerin notu: gitmeden arayın, çölyak olduğunuzu söyleyin, ürünleri her seferinde sorun.

### Ne yenir

Her mekân kartında **Ne yenir** (satış yerinde **Ne satılır**) satırı var. Kaynağı ve ayı altında yazar; iki yıldan eski kaynak “eski bilgi” diye işaretlenir, hiçbir yerde yazmıyorsa kart “Ne yenebileceği yazmıyor; arayıp sorun” der. Tahmin yazılmaz: bir yemeğin menüde olması yetmez, kaynağın ona glutensiz demesi gerekir.

- **Listedeki not** yiyecek sayıyorsa kendiliğinden bu satıra geçer, kaynağı o liste olur (`scripts/derle/yemek.py` → `yemek_notu`).
- **Elle araştırılmış kayıtlar** `raw/mekan_yemek.json` içindedir: mekânın menüsü, belediye, tarihli haber ya da derneğin ürün satırı. Kayıt mekânın kalıcı numarasına (`n`) bağlıdır; ili ya da adı tutmazsa kullanılmaz ve derleme bunu yazar. Derneğin ürün satırına dayanan kayıt (`liste`), o satır listeden çıkınca kendiliğinden düşer. Dosya ya da bir kayıt bozuksa yalnız o atlanır, listenin yayını durmaz. Dosyanın başında kuralları yazar; bir kayıt değişince liste yeniden derlenir: `python3 scripts/pipeline.py raw/pages.json site/data.json site/data.json --tarihi-koru`.
- **Lokantada ne istenir, ne sorulur?** Sekmenin başındaki açılır bölüm, listede olmayan lokantalar içindir (Ankara Çölyak Derneği’nin güvenli yemek türleri ve yasakları).

### Mekân notlarımız (gittik, güvenliydi · bize dokundu)

Şifresi girilmiş telefonda her mekân kartında **Gittik** düğmesi var. Pencerede tarih (bugün) ve isteğe bağlı not (“Ne yediniz?”) yazılır:

- **Güvenliydi:** dokununca hemen kaydedilir, pencere kapanır; yanlışlıkla basıldıysa bildirimdeki **Geri al** kaydı siler.
- **Bize dokundu:** olası neden (ürünlerdeki gibi: çapraz bulaşma şüphesi · gluten dışı bir şey ağır geldi · aynı gün başka şüpheli bir şey yendi · bilmiyorum) ve “Ne oldu?” notuyla **Kaydet**.
- Her ziyaret ayrı kayıttır. Kartta önce kırmızı “Bize dokundu” uyarısı (son kayıt, kim, not, neden), sonra yeşil “Güvenliydi” satırı (her kişinin son ziyareti, toplam kaç kez) ikinizde de görünür; satıra dokununca geçmiş açılır, herkes kendi kaydını silebilir.
- Şehir seçiminin başında **Gittiklerimiz**: not düştüğünüz mekânlar, önce dokunanlar, sonra güvenli bulduklarınız (en son gidilen üstte). Listelerden çıkan bir mekânın notları kaybolmaz: kayıttaki ad ve yerle “Listelerde artık yok” diye kalır.
- **Kalıcı mekân numarası:** derleme her mekâna bir numara verir (`data.json` içinde `n`, en büyüğü `son_m`); notlar bu numaraya bağlıdır (`m|<numara>`). Mekân yeniden derlendiğinde numara kimliğinden, yoksa il + ad + şube + ilçeden, yoksa aynı ildeki telefon ve ad benzerliğinden bulunur; numaralar hiç yeniden kullanılmaz (`scripts/derle/mekan.py` → `assign_numbers`).
- Sunucu: `POST /mekan-notu` (`anahtar`, `tur`: `guvenli`|`dokundu`, `tarih`, `notu`, `neden` yalnız dokundu için, `mekan` ve `yer` o anki ad ve yer), `POST /mekan-notu-sil` (`id`, yalnız kendi kaydı); kayıtlar `GET /veri` yanıtında `mekan_notlari`. Tablo `mekan_notlari` (`worker/migrations/0006_mekan.sql`).

## Kişisel kısım: giriş

Bizim listemiz, tepkiler, “bize dokundu” kayıtları ve mekân notları kişiseldir; yalnızca şifresi girilmiş telefonda görünür. Herkese açık sayfada yalnızca dernek listeleri vardır: kişisel düğmeler, satırlara dokunma ve “Tepkilerimiz” şifresiz telefonda hiç görünmez.

- **Giriş:** ana sayfanın en altındaki “Bizim listemiz · giriş” bağlantısı. Şifre bir kez girilir, o telefonda saklanır.
- **Çıkış:** Bizim listemiz kartının altındaki “çıkış”. Şifre ve kişisel verilerin telefondaki kopyası silinir.
- Sunucu şifreyi tanımazsa (ör. şifre değiştirildiyse) telefon kendiliğinden çıkış yapar ve yeniden giriş ister.

## Bizim listemiz (kendi eklediğimiz ürünler)

Derneklerde olmayan ama güvendiğiniz ürünleri uygulamadan ekleyebilirsiniz. Eklenen ürün mavi “Bizim listemiz” etiketiyle görünür; yeşil/sarı/kırmızı kararı değiştirmez.

- **Kim:** her kişinin kendi ekleme şifresi vardır. Hangi adın yazılacağını şifre belirler; uygulamadan ad gönderilmez.
- **Ne zaman:** tarih ve saat sunucunun saatidir.
- **Düzeltme:** “Düzelt” ile yazım hatası ya da eksik bilgi tek adımda düzeltilir. Eski kayıt geçmişte “düzeltildi” olarak kalır; listede ilk ekleyen ve düzelten ayrı ayrı yazar.
- **Yeniden kontrol:** elle eklenen ürün 6 aydır kontrol edilmediyse yanında sarı “paketi yeniden okuyun” uyarısı çıkar, Bizim listemiz kartının başında da kaç ürünün zamanı geldiği yazar. Paketi okuyup **Kontrol ettim**’e dokununca kimin, ne zaman kontrol ettiği kaydedilir (bu kayıt da değiştirilemez); düzeltilen üründe eski hâline yapılan kontrol de sayılır.
- **Değiştirilemez kayıt:** satırlar silinmez. “Listeden çıkar” ürünü listeden kaldırır ama kaydı “Geçmiş” bölümünde, kimin ne zaman çıkardığıyla birlikte saklar. Veritabanındaki tetikleyiciler eklenme ve çıkarma kaydının sonradan düzenlenmesini engeller (`worker/schema.sql`).
- **Nerede:** Cloudflare Workers + D1 (ücretsiz katman), kodu `worker/`. Okuma da yazma da şifre ister.
- **Yedek:** günlük kontrol, her pazartesi, kişisel kısmın tamamını (Bizim listemiz, tepkiler, dokunma kayıtları, mekân notları) **şifreleyerek** `yedek/kisisel.enc` dosyasına yazar; değişiklik yoksa dokunmaz. Dosya herkese açık depoda durur ama şifresiz okunamaz (scrypt + AES-256-GCM). Şifre mayildiz’in şifresidir (GitHub’daki `ANAHTAR_1`); şifre değişirse eski yedekleri açmak için eski şifre gerekir. Açmak için: `YEDEK_SIFRE='…' python3 scripts/yedek.py ac yedek/kisisel.enc > kisisel.json`

## Tepkiler (beğendim, beğenmedim, favori, bize dokundu)

Herhangi bir ürün satırına (dernek listesi ya da Bizim listemiz) dokununca küçük bir pencere açılır. Her kişi kendi tepkisini verir; satırda baş harfle görünür (♥ M · 👎 H), pencerede tam adla.

- **Beğendim / Beğenmedim / Favori:** dokununca hemen kaydedilir ve pencere kapanır (satıra dokunmakla birlikte iki dokunuş); yanlışlıkla basıldıysa çıkan bildirimdeki **Geri al** eski hâline döndürür (bildirim 6 saniye kalır, üstündeyken kapanmaz). Beğendim ile beğenmedim birbirini dışlar; favori beğeni sayılır: hem beğenip hem favoriye eklemek için yalnız **Favori**’ye basılır (pencerede ve bildirimde de yazar). Beğenmeme nedeni pencere yeniden açılınca yazılıp **Kaydet** ile eklenir. “Bize dokundu” formu açıkken tepkiye dokunulursa yazılanlar kaybolmasın diye pencere açık kalır, onay pencerede görünür.
- **Bize dokundu (günlük):** listede olsa bile rahatsızlık yapan ürün için her olay ayrı kaydedilir: ne zaman, kim, ne oldu, **olası neden** (çapraz bulaşma şüphesi · gluten dışı bir şey ağır geldi: laktoz, gam, lif · aynı gün başka şüpheli bir şey yendi · bilmiyorum) ve **paket bilgisi** (parti no, son kullanma tarihi, üretici; market markalarını farklı fason firmalar üretebilir). Pencerede geçmiş listelenir (en yenisi üstte), herkes kendi kaydını silebilir. Ürünün satırında (“Dokundu 2 kez · …”) ve markanın kartında kırmızı uyarı olarak ikinizde de görünür.
- **Tat güvenlik değildir:** tepkiler yeşil/sarı/kırmızı kararı hiçbir zaman değiştirmez.
- **Ana sayfa:** “Tepkilerimiz” altında Dokunan, İkimiz de (ikinizin de beğendikleri, ortak alınacaklar için), Favori, Beğenilen ve Beğenilmeyen ürünler kimin ne dediğiyle listelenir. İki listedeki aynı ürüne verilen tepkiler tek satırda birleşir. Dernek listelerinden düşen bir ürün “Dernek listelerinde artık bu satır yok” uyarısıyla işaretlenir.
- **Kalıcı ürün numarası:** günlük derleme her dernek satırına bir numara verir (`data.json` içinde `u`). Satırın yazımı değişirse (ör. gramaj eklenirse) numara korunur; tepkiler ve kayıtlar bu numaraya bağlıdır. Emin olunamayan değişikliklerde yeni numara verilir; numaralar hiç yeniden kullanılmaz (`scripts/pipeline.py` → `assign_uids`).

### Bir kerelik kurulum

1. Cloudflare panelinde **Workers & Pages** sayfasını bir kez açın (hesabın `workers.dev` adresi böylece oluşur).
2. **My Profile → API Tokens → Create Token → “Edit Cloudflare Workers”** şablonu. *Account Resources* bölümünde yalnızca kendi hesabınızı seçin, oluşturun ve jetonu kopyalayın.
3. Depo → **Settings → Secrets and variables → Actions → New repository secret** ile üç gizli değer ekleyin:
   - `CLOUDFLARE_API_TOKEN`: 2. adımdaki jeton
   - `ANAHTAR_1`: birinci kişinin ekleme şifresi (en az 8 karakter; 3–4 kelimelik bir cümle iyi olur)
   - `ANAHTAR_2`: ikinci kişinin ekleme şifresi
4. **Actions → Bizim listemiz sunucusu → Run workflow.** Şifre değiştirmek için gizli değeri güncelleyip bu iş akışını yeniden çalıştırmak yeterli.

Görünen adlar `worker/wrangler.toml` içindeki `KISILER` satırındadır.

## Telefona ekleme

- **iPhone:** Safari’de açın → Paylaş → *Ana Ekrana Ekle*
- **Android:** Chrome’da açın → menü → *Ana ekrana ekle* / *Uygulamayı yükle*

Bir kez açıldıktan sonra liste telefona kaydedilir ve sonraki açılışlarda beklemeden telefondan gelir; internet varsa yenisi arka planda alınır, değiştiyse sayfa kendiliğinden yenilenir. İnternet yoksa başlıkta “çevrimdışı” yazar. Arama kutusu boşken son aramalar tek dokunuşla tekrarlanabilir.

**Markette gezinme:** aramada ve kategori sayfasında arama kutusunun solundaki **←** ana sayfaya götürür (başlığa dokunmak da öyle). iPhone’da ekranın sol kenarından sağa kaydırmak (Android’de geri tuşu) bir önceki ekrana döner: kategoride açılan markadan kategoriye, sonuçlardan açılan markadan sonuçlara, dokunulan yere. Açık bir pencere varsa önce onu kapatır. Alttaki **Yeni arama** aramayı temizleyip klavyeyi açar; arkasındaki boş şerit sayesinde satırların kararını kapatmaz. Uygulama 2 dakikadan uzun arka planda kaldıysa açılınca ana sayfa gelir; kısa geçişlerde ekran yerinde kalır, pencerede yazılmış ya da seçilmiş bir şey varsa ona dokunulmaz.

## Güncelleme

Her gün 10:33’te (Türkiye saati; GitHub yoğunken bir iki saat gecikebilir) GitHub Actions şunları yapar:

1. `scripts/fetch.py`: İstanbul ve Ankara sayfalarını WordPress veri arayüzünden, Çölyak Hastaları Derneği’nin Google Sites sayfalarını sayfanın kendisinden çeker. Google Sites içeriği sade HTML’e çevrilir (kalın, kırmızı ve altı çizili satırlar işaretli; her istekte değişen sınıf adları atılır), böylece içerik değişmedikçe kayıt da değişmez. Bu sitenin `robots.txt` dosyası yok (kısıt tanımlanmamış). Her sayfa günde bir kez, sıralı ve aralıklı istenir.
2. `scripts/update.py` + `scripts/pipeline.py`: satırları ayrıştırır, ürün düzeyinde eşleştirir, önceki listeyle karşılaştırır. Metni değişen satır (“Sakıpağa Labne” → “Sakıpağa Labne (light hariç)”) çıkarılan ya da eklenen değil, **değişen** sayılır. Karşılaştırma kategori kategoridir: “Sek” yoğurtta dururken yalnız kefirden çıkarılırsa ya da bir ürün “okumadan almayınız” bölümüne taşınırsa bu da değişikliktir; iki derneğin kategori notları (“Tüm markalar serbesttir”) ve şartlı başlıkları da izlenir.
3. `scripts/apply.sh`:
   - **Liste değiştiyse** `site/data.json` dosyasını günceller, sayfayı yeniden yayınlar ve **degisiklik** etiketli bir issue açar. Yayın bitince değişen satırlar telefonlara bildirilir (`pages.yml` → `scripts/duyur.py liste`).
   - **Değişmediyse** sayfa yeniden yayınlanmaz (her yayın telefona bütün dosyaları yeniden indirtir); yalnızca kontrol tarihi sunucuya yazılır, uygulama “Son kontrol”ü oradan okur. Haftada bir depoya da yazılır ve sayfa yayınlanır; bu kayıt GitHub’ın 60 gün hareketsiz kalan deponun zamanlanmış işlerini durdurmasını da önler.
   - **Yayın yolda kaldıysa** (ör. bir test düştü) ertesi günkü kontrol bunu fark eder, yayını yeniden başlatır ve GitHub bildirimi açar (`scripts/denetle.sh`). Değişikliğin haberi, yayını hâlâ takılı olsa da telefonlara o gün gider.

Veri şüpheli görünürse (bir listenin ya da gıda, ilaç gibi büyük bir bölümünün onaylı satırlarının %40’tan, küçük bir bölümünün %70’ten fazlası bir anda kaybolursa ya da “etiketi okunacak” ürünler topluca onaylı görünmeye başlarsa) sayfa olduğu gibi kalır ve issue açılır. Bir kaynak alınamazsa ertesi gün yeniden denenir; üç gün üst üste alınamazsa issue açılır ve telefonlara “Listeler kontrol edilemiyor” bildirimi gider. “Son kontrol” tarihi yalnızca İstanbul ve Ankara sayfalarının hepsi alındığında ilerler. Bilgi amaçlı Çölyak Hastaları listesi bunu durdurmaz: alınamazsa ya da onaylı satırları %40’tan fazla azalırsa önceki sürümü kullanılır ve durum bildirime yazılır. Google Sites düzenleme tarihi vermediği için bu listenin tarihi, içeriğinin değiştiğinin görüldüğü gündür.

Telefondaki liste 7 günden uzun süredir kontrol edilmediyse (uzun süre internetsiz kalındıysa ya da kontrol yapılamadıysa) başlıktaki tarih sarı görünür ve kaç gün olduğu yazar.

Elle çalıştırmak için: **Actions → Günlük liste kontrolü → Run workflow**. Hata ayıklama: aynı yerdeki **“Yalnızca kaynakları çek”** kaynakları çekip `ham-cekim` dalına yazar (derleme ve yayın yapmaz).

## Telefon bildirimi

Listede bir satır çıkarılınca, eklenince ya da değişince uygulama telefona kendi bildirimini gönderir; dokununca **Değişenler** ekranı açılır. Ayrı bir uygulama ya da hesap gerekmez.

- **Açmak:** giriş yapılmış telefonda ana sayfadaki **Bildirimleri aç**. Her telefonda bir kez yapılır. iPhone’da uygulama ana ekrana eklenmiş olmalı (iOS 16.4 ve üstü). **Kaynaklar ve diğer bölümler → Bildirimler** altında deneme bildirimi gönderilebilir ya da bildirim kapatılabilir; çıkış yapınca da kapanır.
- **Nasıl çalışır:** telefon, Apple’dan (Android’de Google’dan) aldığı adresi sunucuya kaydeder (`aboneler` tablosu); sunucu bildirimi yalnızca o telefonun açabileceği biçimde şifreleyip bu adrese gönderir (Web Push; `worker/src/bildirim.js`). Aynı değişiklik aynı telefona bir kez gider.
- **Anahtar:** sunucunun gönderici anahtarı (`VAPID_ANAHTARI`) ilk yayında GitHub Actions içinde üretilir, hiçbir yere yazılmadan Cloudflare’a gizli değer olarak yüklenir. Değişirse telefonlar bir sonraki açılışta kendiliğinden yeniden kaydolur.

## Kod düzeni

- **Görünüm:** yüzen kontroller (arama, sekmeler, “Yeni arama”, bildirim, pencere çerçevesi) Liquid Glass gibi buzlu cam; ürün kartları ve kararlar her zaman düz ve opak (markette okunurluk). Karar büyük ve kalın: kartın solunda kararın renginde şerit, büyük etiket ve işaret. iPhone’da “Kontrastı Artır” açıksa cam yerine opak zemin.
- **Sayfa (`site/`):** `index.html` iskelet ve ilk açılışta görünen bölümler, `app.css` görünüm, `js/` altında konularına göre betikler. Betikler ortak bir kapsamda şu sırayla çalışır: `temel` (yardımcılar, durum) → `cevrimdisi` → `kisisel` (giriş, Bizim listemiz) → `ekle` (ekleme/düzeltme formu) → `veri` → `liste` (arama, marka kartları) → `dogal` (doğal ürünler) → `tepki` → `bildirim` (telefon bildirimini açma, kapama) → `gorunum` → `baslat`. Derleme adımı yoktur.
- **Sürüm damgası:** yayında `scripts/surum.sh` stil ve betik adreslerine sürüm ekler (`app.css?v=…`); `sw.js` her sürümün dosyalarını kendi önbelleğinde birlikte tutar, böylece telefonda eski ve yeni sürüm karışmaz.
- **Liste derleyici:** `scripts/pipeline.py` giriş noktasıdır; kod `scripts/derle/` paketindedir ve her katman yalnızca kendinden öncekileri kullanır: `metin` → `kategoriler` → `markalar` → `ortak` → `sart` (satırın içindeki şartlar: hariç tutulan ürünler, etiketi oku kuralı, serbest notları) → `ayristir` (İstanbul ve Ankara sayfaları) → `chd` (Çölyak Hastaları Derneği sayfaları; bu listeye özgü marka sözlüğü `chd_sozluk`) → `mekan` (bütün kaynakların mekânları tek listede) → `yemek` (mekânda ne yenir) → `zenginlestir` → `esles` (iki listeyi eşleştirme) → `cikti` (data.json, kalıcı numaralar, çelişkiler). Üçüncü liste iki listenin eşleştirmesi bittikten sonra ayrıca işlenir (`cikti.add_chd`); onu eklemek iki listenin satırlarını ve kararlarını değiştirmez (testle denetlenir).
- **Sunucu (`worker/`):** `src/index.js` ve `src/bildirim.js` (telefona gönderim), veritabanı şeması `schema.sql`, var olan veritabanı için sırayla uygulanan `migrations/`.

## Testler

Sayfa da sunucu da yayınlanmadan önce testlerden geçer (**Actions → Testler**); bir test bile kalırsa yayın yapılmaz, canlı sürüm olduğu gibi kalır. Günlük güncelleme de bu kapıdan geçer.

- **Sunucu:** şifre ve gizlilik, ekleme/düzeltme/çıkarma, tepkiler, dokunma kayıtları, mekân notları, hatalı istekler.
- **İki telefon:** mayildiz ve heyybenbus aynı anda; giriş/çıkış, Bizim listemiz, tepkiler, dokunma günlüğü, mekân notları (güvenliydi ve geri al, bize dokundu, Gittiklerimiz, kendi kaydını silme), çevrimdışı açılış, gezinti (geri hareketi, açılan markadan geri dönüş, uzun aradan sonra ana sayfa), görünüm (cam kontroller, opak içerik, yüksek kontrast, açık ve koyu tema), erişilebilirlik.
- **Doğal ürünler ve “Ne yenir”:** tablodaki bütün adların tanınması, marka ve işlenmiş ürünün tanınmaması, kartın rengi ve sözleri, mekân kartının kaynağı, tarihi ve “yazmıyor” hâli, lokanta rehberi (`test_dogal`); liste notlarının ayrılması, elle kaydın doğru mekâna bağlanması ve dayandığı satır çıkınca düşmesi (`test_yemek`).
- **Kalıcı numara ve yedek:** yazımı değişen satırın ve yeniden derlenen mekânın numarasını koruması; şifreli yedeğin doğru açılması.
- **Üçüncü liste ve mekânlar:** Google Sites sayfasının sade HTML’e çevrilmesi, satır türleri (uyarı, koşullu, not), sayfa yapısı (firma blokları, numaralı firma listeleri, satır sonundaki marka, “X üretimi Y”, ürün adından kategori), mekân alanları, mekânların tek listede birleşmesi (il/ilçe, aynı mekânın birleşmesi, şubelerin ayrı kalması, yanlış konumun atılması), iki listenin sonucunun değişmemesi, çelişki kuralı, günlük güncellemenin bu listeyle davranışı (`test_chd_derle`); arayüzde bilgi satırları, gri bilgi kartı, çelişki kartı, ilaç barkodu, Mekânlar sekmesi (şehir seçimi, ilçe başlıkları, arama, yol tarifi bağlantısı) ve erişilebilirlik (`test_chd`). Test verisindeki örnek ÇHD satırları `tests/veri/chd_ekle.py` ile eklenir.
- **Günlük kontrol ve bildirim:** değişen, çıkarılan ve eklenen satırların ayrılması, bildirim metni, değişmeyen günde yayın yapılmaması, haftalık kayıt, kaynak alınamayınca üç gün bekleme, yarım kalan yayının ertesi gün tamamlanması (`test_gunluk`); sunucuda abonelik, şifreleme (RFC 8291 örneğiyle birebir), aynı bildirimin bir kez gitmesi (`test_bildirim_api`); uygulamada bildirimi açma, kapama, deneme, Değişenler ekranı ve “Son kontrol” tarihi (`test_bildirim`); betikten telefondaki ekrana kadar bütün zincir (`test_bildirim_uctan`).
- **Eşleştirme:** her kural küçük örneklerle; bütünü, elle okunup etiketlenmiş 800 satırla ve iki listenin 24 Aralık 2026 tarihli dondurulmuş kopyasıyla (`test_esles`, `tests/veri/esles_etiket.json`). Dernekler listeyi değiştirince bu test değişmez; bir kural değişip satırın sonucu değişirse o satır yeniden okunur. Kategori sayfasındaki ve karttaki etiketler `test_etiket` içindedir. `test_kart` aynı dondurulmuş listeyi derler, uygulamayı o veriyle açar ve 178 aramanın rengini, markasını ve cümlesini `tests/veri/kart_beklenen.json` ile karşılaştırır: tereyağı markaları, denetimde yanlış yeşil ya da yanlış kırmızı çıkan aramalar.
- **Şartlar ve kart rengi:** hariç tutulan ürün, uyarı, etiketi oku kuralı ve serbest notu kalıpları (`test_sart`); gerçek listenin bütün satırlarında kart renginin değişmez kuralları (`duman`). `scripts/derle/sart.py` içindeki `ELLE` tablosu kuralın okuyamadığı cümleleri tutar; cümle listede değişirse `test_sart` yeniden okunmasını hatırlatır.
- Arayüz testleri sabit bir test verisiyle (`tests/veri/data.json`) çalışır, liste değişse de bozulmaz; gerçek liste ayrıca kısa bir duman testinden geçer.

Yerelde: `npm ci --prefix tests` ve `pip install playwright`, sonra `bash tests/calistir.sh` (tek bir test için adını ekleyin: `bash tests/calistir.sh test_tepki`).

Kapsamlı arayüz denetimi (karar vermez, rapor üretir; yayını durdurmaz): `bash tests/calistir.sh denetim`. Bütün ekranları ve pencereleri açık, koyu ve yüksek kontrast temada gezer; erişilebilirlik, dokunma alanı (en az 44 px), taşma, dar ekran ve büyük yazı, yatay telefon, odak dönüşü, hız (gerçek listeyle, yavaş işlemci dahil) ve aramanın Türkçe harf / yazım hatası davranışını yazdırır.

## Telegram ya da başka bir kanal (isteğe bağlı)

Değişiklikleri telefon bildiriminin yanında Telegram’dan da almak için:

1. Telegram’da **@BotFather** → `/newbot` ile bir bot oluşturun; size bir jeton (token) verir.
2. Bota bir mesaj yazın (ya da ikinizin olduğu bir gruba ekleyin). Sonra tarayıcıda `https://api.telegram.org/bot<JETON>/getUpdates` adresini açıp `"chat":{"id": …}` değerini not edin.
3. Depo → **Settings → Secrets and variables → Actions → New repository secret**: `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID`.
4. **Actions → Günlük liste kontrolü → Run workflow** → “bildirim testi” kutusunu işaretleyip çalıştırın.

Telegram yerine ya da yanında `NOTIFY_WEBHOOK_URL` tanımlanabilir: mesaj bu adrese düz metin olarak gönderilir (ör. telefonda ntfy uygulamasıyla `https://ntfy.sh/<tahmin-edilmesi-zor-bir-ad>`).

## Kaynaklar

- Çölyakla Yaşam Derneği (İstanbul): [Glutensiz Gıdalar](https://colyak.org.tr/glutensiz-urunler/), [Glutensiz İlaçlar](https://colyak.org.tr/glutensiz-ilaclar/), [Makyaj ve Bakım](https://colyak.org.tr/glutensiz-sabun-sampuan-cilt-agiz-bakim-dis-macunlari-makyaj-urunleri-vb/), [Tıbbi Gıda Destekleri](https://colyak.org.tr/tibbi-gida-destekleri/)
- Çölyak Derneği (Ankara): [Glutensiz Yiyecek, İçecek ve İlaç Listesi](https://www.colyakankara.org.tr/glutensiz-ilac-ve-yiyecek-listesi)
- Çölyak Hastaları Yardımlaşma ve Dayanışma Derneği (İstanbul, bilgi amaçlı): [Glutensiz Yiyecekler](https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-yiyecekler), [Glutensiz İçecekler](https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-i%C3%A7ecekler), [Glutensiz İlaçlar](https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-ila%C3%A7lar), [Belediyelerce Faaliyete Geçen Glutensiz Kafeler](https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/belediyelerce-faaliyete-ge%C3%A7en-glutensiz-kafeler), [Glutensiz Mekanlar](https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-mekanlar)

Liste metinleri derneklere aittir ve sayfada olduğu gibi gösterilir. Bu sayfa onay vermez, yalnızca listeleri birleştirir. Dernekler, listede olsa bile ambalajdaki alerjen bilgisinin okunmasını önerir.

Sayfa arama motorlarına kapalıdır (`noindex`). Yazı tipi: Manrope (SIL Open Font License, `site/fonts/OFL.txt`).
