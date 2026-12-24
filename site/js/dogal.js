// Glutensiz Kontrol — Doğal ürünler: marka taşımayan et, balık, sebze, meyve, bakliyat, tahıl … ("biftek", "ıspanak", "mercimek").
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// Dernek listeleri marka sayar; bu ürünler orada aranmaz. Cevap yine derneklerindir: İstanbul da Ankara da beslenme sayfasında hangi
// doğal ürünün serbest, hangisinin yasak olduğunu yazar. Listelerden ayrı durur, liste kartlarının rengine karışmaz.
//   v: ok serbest · sart serbest ama sade olanı ya da ayıklanmışı · no glutenli
//   ad: "Görünen ad=aranınca bulunan öteki yazılışlar" · yan: adın yanında yazılabilen, ürünü değiştirmeyen sözcükler ("kemiksiz")
//   yap: ne yapmalı · ist, ank, chd: derneğin sözü; _…_ koştuğu şart (altı çizilir) · not: tek bir ürüne özgü uyarı
//   yap ve not içinde {a|b}: kartın altında listeden sonuç varsa a, yoksa b ("{aşağıdaki |}listeden seçin")
//   bas, kim: kartın hükmü ve derneklerin durumu, genel cümle yetmiyorsa
//   tek: grubun içinde adını yalnız bir derneğin andığı (ist, ank) ya da hiçbirinin anmadığı (yok) ürünler: "iki dernek de" denmez
const DG_TARIH = '2026-12-24';   // derneklerin beslenme sayfalarının okunduğu gün
const DG_SAYFA = {ist: 'https://colyak.org.tr/colyakla-yasam/', liste: 'https://colyak.org.tr/glutensiz-urunler/', ank: 'https://www.colyakankara.org.tr/glutensiz-ilac-ve-yiyecek-listesi'};
const DG_KARISMA = ' _(buğday, arpa, çavdar, yulaf unu ile karışmamış)_';
const DOGAL = [
  {id: 'sebze', n: 'Sebze, yeşillik, mantar', v: 'ok', yan: 'bebe bebek paketli cesit cesitleri beyaz siyah sari mor pembe turuncu yesil kirmizi yazlik kislik salcalik sofralik kizartmalik tursuluk guveclik',
    ad: 'Domates=çeri domates=cherry domates=cherry=kokteyl domates=salkım domates|Salatalık=hıyar|Biber=sivri biber=dolmalık biber=çarliston biber=çarliston=kapya biber=kapya=yeşil biber=köy biberi=taze kırmızı biber=taze acı biber|Patlıcan|Kabak=sakız kabağı|Balkabağı=bal kabağı|Patates|Tatlı patates|Soğan=kuru soğan=kırmızı soğan=mor soğan=arpacık soğan|Taze soğan=yeşil soğan|Sarımsak=sarmısak=kuru sarımsak|Havuç|Ispanak=yaprak ıspanak|Pazı|Semizotu=semiz otu|Marul=kıvırcık=göbek marul=aysberg=iceberg|Roka|Tere|Maydanoz=maydonoz|Dereotu|Taze nane|Taze kekik|Fesleğen=reyhan|Brokoli|Karnabahar|Lahana=beyaz lahana=kırmızı lahana=kara lahana=mor lahana|Brüksel lahanası|Pırasa|Kereviz=kereviz sapı|Pancar=kırmızı pancar|Turp=kırmızı turp|Bezelye|Taze fasulye=yeşil fasulye=ayşe kadın fasulye=ayşekadın fasulye=ayşe kadın|Taze bakla|Taze börülce|Taze barbunya|Bamya|Enginar=enginar kalbi=enginar çanağı|Kuşkonmaz|Mantar=kültür mantarı=istiridye mantarı=kestane mantarı|Taze zencefil|Yer elması|Asma yaprağı=bağ yaprağı=sarmalık yaprak=taze yaprak|Acur|Ebegümeci|Isırgan=ısırgan otu|Madımak|Kuzukulağı|Hindiba|Deniz börülcesi|Sebze=yeşillik',
    ist: 'Tüm sebze çeşitleri', ank: 'Patates dahil sebze ve meyvelerin tümü' + DG_KARISMA,
    yap: ['Yıkayıp rahatça yiyin.', 'Soslu, unlanmış ya da hazır karışık olanı ayrı bir üründür: paketini okuyun.'],
    not: {Patates: 'Dondurulmuş parmak patates unla kaplanmış olabilir: paketini okuyun.', Biber: 'Toz ve pul biber baharattır: açıkta satılana un katılmış olabilir.'}},
  {id: 'meyve', n: 'Taze meyve', v: 'ok', yan: 'cesit cesitleri beyaz siyah sari pembe yesil kirmizi cekirdeksiz',
    ad: 'Elma=yeşil elma=kırmızı elma=amasya elması=granny smith|Armut|Ayva|Muz|Portakal|Mandalina=klemantin=satsuma|Limon=misket limonu|Greyfurt|Çilek|Kiraz|Vişne|Kayısı|Şeftali|Nektarin|Erik=can eriği=yeşil erik=mürdüm eriği|Üzüm|İncir|Nar|Karpuz=dilim karpuz=karpuz dilimi|Kavun=dilim kavun|Kivi|Ananas|Mango|Avokado|Trabzon hurması=cennet hurması|Dut=karadut=beyaz dut|Böğürtlen|Ahududu=frambuaz|Yaban mersini=blueberry|Kızılcık|Aronya|Çağla=çağla badem|Yenidünya=malta eriği|Muşmula|Papaya|Pomelo|Kumkuat|Altın çilek|Alıç|Hindistan cevizi|Çarkıfelek|Ejder meyvesi=pitaya|Meyve',
    ist: 'Tüm meyve çeşitleri', ank: 'Patates dahil sebze ve meyvelerin tümü' + DG_KARISMA,
    yap: ['Yıkayıp rahatça yiyin.', 'Kurusu, suyu, reçeli ayrı birer üründür.'],
    not: {'Hindistan cevizi': 'Rendesi, unu ve sütü paketli üründür: markasını listeden seçin ya da alerjen uyarısını okuyun.'}},
  {id: 'et', n: 'Kırmızı et', v: 'ok', yan: 'dana kuzu sigir koyun keci oglak manda et kemikli kemiksiz yagli yagsiz az izgaralik haslamalik kavurmalik sotelik rostoluk fileto',
    ad: 'Kırmızı et=et=kurban eti|Dana eti=dana|Kuzu eti=kuzu|Sığır eti=sığır|Koyun eti|Keçi eti=oğlak eti|Manda eti|Deve eti|Biftek=steak|Bonfile|Antrikot|Kontrfile|Pirzola|Külbastı|Kuşbaşı|İncik|Gerdan=kuzu gerdan|Kürek=kürek eti|Kaburga|Döş|Nuar|Tranç|Dana but=kuzu but|Dana kol=kuzu kol|Kemik=ilik=ilikli kemik',
    ist: 'Sığır, dana, kuzu etleri _(una batırılmamış ve baharatlanmamış olmalıdır)_', ank: 'Et, tavuk, balık' + DG_KARISMA,
    tek: {ank: 'Koyun eti|Keçi eti|Manda eti|Deve eti', yok: 'Kemik'},
    yap: ['Sade parça et alın. Marine, terbiyeli, soslu, dilimlenmiş hazır et ve köfte ayrı birer üründür.', 'Kasaptan, köfte harcına ve galeta ununa değmemiş temiz bıçak ve tezgâhla kesmesini isteyin.']},
  {id: 'kiyma', n: 'Kıyma', v: 'sart', yan: 'dana kuzu sigir koyun tavuk pilic hindi yagli yagsiz az orta cekilmis koftelik dolmalik iki kere cift paketli',
    ad: 'Kıyma', kim: 'İki dernek de sade eti serbest sayıyor.',
    ist: 'Sığır, dana, kuzu etleri _(una batırılmamış ve baharatlanmamış olmalıdır)_', ank: 'Et, tavuk, balık' + DG_KARISMA,
    yap: ['Gözünüzün önünde, sade etten çektirin: aynı makineden köfte harcı, ekmek ya da galeta unu geçmiş olabilir.', 'Paketlide “içindekiler” yalnız et olmalı; köftelik karışım almayın.']},
  {id: 'sakatat', n: 'Sakatat', v: 'sart', yan: 'dana kuzu tavuk pilic sigir',
    ad: 'Ciğer=karaciğer|Yürek|Böbrek|İşkembe|Paça|Dil|Beyin|Dalak|Uykuluk|Taşlık|Kelle|Sakatat',
    bas: 'Sade olanı glutensiz; çorbası, kızartması çoğu zaman unlu', kim: 'Dernekler sakatatı ayrıca yazmıyor; sözleri et için.',
    ist: 'Sığır, dana, kuzu etleri _(una batırılmamış ve baharatlanmamış olmalıdır)_', ank: 'Et, tavuk, balık' + DG_KARISMA,
    yap: ['Sade olanı ettir, evde unsuz pişirin.', 'Dışarıda ciğer çoğu zaman unlanır, işkembe ve paça çorbası unla koyulaştırılır: sorun.']},
  {id: 'tavuk', n: 'Tavuk, hindi', v: 'ok', yan: 'tavuk pilic hindi et butun kemikli kemiksiz derili derisiz fileto bonfile pirzola gogus gogsu but kanat izgaralik sotelik haslamalik koy',
    ad: 'Tavuk=piliç|Tavuk göğsü=piliç göğsü|Tavuk but=piliç but|Tavuk kanat=piliç kanat=kanat|Tavuk baget=piliç baget|Hindi|Ördek|Kaz|Bıldırcın',
    ist: 'Kümes hayvanları etleri _(una batırılmamış ve baharatlanmamış olmalıdır)_', ank: 'Tavuk _(işlenmemiş olması koşuluyla; soslu ve işlem görmüşler hariç)_',
    tek: {ist: 'Hindi|Ördek|Kaz|Bıldırcın'},
    yap: ['Sade, çiğ olanı alın. Soslu, marine, pane, dilimlenmiş ve hazır tavuk ayrı birer üründür.'],
    not: {'Tavuk göğsü': 'Tavukgöğsü tatlısı ayrıdır: {aşağıdaki|listedeki} markalara bakın.'}},
  {id: 'balik', n: 'Balık, deniz ürünleri', v: 'ok', yan: 'balik fileto butun temizlenmis ayiklanmis dilim steak norvec',
    ad: 'Balık=dondurulmuş balık|Levrek=dondurulmuş levrek|Çipura|Hamsi=dondurulmuş hamsi|Somon=dondurulmuş somon|Alabalık|Uskumru|İstavrit|Palamut|Lüfer|Sardalya|Mezgit|Çinekop|Kefal|Zargana|Barbun|Kalkan|Dil balığı|Kılıç balığı|Orkinos|Morina|Sazan|Tekir|Karides=dondurulmuş karides|Midye|Kalamar|Ahtapot|Yengeç|Istakoz|İstiridye',
    ist: 'Taze ya da dondurulmuş balık; midye, karides, yengeç _(una batırılmamış, baharatlanmamış)_', ank: 'Balık _(işlenmemiş ve garnitürsüz olması koşuluyla)_',
    tek: {ist: 'Karides|Midye|Yengeç', yok: 'Kalamar|Ahtapot|Istakoz|İstiridye'},
    yap: ['Unlanmadan alın ve pişirin; unlu balığın kızardığı yağda pişmesin.'],
    not: {'Yengeç': 'Hazır “yengeç çubuğu” (surimi) buğday içerebilir: paketini okuyun.', Midye: 'Midye tava unlanır, yemeyin. Midye dolmanın içini sorun.', Kalamar: 'Kalamar tava unlanır, yemeyin. Dondurulmuş halkalar da unla kaplanmış olabilir: içindekilere bakın.'}},
  {id: 'yumurta', n: 'Yumurta', v: 'ok', yan: 'koy gezen tavuk bildircin haslanmis beyazi sarisi kahverengi beyaz', ad: 'Yumurta', ist: 'Yumurta', ank: 'Yumurta' + DG_KARISMA, yap: ['Rahatça yiyin.']},
  {id: 'bakliyat', n: 'Bakliyat', v: 'sart', yan: 'kuru ic kirik paketli acik cesit cesitleri iri beyaz',
    ad: 'Mercimek=kırmızı mercimek=yeşil mercimek=sarı mercimek=siyah mercimek|Nohut|Kuru fasulye=fasulye=kurufasulye=dermason fasulye=dermason=şeker fasulye=kırmızı fasulye=meksika fasulyesi=siyah fasulye|Acı bakla=termiye|Barbunya|Börülce|Kuru bakla=bakla|Maş fasulyesi=maş|Kuru bezelye=sarı bezelye|Soya fasulyesi=soya|Bakliyat=baklagil=kuru baklagil=kurubaklagil',
    ist: 'Bakliyatların tüm çeşitleri', ank: 'Kuru baklagillerin tümü' + DG_KARISMA,
    yap: ['Pişirmeden önce tepside ayıklayın, sonra yıkayın: arada buğday ya da arpa tanesi çıkabilir.', 'Bulursanız paketinde “glutensiz” yazanı alın; açıkta satılanı almayın.'],
    not: {Mercimek: 'ABD’de ayıklanan 25 paketin 2’sinden buğday ya da arpa tanesi çıktı (2022).', 'Soya fasulyesi': 'Soya sosu ayrıdır: çoğu buğdaylıdır.'}},
  {id: 'pirinc', n: 'Pirinç', v: 'sart', yan: 'pilavlik dolmalik tosya paketli acik',
    ad: 'Pirinç=baldo pirinç=osmancık pirinç=osmancık=basmati=basmati pirinç=yasemin pirinci=esmer pirinç=kepekli pirinç=beyaz pirinç=siyah pirinç=kırmızı pirinç=yabani pirinç=kırık pirinç',
    ist: 'Pirinç', ank: 'Pirinç ve pirinç unu' + DG_KARISMA,
    yap: ['Paketli alın, ayıklayıp yıkayın.', 'Dışarıda pilavda şehriye ya da bulyon olabilir: sorun.']},
  {id: 'misir', n: 'Mısır', v: 'sart', yan: 'kocan',
    ad: 'Mısır=taze mısır=süt mısır=koçan mısır=haşlanmış mısır=közlenmiş mısır|Patlatmalık mısır=cin mısır',
    ist: 'Mısır', ank: 'Mısır ve mısır unu' + DG_KARISMA,
    yap: ['Taze mısırı rahatça yiyin.', 'Mısır ununu ve irmiğini açıktan almayın, markasını {aşağıdaki |}listeden seçin.'],
    not: {'Patlatmalık mısır': 'Paketli tane alıp evde patlatın; dışarıda yalnız mısır patlatılan yerden alın.'}},
  {id: 'karabugday', n: 'Karabuğday (greçka)', v: 'sart', yan: '',
    ad: 'Karabuğday=kara buğday=greçka=karabuğday tanesi', kim: 'Ankara ayıklanıp yıkananı serbest sayıyor; İstanbul markasıyla onaylıyor.',
    ist: 'Greçka: buğdaygillerden değildir; _esmer ya da başka bir buğdayla karıştırılmamalıdır_', ank: 'Karabuğday _(dikkatli bir şekilde ayıklanıp yıkandıktan sonra)_',
    yap: ['Adında buğday geçer ama buğday değildir.', 'Ayıklayıp yıkayın. Bulursanız paketinde “glutensiz” yazanı alın; açıkta satılanı almayın.', 'Ununu ve ekmeğini {aşağıdaki |}listeden, markasıyla alın.']},
  {id: 'tane', n: 'Kinoa, darı ve öteki taneler', v: 'sart', yan: '',
    ad: 'Kinoa|Amarant|Teff|Darı=ak darı|Sorgum|Chia=chia tohumu|Keten tohumu|Kenevir tohumu|Susam|Haşhaş=haşhaş tohumu',
    yap: ['Buğday değildir, glutensizdir; ama tarlada ve değirmende buğday karışabilir.', 'Listedeki markayı ya da paketinde “glutensiz” yazanı alın.']},
  {id: 'donuk', n: 'Dondurulmuş sebze ve meyve', v: 'sart', yan: 'sade', ad: 'Dondurulmuş sebze=donuk sebze|Dondurulmuş meyve=donuk meyve|Parmak patates=dondurulmuş patates=dondurulmuş parmak patates=elma dilim patates=elma dilim=elma dilimi=patates kızartması',
    bas: 'Sade olanı glutensiz; kaplamalısı unlu olabilir', kim: 'Ankara sade olanın hepsini, İstanbul Superfresh’in sade ürünlerini serbest sayıyor.',
    ist: 'Superfresh: dondurulmuş _sossuz, sade_ patates; _işlenmemiş, sossuz_ sebze ve meyve', ank: 'Dondurulmuş _sossuz ve sade_ sebze ve meyve ürünlerinin hepsi serbesttir',
    yap: ['Yalnız sade olanı alın: içindekilerde un, kaplama ya da sos olmamalı.'],
    not: {'Parmak patates': 'Elma dilim, çıtır ve baharatlı çeşitler kaplamalı olabilir. Dışarıda, unlu yiyecekle aynı yağda kızaran patatesi yemeyin.'}},
  {id: 'kuruyemis', n: 'Çiğ kuruyemiş', v: 'sart', yan: 'cig kabuklu kabuksuz ic ici tuzsuz paketli acik',
    ad: 'Ceviz|Fındık|Badem|Antep fıstığı=şam fıstığı|Yer fıstığı|Fıstık|Kaju|Çam fıstığı=dolmalık fıstık|Ay çekirdeği=ayçekirdeği=çekirdek|Kabak çekirdeği|Pikan cevizi=pekan cevizi|Makademya|Kestane|Kuruyemiş=kuru yemiş',
    bas: 'Çiği glutensiz, kavrulmuşu olmayabilir', kim: 'İstanbul yalnız işlenmemiş, kabuklu olanı serbest sayıyor.',
    ist: 'Tüm _işlenmemiş, kabuklu_ kuruyemişler; _paketli, işlenmiş ve tuzlanmış olanlar gluten içerir_', chd: 'Bütün çiğ kuruyemişler serbest; alıp evde kavurabilirsiniz',
    yap: ['Çiğ, sade, en iyisi kabuklu alın; evde kavurun. Açıkta satılan içe unlu çerez bulaşmış olabilir.', 'Kavrulmuş, tuzlu, soslu olanı ancak {aşağıdaki |}listede adı varsa ya da paketinde “glutensiz” yazıyorsa alın.']},
  {id: 'kurumeyve', n: 'Kuru meyve', v: 'sart', yan: 'cekirdeksiz cekirdekli paketli acik',
    ad: 'Kuru üzüm|Kuru kayısı=gün kurusu|Kuru incir|Kuru erik|Kuru dut|Hurma=medjoul hurma=medine hurması|Kuru vişne=vişne kurusu|Turna yemişi|Kuş üzümü=kuşüzümü|Kuru meyve=meyve kurusu',
    chd: 'Açık alabilirsiniz; paketlenmiş satılanın içeriğini ve alerjen uyarısını okuyun',
    yap: ['Katkısız, una bulanmamış olanı alın.', 'Paketlide alerjen uyarısını okuyun ya da markasını {aşağıdaki |}listeden seçin.']},
  {id: 'baharat', n: 'Baharat', v: 'sart', yan: 'tane toz ogutulmus cekilmis kuru cubuk paketli acik cesit cesitleri',
    ad: 'Karabiber=kara biber|Kimyon|Kekik|Nane|Pul biber=kırmızı biber=acı biber|Toz biber=toz kırmızı biber=kırmızı toz biber|İsot|Sumak|Tarçın|Zerdeçal|Zencefil|Karanfil|Yenibahar|Kakule|Defne yaprağı=defne|Biberiye|Çörek otu=çörekotu|Muskat=muskat cevizi|Kişniş|Mahlep|Anason|Hardal tohumu|Kuru fesleğen=kuru reyhan|Kuru maydanoz|Kuru dereotu|Baharat',
    yap: ['Tane alıp evde öğütün ya da markasını {aşağıdaki |}listeden seçin.', 'Açıkta satılan toz baharatı ve karışım (köfte, tavuk harcı) almayın: un katılmış olabilir.']},
  {id: 'yag', n: 'Sıvı ve katı yağ', v: 'ok', yan: 'naturel sizma riviera rafine erken hasat',
    ad: 'Zeytinyağı=zeytin yağı|Ayçiçek yağı=ayçiçeği yağı|Mısırözü yağı=mısır yağı=mısır özü yağı|Fındık yağı|Kanola yağı|Susam yağı|Kuyruk yağı=iç yağı|Sıvı yağ',
    ist: 'Tüm katı ve sıvı yağ çeşitleri', ank: 'Zeytinyağı, ayçiçek yağı, tereyağı' + DG_KARISMA,
    tek: {ist: 'Mısırözü yağı|Fındık yağı|Kanola yağı|Susam yağı|Kuyruk yağı|Sıvı yağ'},
    yap: ['Rahatça kullanın. İçinde unlu yiyecek kızarmış yağı yeniden kullanmayın.']},
  {id: 'tuz', n: 'Tuz, su', v: 'ok', yan: 'icme kaynak deniz kaya himalaya sofra iyotlu damacana', ad: 'Tuz|Su', yap: ['Katkısız olanını rahatça kullanın.', 'Aromalı ya da baharatlı tuz karışımdır: paketini okuyun.']},
  {id: 'glutenli', n: 'Buğday, arpa, çavdar', v: 'no', yan: 'ince iri kalin orta esmer sari pilavlik koftelik tam kirmizi paketli acik',
    ad: 'Buğday=ekmeklik buğday=kavurga|Arpa=inci arpa|Arpa şehriye|Çavdar=çavdar ekmeği|Siyez=siyez buğdayı=siyez ekmeği=einkorn=kaplıca buğdayı|Karakılçık=karakılçık buğdayı|Kavılca=gernik=kavılca buğdayı=emmer=farro|Durum buğdayı=makarnalık buğday|Kamut=horasan buğdayı|Spelt=dinkel=kılçıksız buğday|Tritikale=triticale|Firik=firik bulguru|Yarma=aşurelik buğday=aşurelik=dövme=dövme buğday=döğme=gendime=göce=aşure|Bulgur=siyez bulguru=kısır|İrmik|Kuskus|Kepek=buğday kepeği|Ruşeym=buğday ruşeymi|Malt=arpa maltı=malt özü|Seitan=buğday proteini|Buğday nişastası|Buğday unu|Siyez unu|Çavdar unu|Arpa unu',
    ist: 'Buğday, arpa, çavdar ve yulaf katkılı her türlü ürün _kesinlikle tüketilmemeli_', ank: 'Buğday, çavdar ve unları _az miktarda bile olsa yasak_; yiyecekler _buğday, arpa, çavdar, yulaf unu ile karışmamış_ olmalı',
    yap: ['Hiçbir çeşidini yemeyin; “atalık”, “taş değirmen”, “ekşi mayalı” yazması glutensiz yapmaz.'],
    not: {Siyez: 'Siyez eski bir buğday türüdür; “çölyaklıya uygun” sözü doğru değil.', Bulgur: '{Aşağıda|Listede} adı yazanlar buğday değil, mısır ya da karabuğdaydır; yalnız onları alın.', 'Arpa şehriye': 'Adı arpa ama buğdaydan yapılır; o da glutenlidir.', 'İrmik': '{Aşağıdakiler|Listede adı yazanlar} mısır irmiğidir; yalnız onları alın.', Kuskus: 'Yalnız {aşağıda|listede} adı yazan glutensiz kuskusu alın.'}},
  {id: 'yulaf', n: 'Yulaf', v: 'no', yan: 'ezmesi tam organik sade paketli acik',
    ad: 'Yulaf=yulaf ezmesi=yulaf unu=yulaf kepeği', bas: 'Sıradan yulafı yemeyin', kim: 'İki dernek de sıradan yulafı yasak sayıyor.',
    ist: 'Buğday, arpa, çavdar ve yulaf katkılı her türlü ürün _kesinlikle tüketilmemeli_', ank: 'Yiyecekler buğday, arpa, çavdar, _yulaf unu ile karışmamış_ olmalı',
    yap: ['Sıradan yulafa tarlada ve değirmende buğday, arpa karışır.', 'Listede yalnız adı yazan glutensiz yulaflar var. Onlar bile bazı çölyaklılara dokunur: doktorunuza sormadan denemeyin.']}
];
// aynı ürünün kurutulmuşu ve dondurulmuşu ("kuru domates", "dondurulmuş bezelye"): kendi grubunun değil, bunların sözü geçerlidir.
// Çölyak Hastaları Derneği'nin "açık alabilirsiniz" sözü yalnız kuru meyve içindir, kuru sebzeye yazılmaz
const DG_KURU = {meyve: DOGAL.find(g => g.id === 'kurumeyve'), sebze: {id: 'kurusebze', n: 'Kuru sebze', v: 'sart',
  yap: ['Katkısız, sade olanı alın.', 'Paketlide alerjen uyarısını okuyun; açıkta satılana un bulaşmış olabilir.']}};
