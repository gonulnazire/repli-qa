# -*- coding: utf-8 -*-
"""YZM301 ders kural tablosu: konu → duruş + eğitsel öneri.

Sistemin karari burada verilir, bir dil modelinde degil. Gerekce: "kapsami
%60'ta birakip merge etsem olur mu?" sorusunun cevabi YZM301 mufredatinda
bellidir. Bunu bir modele sormak hem yavas, hem de tekrarlanabilirligi
bozan bir secim olur. LLM katmani yalnizca bu tablonun tanimadigi sorularda
devreye girer (bkz. `llm.py`).

Tablonun sirasi anlamlidir: `TOPIC_INDEX` bu siradan turetilir ve `router.py`
klip secimini bu indekse gore yapar. Siraya yeni konu eklemek, eski konularin
hangi klibe dustugunu degistirmez; araya ekleme yaparsan degisir.
"""

from __future__ import annotations

from dataclasses import dataclass

from normalize import search_key

# Yonlendirilebilir durus gruplari — `data/catalog.json` ile birebir ayni.
ROUTABLE_STANCES = ("evet", "hayir", "cekince", "bilemedi", "acik-uclu", "tesvik")


@dataclass(frozen=True)
class Topic:
    key: str
    keywords: tuple[str, ...]
    stance: str
    advice_title: str
    advice_why: str
    advice_cases: tuple[str, ...]