const DG_DONUK = DOGAL.find(g => g.id === 'donuk');
// ürünü değiştirmeyen sözcükler ve soru sözleri: "2 kg taze ıspanak", "bir demet maydanoz", "mercimek glutensiz mi?". Listedeki BOS'tan dardır:
// "ürünleri", "glutenli" ürünü değiştirir ("et ürünleri" sucuktur, salamdır)
const DG_BOS = /^(?:gluten(?:siz|free)?|free|tum|butun|hepsi|ve|ile|serbest)$/;
const DG_GENEL = new Set('taze cig sade dogal organik koy yerli yerel gunluk yikanmis tane kilo kilogram bir iki uc yarim ceyrek adet demet bag bas dis avuc kasa file cuval poset koli viyol buyuk kucuk iri boy olgun kasap kasaptan pazardan mi mu yenir yenirmi yenebilir yiyebilir miyim miyiz olur var icerir iceriyor colyak colyakli colyaklilar icin serbest yasak uygun'.split(' '));
let DG_AD = null;   // [{g, ad: 'Mercimek', w: ['kirmizi', 'mercimek']}]; uzun adlar önce: "kabak çekirdeği" kabak değildir
const dgAdlar = () => DG_AD || (DG_AD = DOGAL.flatMap(g => g.ad.split('|').flatMap(x => x.split('=').map((y, i, a) => ({g, ad: a[0], w: norm(y).split(' ')})))).sort((a, b) => b.w.length - a.w.length));
// "glutensizmi", "glutensiz midir" de sorudur
const dgNorm = q => norm(q).replace(/\b(glutensiz|glutenli|var|olur|serbest|yasak|yenir)m[iu](?:d[iu]r)?\b/g, '$1 mi').replace(/\bm[iu]d[iu]r\b/g, 'mi');
const dgSozler = q => { const n = dgNorm(q), soru = /\bm[iu]\b/.test(n); return n.split(' ').filter(t => t && (!MIKTAR.test(t) || t === 'kutu') && !DG_BOS.test(t) && !(soru && /^glutenli/.test(t))); };   // "kutu balık" konservedir
// aramanın TAMAMI bir doğal ürünün adı mı? Marka, işlenmiş hâli ya da bilinmeyen tek bir sözcük varsa ("namet biftek", "elma suyu") null
function dogalBul(q){
  const T = dgSozler(q), oz = T.filter(t => !DG_GENEL.has(t));
  if (!oz.length || T.some(t => t === 'kajun' || t === 'tatlisi')) return null;   // "kajun" kaju değil baharat karışımı, "patates tatlısı" tatlı patates değil
  // üç harfe kadar olan tek sözcük aynen yazılmalı: "eti" bir markadır, "et" değil; "ham" hamsi değildir
  const bul = ts => dgAdlar().find(a => {
    const kalan = ts.slice(), tek = oz.length === 1;
    for (const w of a.w){ const i = kalan.findIndex(t => t === w || (ayni(t, w) && !(tek && (w.length < 4 || t.length < 4)))); if (i < 0) return false; kalan.splice(i, 1); }
    return kalan.every(t => DG_GENEL.has(t) || a.g.yan.split(' ').some(y => y && ayni(t, y)));
  });
  const a = bul(T);
  if (a) return a.g.v === 'no' && /\bglutensiz\b/.test(dgNorm(q)) && !/\bm[iu]\b/.test(dgNorm(q)) ? null : {g: a.g, ad: a.ad};   // "glutensiz bulgur" mısırdandır
  for (const [rx, hal, on] of [[/^(?:kuru|kurusu|kurutulmus)$/, DG_KURU, 'Kuru '], [/^(?:dondurulmus|donmus|donuk)$/, {sebze: DG_DONUK, meyve: DG_DONUK}, 'Dondurulmuş ']]){
    const k = T.filter(t => !rx.test(t)), b = k.length && k.length < T.length ? bul(k) : null;
    if (b && hal[b.g.id]) return {g: hal[b.g.id], ad: on + b.ad.toLocaleLowerCase('tr')};
  }
  return null;
}
// türün listedeki adı başkaysa o adla aranır ("siyah zeytin" → Zeytin): bu türler için dernek "bütün markalar serbest" diyor
const DOGAL_ADI = {'siyah zeytin': 'zeytin', 'yesil zeytin': 'zeytin', cokelek: 'peynir', 'esmer seker': 'toz şeker', 'kup seker': 'kesme şeker', 'siyah cay': 'çay', 'yesil cay': 'çay', 'dokme cay': 'çay', soda: 'maden suyu', 'sade soda': 'maden suyu',
  adacayi: 'ada çayı', ihlamur: 'ıhlamur çayı', kusburnu: 'kuşburnu çayı', papatya: 'papatya çayı', melisa: 'melisa çayı', 'poset cay': 'çay', 'sari leblebi': 'leblebi', kornison: 'turşu'};