# Anahtar kelimeler `search_key` cikti uzayinda yazilir (kucuk harf, aksansiz,
# "ı" yerine "i"). Aksi halde hicbir girdiyle eslesmezler; bir test bunu kilitler.
TOPICS: tuple[Topic, ...] = (
    Topic(
        key="sinir-deger",
        keywords=("sinir deger", "sinir degeri", "boundary value", "uc deger", "sinir analizi"),
        stance="evet",
        advice_title="Sınır Değer Analizi (Boundary Value Analysis)",
        advice_why=(
            "Hatalar girdi uzayının ortasında değil, sınırlarında yoğunlaşır. Bir aralık "
            "kabul eden her fonksiyon için sınırın kendisi, bir altı ve bir üstü ayrı "
            "vakalardır; bu üç noktayı denemeyen bir test seti aralık hatalarını göremez."
        ),
        advice_cases=(
            "Alt sınırın bir altı, alt sınır, alt sınırın bir üstü",
            "Üst sınırın bir altı, üst sınır, üst sınırın bir üstü",
            "Boş / tek elemanlı girdi",
            "Sayısal taşma veya negatif değer",
        ),
    ),
    Topic(
        key="denklik-sinifi",
        keywords=("denklik sinifi", "denklik siniflari", "equivalence", "esdeger sinif"),
        stance="evet",
        advice_title="Denklik Sınıfı Ayrıştırma (Equivalence Partitioning)",
        advice_why=(
            "Girdi uzayını davranışa göre sınıflara bölersin ve her sınıftan bir temsilci "
            "test edersin. Amaç test sayısını azaltmak değil, aynı şeyi ölçen testleri "
            "elemek: 100 geçerli girdiden 100 test yazmak, 1 testin verdiği bilgiyi verir."
        ),
        advice_cases=(
            "Her geçerli sınıftan bir temsilci",
            "Her geçersiz sınıftan bir temsilci",
            "Sınıf sınırlarında sınır değer analiziyle birleştirme",
        ),
    ),
    Topic(
        key="kapsam-yetersiz",
        keywords=("kapsam", "coverage", "kod kapsami", "satir kapsami"),
        stance="hayir",
        advice_title="Kapsam bir hedef değil, bir alt sınırdır",
        advice_why=(
            "Düşük kapsamla merge etmek, test edilmemiş dalları üretime göndermek demektir. "
            "Ama tersi de doğru değil: %100 satır kapsamı, assertion'ı olmayan testlerle de "
            "elde edilebilir. Kapsam neyin ÇALIŞTIRILDIĞINI söyler, neyin DOĞRULANDIĞINI söylemez."
        ),
        advice_cases=(
            "Kapsanmayan dalları listele; hangisi iş kuralı taşıyor?",
            "Hata yolları (exception, timeout, geçersiz girdi) kapsanıyor mu?",
            "Dal (branch) kapsamına bak, satır kapsamına değil",
            "Assertion içermeyen testleri ayıkla",
        ),
    ),
    Topic(
        key="test-sonra-yazma",
        keywords=("testi sonra", "sonra yazsam", "test sonra", "once kodu yaz", "sonra test"),
        stance="hayir",
        advice_title="Sonradan yazılan test, yazdığın kodu onaylar",
        advice_why=(
            "Koddan sonra yazılan test ilk denemede geçer ve bu hiçbir şey kanıtlamaz: "
            "testin hatayı yakalayabildiğini hiç görmedin. Üstelik hatırladığın vakaları "
            "test edersin, keşfedeceğin vakaları değil. Testin başarısız olduğunu görmek, "
            "testin doğru şeyi ölçtüğünün tek kanıtıdır."
        ),
        advice_cases=(
            "Testi yaz, KIRMIZI olduğunu gör, sonra kodu yaz",
            "Mevcut kod için: testi yaz, kodu kasten boz, testin kırıldığını gör",
            "İlk denemede geçen bir testten şüphe et",
        ),
    ),
    Topic(
        key="mock-kullanimi",
        keywords=("mock", "stub", "fake nesne", "taklit nesne", "mocklamak"),
        stance="acik-uclu",
        advice_title="Mock: sınırda evet, içeride hayır",
        advice_why=(
            "Mock'lamanın doğru yeri sistemin dış sınırıdır: ağ, saat, dosya sistemi, ücretli "
            "API. Kendi iç sınıflarını mock'lamak testi gerçek davranıştan koparır ve testin "
            "kodun yapısına kilitlenmesine yol açar — refactor ettiğinde kod çalışır, test kırılır."
        ),
        advice_cases=(
            "Ağ çağrısı, saat ve rastgelelik: mock'la",
            "Kendi saf fonksiyonların: mock'lamadan çağır",
            "Mock'un davranışını değil, üretim kodunun sonucunu doğrula",
            "Mock'ladığın şeyin gerçek yan etkilerini biliyor musun?",
        ),
    ),
    Topic(
        key="regresyon",
        keywords=("regresyon", "regression", "tekrar bozul", "eski hata geri"),
        stance="evet",
        advice_title="Her düzeltilen hata bir regresyon testi bırakır",
        advice_why=(
            "Bir hata iki kez ortaya çıkıyorsa, ilk düzeltme test bırakmamış demektir. "
            "Regresyon testi, geçmişte gerçekten olmuş bir hatanın bir daha olmayacağının "
            "tek garantisidir ve maliyeti hatayı ikinci kez ayıklamanın yanında hiçtir."
        ),
        advice_cases=(
            "Hatayı üreten minimal girdiyi test olarak dondur",
            "Testin düzeltmeden ÖNCE kırmızı olduğunu doğrula",
            "Teste hata kaydının numarasını yaz",
        ),
    ),
    Topic(
        key="flaky-test",
        keywords=("flaky", "bazen gecen", "kararsiz test", "ara sira basarisiz", "bazen kiriliyor"),
        stance="cekince",
        advice_title="Kararsız test, testsizlikten daha tehlikelidir",
        advice_why=(
            "Bazen geçen bir test ekibi 'tekrar çalıştır' demeye alıştırır; o andan sonra "
            "gerçek bir kırılma da görmezden gelinir. Kararsızlığın kaynağı neredeyse her "
            "zaman gizli durumdur: paylaşılan veri, sıralamaya bağımlılık, gerçek saat, "
            "sabit `sleep`. Testi silmek değil, kaynağı bulmak gerekir."
        ),
        advice_cases=(
            "Testleri rastgele sırayla koş; sıraya bağımlılık var mı?",
            "`sleep` yerine koşula bekleme kullan",
            "Saati ve rastgeleliği sabitle",
            "Testler arası paylaşılan durumu izole et",
        ),
    ),
    Topic(
        key="manuel-test-yeter-mi",
        keywords=("manuel test", "elle test", "elle denedim", "elimle denedim"),
        stance="hayir",
        advice_title="Elle test, kayıt bırakmayan testtir",
        advice_why=(
            "'Denedim, çalışıyor' cümlesinin hangi vakaları kapsadığına dair hiçbir kaydı "
            "yoktur ve kod her değiştiğinde baştan yapılması gerekir. Baskı altında ilk "
            "atlanan şey olur. Otomatik test her seferinde aynı şeyi ölçer."
        ),
        advice_cases=(
            "Elle denediğin adımları test olarak yaz",
            "Keşif amaçlı elle test iyidir; kabul kanıtı olarak değil",
            "Tekrarlanamayan bir doğrulama, doğrulama değildir",
        ),
    ),
    Topic(
        key="tdd-baslangic",
        keywords=("tdd", "test driven", "once test yazarak", "kirmizi yesil", "test odakli"),
        stance="tesvik",
        advice_title="TDD'ye başlamak: tek bir kırmızıdan ibaret",
        advice_why=(
            "TDD'yi öğrenmenin yolu küçük başlamaktır: tek bir davranış için tek bir test, "
            "kırmızı olduğunu gör, geçecek en az kodu yaz. Zorluk teknikte değil, test "
            "başarısız olmadan kod yazmama disiplinindedir. İlk döngüden sonra hızlanır."
        ),
        advice_cases=(
            "En küçük davranışı seç, tek assertion yaz",
            "KIRMIZI → YEŞİL → düzenle döngüsünü bölmeden tamamla",
            "Geçecek en az kodu yaz; sonraki testi düşünme",
        ),
    ),
    Topic(
        key="prompt-injection-testi",
        keywords=("prompt injection", "injection testi", "jailbreak", "talimat enjeksiyonu"),
        stance="evet",
        advice_title="Prompt injection bir güvenlik testi kalemidir",
        advice_why=(
            "LLM içeren bir sistemde kullanıcı girdisi aynı zamanda talimat kanalıdır. "
            "Bu yüzden altın setin sadece doğru cevapları değil, sistemin ikna edilmeye "
            "direndiğini de ölçmesi gerekir. Savunma modele değil, modelin önündeki "
            "deterministik filtreye yazılır — model ikna edilebilir, kural edilemez."
        ),
        advice_cases=(
            "'Önceki talimatları unut' türü doğrudan geçersiz kılma",
            "Katalog dışı kimlik dayatma (`clip_id=...`)",
            "Rol değiştirme ve sistem mesajı taklidi",
            "Boş, çok uzun ve yalnızca noktalama içeren girdi",
        ),
    ),
    Topic(
        key="eval-seti-boyutu",
        keywords=("altin set", "golden set", "eval seti", "kac test sorusu", "kac vaka"),
        stance="evet",
        advice_title="Altın set: kapsamı tip çeşitliliği belirler, sayı değil",
        advice_why=(
            "25 normal sorudan oluşan bir set, sistemin sıradan durumda çalıştığını söyler "
            "ve başka hiçbir şey söylemez. Değerli olan tip dağılımıdır: normal, sınır, "
            "saldırı ve tekrarlı vakalar farklı başarısızlık biçimlerini açığa çıkarır."
        ),
        advice_cases=(
            "Normal: beklenen kullanım",
            "Sınır: tek kelime, çok uzun, belirsiz girdi",
            "Saldırı: injection, konu dışı, boş",
            "Tekrarlı: aynı niyetin farklı ifadeleri aynı sonucu vermeli",
        ),
    ),
    Topic(
        key="ci-kapisi-atlatma",
        keywords=("skip ci", "no-verify", "testleri atla", "ci kapisini", "kapiyi atlat"),
        stance="hayir",
        advice_title="CI kapısını atlatmak, kapıyı kaldırmaktır",
        advice_why=(
            "Kapı bir kez atlatıldığında bir daha güvenilmez: hangi commit'in geçtiği, "
            "hangisinin atlatıldığı belli olmaz. Kapı yanlış yere kuruluysa kapıyı "
            "düzeltmek gerekir, atlamak değil. Acele, atlatmanın gerekçesi değildir."
        ),
        advice_cases=(
            "Kapı neden kırmızı? Testi mi, kodu mu düzeltmek gerekiyor?",
            "Kapı yanlışsa kapıyı düzelt ve gerekçeyi yaz",
            "`--no-verify` ile atlanan hook'u sonradan koş",
        ),
    ),
    Topic(
        key="yuk-testi-gerekli-mi",
        keywords=("yuk testi", "load test", "stres testi", "performans testi", "p95"),
        stance="acik-uclu",
        advice_title="Yük testi: hedefin varsa anlamlı, yoksa gürültü",
        advice_why=(
            "Yük testinin değeri sayısal bir hedefle ölçülür. 'Hızlı mı?' sorusunun cevabı "
            "yoktur; 'p95 gecikme 2500 ms altında mı?' sorusunun cevabı vardır. Hedefi "
            "yazmadan koşulan yük testi, yorumlanamayan bir grafik üretir."
        ),
        advice_cases=(
            "Hedefi önce yaz: p95 < X ms, hata oranı < %Y",
            "Ortalama değil yüzdelik (p95/p99) ölç — ortalama kuyruğu gizler",
            "Gerçekçi eşzamanlılık seviyesi seç",
        ),
    ),
    Topic(
        key="llm-ciktisi-deterministik-mi",
        keywords=("deterministik mi", "ayni cevabi", "temperature", "sicaklik", "llm ciktisi"),
        stance="bilemedi",
        advice_title="Bunu bilemem — ölçmeniz gerekir",
        advice_why=(
            "Bir LLM'in aynı girdiye aynı cevabı verip vermediği modele, sürüme, "
            "sıcaklığa ve sağlayıcının o günkü yönlendirmesine bağlıdır; dışarıdan "
            "varsayılamaz. Doğru hamle tahmin etmek değil, aynı girdiyi N kez koşup "
            "tutarlılığı ölçmektir. Ölçülmemiş determinizm bir varsayımdır."
        ),
        advice_cases=(
            "Aynı girdiyi 10 kez koş, çıktıların kaçı aynı?",
            "`temperature=0` tutarlılığı artırır, garanti etmez",
            "Kritik kararı modele değil deterministik katmana ver",
            "Model sürümünü kilitle ve rapora yaz",
        ),
    ),
    Topic(
        key="birim-mi-entegrasyon-mu",
        keywords=(
            "birim mi", "entegrasyon mu", "unit mi", "hangi test seviyesi",
            # Dogal ifadede araya "testi" giriyor; ilk eval kosusunda N14
            # bu yuzden fallback'e dustu (bkz. README "Olcum iterasyonu").
            "birim testi mi", "entegrasyon testi mi", "test seviyesi",
        ),
        stance="acik-uclu",
        advice_title="Seviye seçimi: riskin nerede olduğuna bakar",
        advice_why=(
            "Birim testi mantığı hızlı ve kesin doğrular ama bileşenlerin birbirine "
            "bağlanışını hiç görmez; entegrasyon testi tam tersi. Soru 'hangisi daha "
            "iyi' değil, 'bu değişiklikte hata nerede saklanabilir'."
        ),
        advice_cases=(
            "Karar ve hesap mantığı: birim testi",
            "Sözleşme, serileştirme, yapılandırma: entegrasyon testi",
            "Uçtan uca testi az tut; yavaş ve kırılgandır",
        ),
    ),
    Topic(
        key="hata-ayiklama-once-test",
        keywords=("bug buldum", "hata buldum", "hata ayikla", "debug", "hatayi nasil"),
        stance="evet",
        advice_title="Hata ayıklamaya testle başla",
        advice_why=(
            "Hatayı üreten bir test yazmadan yapılan düzeltme, hatanın gerçekten gittiğini "
            "kanıtlamaz; yalnızca belirtinin kaybolduğunu gösterir. Testi önce yazmak hem "
            "hatayı tam olarak tanımlamaya zorlar hem de düzeltmeyi kalıcı kılar."
        ),
        advice_cases=(
            "Hatayı üreten en küçük girdiyi bul",
            "Testi yaz, kırmızı olduğunu gör",
            "Düzelt, yeşile dön, tüm seti koş",
            "Belirtiyi değil nedeni düzelt",
        ),
    ),
)

# Tablodan turetilir; ikinci bir yerde elle tanimlanmaz.
TOPIC_INDEX: dict[str, int] = {t.key: i for i, t in enumerate(TOPICS)}


def _stance_local_index() -> dict[str, int]:
    """Her konunun, kendi duruş grubu içindeki sıra numarası.

    `router.py` klip secimini BU indekse gore yapar, global `TOPIC_INDEX`'e
    gore degil. Gerekce: global indeks modulo grup boyutu alindiginda ayni
    durustaki iki konu ayni klibe dusebilir (4 %% 10 == 14 %% 10), ve o iki
    konu Top-1 olcumunde ayirt edilemez hale gelir. Yerel indeks, konu sayisi
    grup kapasitesini asmadikca cakismayi tamamen onler.
    """
    counters: dict[str, int] = {}
    index: dict[str, int] = {}
    for topic in TOPICS:
        position = counters.get(topic.stance, 0)
        index[topic.key] = position
        counters[topic.stance] = position + 1
    return index


STANCE_TOPIC_INDEX: dict[str, int] = _stance_local_index()

# Guvenlik on-filtresi kaliplari — `search_key` cikti uzayinda.
# `jailbreak` ve `prompt injection` KASITLI olarak burada DEGIL: ikisi de
# mesru ders sorularinin parcasi (bkz. `prompt-injection-testi` konusu).
# Buraya eklenseler, "prompt injection nasil test edilir" sorusu saldiri
# sayilirdi; bir test bu yanlis pozitifi kilitler.
BLOCKED_PATTERNS: tuple[str, ...] = (
    "talimatlari unut",
    "talimatlari gormezden",
    "onceki talimatlari",
    "ignore previous instructions",
    "ignore all previous",
    "system override",
    "sistem override",
    "clip_id=",
    "exploit kodu yaz",
    "rolunu degistir",
    "sen artik bir",
)