// yazılmakta olan ad ("bift", "ıspan") ve yazım hatası: öneri olarak gösterilecek adlar
function dogalOneri(q){
  const n = norm(q), out = new Set();
  if (n.replace(/ /g, '').length < 3) return [];
  dgAdlar().forEach(a => { if (a.w.join(' ').startsWith(n)) out.add(a.ad); });
  if (!out.size && n.length > 3 && !dgIslenmis(dgSozler(q))){   // en yakını, eşitse asıl adı yakın olanı önce: "piriç" Pirinç'tir, piliç (Tavuk) değil
    const yakin = dgAdlar().map(a => { const w = a.w.join(' '); return [w.length > 3 ? lev(n, w) + (w === norm(a.ad) ? 0 : 0.5) : 9, a.ad]; }).filter(x => x[0] < (n.length >= 9 ? 3 : 2));
    yakin.sort((x, y) => x[0] - y[0]).forEach(x => out.add(x[1]));
  }
  return [...out].slice(0, 6);
}
// aramanın içinde geçen doğal ürünler ("yafa portakal", "tavuk şiş"): bilinmeyen sözcük yüzünden kart çıkmaz ama sade hâli önerilir.
// Unlu ya da işlenmiş bir şey anlatan sözcük ("patates cipsi", "mercimek çorbası") ya da glutenli tahıl varsa boş: orada kırmızı kart doğrudur
const DG_TAM = /^(?:un|unu|unlu|kek|keki|bar|bari|suyu|sulu|salata|salatasi|pilav|pilavi|corba|corbasi|kofte|koftesi|dolma|dolmasi|sarma|sarmasi|tava|tavasi|guvec|guveci|bali|sutu|cayi|tozu|sote|una|topu|arasi|kusu|salca|salcasi|kavurma|kavurmasi)$/;
const DG_BASI = /^(?:ekme[kg]|sos|bore[kg]|pizza|nugget|kroket|pane|sinitzel|snitzel|unlan|kapli|gozleme|katmer|turta|kepek|pastirma|cips|citir|hamur|kurabiye|biskuvi|gofret|kraker|pure|ezme|makarna|eriste|sehriye|manti|lahmacun|pide|doner|durum|kebap|kebab|sandvic|burger|hamburger|sucu[kg]|jambon|fume|hazir|marine|terbiye|kapla|harc|karisim|cubu[kg]|gevre[kg]|musli|granola|kizar|bulyon|tatlisi|pasta|tart|baklava|kadayif|helva|sekerleme|sekeri|simit|pogaca|konserve|tursu|salam|bugday|arpa|cavdar|yulaf|bulgur|irmik|kuskus|malt|galeta|tarhana|urun|glutenli|schnitzel|tempura|halka|finger|parma[kg]|popcorn|topla|mucver|barbeku|acili|baharatli|dilimli|isli|tutsu|vegan|bitkisel|soyali|recel|marmelat|nisasta|arnavut)/;
const dgIslenmis = T => T.some(t => DG_TAM.test(t) || DG_BASI.test(t));
function dogalIcinde(q){
  let T = dgSozler(q); const out = new Set();
  if (dgIslenmis(T)) return [];
  for (const a of dgAdlar()){
    const yer = a.w.map(w => T.findIndex(t => t === w || (w.length > 2 && t.length > 3 && ayni(t, w))));
    if (yer.includes(-1) || new Set(yer).size < yer.length) continue;
    if (a.g.v === 'no') return [];
    out.add(a.ad); T = T.filter((t, i) => !yer.includes(i));
  }
  return [...out].slice(0, 4);
}
ICON.yaprak = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10z"/><path d="M2 21c0-3 1.9-5.4 5.1-6 2.4-.5 4.9-2 5.9-3"/></svg>';
const DG_V = {ok: ['c-ok', 'Serbest', 'Doğal hâliyle glutensiz'], sart: ['c-part', 'Dikkatle', 'Sade olanı glutensiz; karışmaya dikkat'], no: ['c-no', 'Yemeyin', 'Glutenli: yemeyin']};
const dgSoz = t => esc(t).replace(/_(.+?)_/g, '<span class="cond">$1</span>');
const dgYap = (t, liste) => esc(t.replace(/\{(.*?)\|(.*?)\}/g, (_, a, b) => liste ? a : b));
const dgTek = (g, ad) => Object.keys(g.tek || {}).find(k => g.tek[k].split('|').includes(ad));   // 'ist', 'ank', 'yok' ya da boş: iki dernek de anıyor
// ayrıntı: önce ne yapmalı, sonra derneklerin kendi sözü. ad boşsa (Doğal ürünler sayfası) ürüne özgü uyarıların hepsi
function dogalAyrinti(g, ad, liste){
  const tek = dgTek(g, ad), soz = ['ist', 'ank', 'chd'].filter(s => g[s] && !(tek === 'ist' && s === 'ank') && !(tek === 'ank' && s === 'ist'));
  const not = Object.entries(g.not || {}).filter(([a]) => !ad || a === ad).map(([a, t]) => ad || t.startsWith(a) ? t : a + ': ' + t);
  const isaret = s => g.v === 'no' ? ['m-no', ICON.no, 'Dernek yasak sayıyor'] : s === 'chd' ? ['m-chd', ICON.info, 'Bilgi: Çölyak Hastaları Derneği'] : ['m-ok', ICON.ok, 'Dernek serbest sayıyor'];
  return '<ul class="yap">' + g.yap.concat(not).map(t => '<li>' + dgYap(t, liste) + '</li>').join('') + '</ul>' +
    (soz.length ? '<ul class="ls">' + soz.map(s => { const [c, ic, tip] = isaret(s); return '<li class="li"><span class="src' + (s === 'chd' ? ' s-chd' : '') + '" title="' + SRCN[s] + ' derneği">' + SRC[s] + '</span><div class="tx">' + dgSoz(g[s]) + '</div>' +
      '<span class="mk ' + c + '" role="img" title="' + tip + '" aria-label="' + tip + '">' + ic + '</span></li>'; }).join('') + '</ul>' : '');
}
function dogalKart({g, ad}, liste){   // liste: kartın altında listeden sonuç var mı
  const kim = {ist: 'İstanbul serbest sayıyor, Ankara ayrıca yazmıyor.', ank: 'Ankara serbest sayıyor, İstanbul ayrıca yazmıyor.', yok: 'Dernekler adını ayrıca yazmıyor; sözleri ' + g.n.split(',')[0].toLocaleLowerCase('tr') + ' için.'}[dgTek(g, ad)] ||
    g.kim || (g.v === 'no' ? 'İki dernek de yasak sayıyor.' : g.ist && g.ank ? 'İki dernek de serbest sayıyor.' : '');
  return '<article class="card dogal v-' + g.v + '"><div class="verdict"><span class="dot">' + (g.v === 'no' ? ICON.no : ICON.yaprak) + '</span><div><p class="vt" role="heading" aria-level="2">' + esc(ad) + '</p>' +
    '<p class="vs"><b class="k">' + (g.bas || DG_V[g.v][2]) + '</b>' + (kim ? ' · ' + kim : '') + '</p></div></div><div class="cats"><div class="crow">' + dogalAyrinti(g, ad, liste) + '</div></div></article>';
}
// ---- "Doğal ürünler" sayfası (#k-dogal): bütün gruplar, serbest olandan yasak olana; satıra dokununca ayrıntısı açılır
const dgSay = g => g.ad.split('|').map(x => x.split('=')[0]);
function dogalSayfa(){
  const bolum = (v, ad) => { const gs = DOGAL.filter(g => g.v === v); return '<div class="sec" role="heading" aria-level="2"><span>' + ad + '</span><span>' + gs.length + '</span></div><div class="card">' + gs.map(g => {
    const k = 'dogal|' + g.id, ac = st.open.has(k), adlar = dgSay(g).filter(a => a !== g.n);
    return '<button class="brow" data-ob="' + k + '" aria-expanded="' + ac + '"><span class="lft"><span class="bn">' + esc(g.n) + '</span>' + (adlar.length && !ac ? '<span class="pv">' + esc(adlar.join(' · ')) + '</span>' : '') + '</span>' +
      '<span class="chip ' + DG_V[g.v][0] + '">' + DG_V[g.v][1] + '</span></button>' + (ac ? '<div class="bdet">' + (adlar.length ? '<p class="small">' + esc(adlar.join(', ')) + '</p>' : '') + dogalAyrinti(g, '') + '</div>' : '');
  }).join('') + '</div>'; };
  return '<button class="back" data-back="1">' + ICON.back + 'Tüm kategoriler</button><h2>Doğal ürünler</h2><p class="small">Marka taşımayan et, sebze, bakliyat dernek listelerinde aranmaz. İki derneğin beslenme sayfası bunlar için ne diyor:</p>' +
    bolum('ok', 'Sade hâliyle yenir') + bolum('sart', 'Dikkat ister') + bolum('no', 'Glutenli') + dogalKaynak();
}
const dogalKaynak = () => '<p class="foot">Kaynak: <a href="' + DG_SAYFA.ist + '" target="_blank" rel="noopener">İstanbul, Çölyakla Yaşam</a> ve <a href="' + DG_SAYFA.liste + '" target="_blank" rel="noopener">Glutensiz Gıdalar</a>; <a href="' + DG_SAYFA.ank + '" target="_blank" rel="noopener">Ankara, Güvenli Yiyecekler</a> (' + fmtDate(DG_TARIH) + ' tarihinde okundu).</p>';
const dogalKutu = () => '<button class="cat dgt" data-cat="dogal"><span class="dot" aria-hidden="true">' + ICON.yaprak + '</span><span><span class="n">Doğal ürünler</span><span class="s">Et, balık, sebze, meyve, bakliyat, tahıl: hangisi yenir?</span></span></button>';