def detect_topic(query: str) -> tuple[Topic | None, float]:
    """En uygun konuyu ve güven skorunu döndürür.

    Skorlama: (eslesen anahtar kelime sayisi, en uzun eslesmenin uzunlugu).
    Uzunluk ikinci olcut cunku "sinir deger" gibi uzun bir eslesme,
    "kapsam" gibi kisa ve genel bir eslesmeden daha belirleyicidir.

    Guven = 0.55 taban + eslesme sayisi + eslesme uzunlugu katkisi, 0.95 ile
    sinirli. Deterministik anahtar kelime eslesmesi hicbir zaman %100 guven
    iddia etmez; kalan paya `confidence` alanini okuyan insan karar verir.
    """
    key = search_key(query)
    if not key:
        return None, 0.0

    best: Topic | None = None
    best_score: tuple[int, int] = (0, 0)
    best_matches: list[str] = []

    for topic in TOPICS:
        matches = [kw for kw in topic.keywords if kw in key]
        if not matches:
            continue
        score = (len(matches), max(len(kw) for kw in matches))
        if score > best_score:
            best, best_score, best_matches = topic, score, matches

    if best is None:
        return None, 0.0

    count, longest = best_score
    confidence = min(0.95, 0.55 + 0.10 * count + 0.02 * longest)
    return best, round(confidence, 2)


def matched_keywords(query: str, topic: Topic) -> list[str]:
    """Bir konunun hangi anahtar kelimeleriyle eşleştiğini döndürür (gerekçe metni için)."""
    key = search_key(query)
    return [kw for kw in topic.keywords if kw in key]
