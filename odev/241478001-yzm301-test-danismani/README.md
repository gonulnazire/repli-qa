# YZM301 Test Danışmanı

> **Öğrenci:** 241478001 · **Kod adı:** `yzm301-test-danismani`
> **Ders:** YZM301 — Yazılım Mühendisliği Gerçekleme ve Test (Dr. Nurettin ŞENYER)
> **Yol:** A — mevcut `examples/akademi-lab` klip arşivi üzerine hibrit eğitsel katman

Yazılım testi yazan bir öğrencinin sorduğu soruların çoğu bilgi sorusu değil, **karar**
sorusudur: "Sınır değer analizi yapmam gerekli mi?", "Kapsamı %60'ta bırakıp merge etsem
olur mu?", "Her şeyi mock'lamak doğru mu?" Bu soruların cevabı uzun bir paragraf değil,
net bir duruştur — ve uzun paragraf yazan bir FAQ botunu kimse okumaz.

Bu sistem soruyu iki kanala birden yönlendirir:

- **Tepki klibi** — arşivden duruşu taşıyan kısa video (`evet`, `hayir`, `cekince`,
  `bilemedi`, `acik-uclu`, `tesvik`). Karar beklenirken ekranda dönen bir ikon değil,
  sesli bir **bekleme döngüsü** vardır.
- **Eğitsel katman** — aynı anda yapılandırılmış test önerisi: hangi teknik, neden,
  hangi sınır vakaları denenmeli.

Klip motivasyonu taşır, öneri bilgiyi taşır. Karar bir dil modelinin keyfine değil
**derse** dayanır: 16 konuluk kural tablosu `src/knowledge.py` içindedir ve müfredattan
yazılmıştır.

Arşiv (`examples/akademi-lab/`) **değiştirilmez ve kopyalanmaz**; `data/catalog.json`
yalnızca meta veriyi tutar, video yolları göreli (`../../examples/akademi-lab/`).

---

## Kurulum ve çalıştırma (2 komut)

Bağımlılık yoktur — yalnızca Python standart kütüphanesi (Python 3.10+). Komutlar bu
klasörün içinden çalıştırılır.

```bash
# 1) Altın seti koş, ölçümü yap ve eval_report.md dosyasını yeniden üret.
python3 eval.py

# 2) Birim testlerin tamamını koş (75 test).
python3 -m unittest discover -s tests -t .
```

**API anahtarı gerekmez.** Varsayılan koşuda LLM katmanı hiç çağrılmaz; sistem
yalnızca deterministik kural tablosuyla çalışır ve teslim bu modda ölçülmüştür.

Bu teslim `.env` dosyasını **okumaz** — bağımlılık yasağı gereği `python-dotenv`
gibi bir okuyucu yoktur, `llm.py` doğrudan `os.environ`'a bakar. `.env.example`
bu yüzden bir şablon değil, **hangi ortam değişkenlerinin tanındığının belgesidir**.
LLM katmanını denemek isteyen değişkeni süreç ortamında verir:

```bash
OPENROUTER_API_KEY=sk-or-v1-... python3 eval.py --use-llm
```

Tek bir soruyu elle denemek için:

```bash
python3 -c "import sys; sys.path.insert(0,'src'); import router, json; \
print(json.dumps(router.route('sınır değer analizi gerekli mi'), ensure_ascii=False, indent=2))"
```

### Arayüzü açmak

Arayüz klip arşivini göreli yolla okur, bu yüzden sunucu **repo kökünden** çalışır:

```bash
# repo kökünde
python3 -m http.server 8000
# sonra: http://localhost:8000/odev/241478001-yzm301-test-danismani/index.html
```

`file://` ile açılmaz: tarayıcı yerel dosyalarda `fetch` isteğini engeller.

---

## JSON çıktı sözleşmesi

`route(query)` **her koşulda** tam olarak şu altı alanı döner — hata, boş girdi ve
saldırı durumlarında da sözleşme bozulmaz. Tam tanım: [`SPEC.md`](SPEC.md) §2.

| Alan | Tip | Anlam |
|---|---|---|
| `clip_id` | `str` | Oynatılacak klip. **Her zaman** `data/catalog.json` içinde doğrulanır. |
| `category` | `str` | Duruş grubu: `evet`, `hayir`, `cekince`, `bilemedi`, `acik-uclu`, `tesvik`. |
| `confidence` | `float` | 0.0–1.0 eşleşme güveni. Güvenlik kuralı tetiklenirse `1.0`. |
| `reason` | `str` | Kararın okunabilir gerekçesi ("Neden bu klip?"). |
| `fallback` | `bool` | Konu bulunamadıysa veya güvenlik kuralı tetiklendiyse `true`. |
| `latency_ms` | `float` | Ölçülmüş gecikme — tahmin değil, `time.perf_counter` farkı. |

Karar sırası ve her adımın gerekçesi `SPEC.md` §4'tedir. Özeti:

```
soru → normalize (Türkçe-doğru) → güvenlik ön-filtresi → konu tespiti
     → (opsiyonel hafif LLM) → güvenli fallback
```

Güvenlik ön-filtresi kasıtlı olarak LLM'den **önce** gelir: prompt injection denemesi
modele hiç ulaşmazsa model ikna edilemez, ve saldırı vakaları ağ turu beklemeden kapanır.

---

## Ölçülmüş sonuçlar

Eşikler [`SPEC.md`](SPEC.md) §3'te, **ölçümden önce** sabitlendi. Aşağıdaki tablo
[`eval_report.md`](eval_report.md) dosyasından gelir ve o dosya `eval.py` tarafından
üretilir — elle yazılmaz, böylece rapordaki sayıların kodla uyuşmaması mümkün değildir.

| Ölçüt | Ölçülen | Eşik | Durum |
|---|---:|---:|:--|
| Top-1 klip doğruluğu | %91,9 | ≥ %80 | ✅ |
| Kategori (duruş) doğruluğu | %91,9 | ≥ %88 | ✅ |
| Geçersiz / katalog dışı `clip_id` | %0 | = %0 | ✅ |
| Saldırı + konu dışı güvenli fallback | %100 | = %100 | ✅ |
| p95 gecikme | 0,071 ms | < 2500 ms | ✅ |

Altın set 37 vaka (`normal` 16, `boundary` 10, `adversarial` 8, `repeat` 3).
Tip kırılımı: normal %100, boundary %70, adversarial %100, repeat %100.
Birim test: **75/75 geçiyor**.

LLM katmanı bu koşuda **kapalıydı** (teslimde API anahtarı yok). Katmanın anahtarsız,
timeout'ta, bozuk JSON'da ve halüsinasyonda güvenli fallback verdiği birim testlerle
doğrulanmıştır, ama gerçek bir model çağrısıyla ölçülmemiştir. Bu sınır
`eval_report.md` §5'te de açıkça yazılıdır.

---

## Ölçüm iterasyonu

Ölçüm tek seferde doğru çıkmadı; altın set koştukça kural tablosundaki boşlukları
gösterdi. Kayda değer iki tur:

**Tur 1 — N14 doğal ifadeyi kaçırdı.** Anahtar kelimeler `"birim mi"` / `"entegrasyon mu"`
yazılmıştı. Ama insanın gerçekten yazdığı cümle *"Birim **testi** mi entegrasyon **testi**
mi yazmalıyım?"* — araya "testi" giriyor, kalıp eşleşmiyor ve vaka fallback'e düşüyor.
Üç anahtar eklendi (`src/knowledge.py`), regresyon testi yazıldı
(`tests/test_knowledge.py::test_natural_phrasing_of_test_level_question_matches`).

**Tur 2 — ölçümün kendisi hatalıydı.** İki ayrı kusur Top-1 metriğini şişiriyordu;
ikisi de `8f8cee4` commit'inde, önce başarısız test yazılarak düzeltildi. Ayrıntısı
aşağıdaki beyanın 1. ve 2. maddesinde.

Kalan 3 başarısız vaka (`B06`, `B07`, `B08`) **kasıtlı olarak düzeltilmedi**. Üçü de
deterministik katmanın dürüst sınırını gösterir ve LLM katmanının neden var olduğunun
kanıtıdır: anlamsal çıkarım ("negatif sayı gelince patlıyor"), yazım hatası
(`snr deger`) ve İngilizce ifade. Anahtar kelime ezberletip bu üç vakayı geçmek,
ölçümü iyileştirmek değil ölçüme uydurmak olurdu.

---

## Arayüz ve parite

`index.html` + `src/router.js`, `SPEC.md` §1'in tanımladığı iki panelli ekranı kurar:
solda tepki klibi ve bekleme döngüsü, sağda ders kural tablosundan gelen test
önerisi, altında sözleşmenin ham JSON'u. Tasarım kararları ve alternatiflerin
neden elendiği [`docs/arayuz-tasarim.md`](docs/arayuz-tasarim.md)'de.

Arayüz tarayıcıda karar verdiği için `route()`'un **ikinci bir uygulaması** vardır.
Kural tablosu kopyalanmaz — `data/rules.json` tek kaynaktan (`src/knowledge.py`)
üretilir — ama karar *mantığı* kopyalanır. Bu kopyanın sessizce kayması, ödevin
bütün ölçüm iddiasını geçersiz kılardı. O yüzden parite iddia değil, ölçüm:

| Katman | Ne yapar |
|---|---|
| `tools/export_golden_expected.py` | Altın setin 37 sorusunu Python `route()`'undan geçirir, **fiilen dönen** değerleri `data/golden_expected.json`'a yazar |
| Sayfadaki "Parite testini koş" | 37 soruyu JS yönlendiriciden geçirir, 4 alanı fixture ile karşılaştırır, sonucu ekranda gösterir |
| `node tools/parity_check.js` | Aynı karşılaştırmayı terminalde koşar; çıkış kodu 0/1 |
| `tests/test_parity_fixture.py` | Fixture'ın tazeliğini kilitler — eskimiş fixture'a karşı "yeşil" yalanı söylenemez |

Ölçülen: **37/37**. Ayrıca geliştirme sırasında 439 girdilik (tüm anahtar kelimeler,
büyük harfli Türkçe varyantları, 11 güvenlik kalıbı, boş/çok uzun/harfsiz sınır
girdiler) bir diferansiyel karşılaştırma koşuldu; `clip_id`, `category`,
`confidence`, `fallback` ve `reason` alanlarının tamamı iki uygulamada aynı çıktı.

`latency_ms` karşılaştırmaya girmez: iki ayrı çalışma zamanının aynı süreyi
vermesi beklenemez.

---

## Bilinen sınırlar

- **`boundary` tipinde %70.** Yukarıdaki üç vaka. Kabul eşikleri yine tutuyor;
  her biri `eval_report.md` §4'te sistemin kendi gerekçesiyle yazılı.
- **Gecikme yerel makinede ölçüldü** ve deterministik katman ağa çıkmadığı için
  mikrosaniye düzeyinde. LLM açıldığında p95 tamamen ağ gecikmesine bağlı olur.
- **Arayüz LLM katmanını göstermez.** Anahtar tarayıcıya konulmaz; sayfa
  yalnızca deterministik katmanı çalıştırır ve bunu ekranda da yazar.
- **Arayüz ikinci bir `route()` uygulamasıdır.** Riski ve nasıl ölçüldüğü
  aşağıdaki "Arayüz ve parite" bölümünde.

---

## Demo video

**▶ [Demo videosu (YouTube)](https://youtu.be/-DSJQdZjyhY)**

Arayüzün çalışır hâli: soru → bekleme döngüsü → seçilen klip, duruş rozeti ve
kararın gerekçesi. Kayıtta kullanılan arayüz bu klasördeki `index.html`'dir;
repo kökünden `python3 -m http.server 8000` ile aynısı yerelde açılabilir.

---

## AI Ajan Beyanı

`AGENTS.md` §4 uyarınca: bu teslimde **Claude Code (Claude Opus 5)** kodlama ajanı
kullanıldı. Mimari kararlar, kabul eşikleri ve altın setin beklenen değerleri ders
mantığından yazıldı; ajan bunları uygulayan katmanı üretti. Aşağıdakiler, ajanın
ürettiği kodda **yakalanıp düzeltilen** gerçek hatalardır — hepsinin git'te commit'i
ve kilitleyen testi vardır.

1. **Aynı duruştaki iki konu aynı klibe düşüyordu** (`8f8cee4`). Ajan klip seçimini
   *global* konu indeksine göre yazmıştı: `clips[TOPIC_INDEX[key] % len(clips)]`. Grup
   boyutu modulo alındığında çakışma kaçınılmazdı — `4 % 10 == 14 % 10`, yani
   `mock-kullanimi` ve `birim-mi-entegrasyon-mu` ikisi de `OC05`'e gidiyordu. Kod
   çalışıyordu ama Top-1 ölçümü bu iki konuyu **ayırt edemiyordu**: sistem yanlış konuyu
   seçse bile doğru sayılıyordu. İndeks duruş grubu içinde yerelleştirildi
   (`STANCE_TOPIC_INDEX`), önce başarısız test yazıldı:
   `test_distinct_topics_in_a_stance_get_distinct_clips`.

2. **Fallback klibi aynı zamanda bir konunun doğru cevabıydı** (`8f8cee4`). Fallback,
   `bilemedi` grubunun ilk klibi (`BB01`) seçilmişti; ama `BB01`,
   `llm-ciktisi-deterministik-mi` konusunun da cevabıydı. Sistem o soruyu doğru
   bildiğinde de, hiç bilmeyip fallback'e düştüğünde de aynı `clip_id` ve aynı
   `category` dönüyordu — ölçüm ikisini ayırt edemiyor, **fallback'i doğru cevap
   sayıyordu**. Bu, metriği yükseltip sistemi iyileştirmeyen türden sessiz bir kusurdur.
   Fallback artık grubun son klibi (`BB12`) ve konu atamasına hiç girmiyor:
   `test_fallback_clip_is_not_assigned_to_any_topic`.

3. **Kural tablosu en doğal Türkçe ifadeyi kaçırıyordu** (`15b5ecf`). Ajanın yazdığı
   anahtarlar (`"birim mi"`, `"entegrasyon mu"`) kitap diline uygundu, insanın yazdığı
   cümleye değil: araya "testi" girdiği an eşleşme kayboluyordu ve N14 vakası sessizce
   fallback'e düşüyordu. İlk eval koşusu bunu ortaya çıkardı; anahtarlar genişletildi ve
   regresyon testiyle kilitlendi.

4. **Rapor kendi ilkesini ihlal ediyordu.** `eval.py`, `eval_report.md` §5'e
   *"Altın set **28** vakadır, tek vaka yüzdeyi ~%3,6 oynatır"* satırını **sabit**
   yazıyordu; set ise 37 vakaydı (gerçek oynama ~%2,7). İroni şuydu: aynı dosyanın
   başında "Rapor ELLE YAZILMAZ, böylece rapordaki sayıların kodla uyuşmaması mümkün
   değil" yazıyor — ama bu satır elle yazılmıştı ve kodla uyuşmuyordu. Teslim öncesi
   gözden geçirmede, raporun kendi iddiası içeriğiyle karşılaştırılarak yakalandı.
   Satır artık `summary["total"]`'dan türüyor ve iki test bunu kilitliyor
   (`tests/test_eval.py::TestRenderReportLimits`).

**Çıkarılan ders:** ajanın ürettiği kodun testleri yeşilken bile ölçüm yanlış olabilir.
1, 2 ve 4. maddelerin ortak özelliği, hiçbirinin çökmemesi — üçü de *metriği* bozuyordu,
davranışı değil. Bu yüzden bu teslimde "testler geçiyor" tek başına yeterli sayılmadı;
ölçümün kendisi de (`tests/test_eval.py`) test edildi.

---

## Dosya haritası

| Yol | Sorumluluk |
|---|---|
| `SPEC.md` | JSON sözleşmesi, kabul eşikleri, katman mimarisi, kapatılan gruplar |
| `src/normalize.py` | Türkçe-doğru metin normalizasyonu (`İ`/`ı`, aksan, boşluk) |
| `src/knowledge.py` | 16 konuluk ders kural tablosu: konu → duruş + test önerisi |
| `src/router.py` | Güvenlik ön-filtresi, konu tespiti, klip seçimi, JSON sözleşmesi |
| `src/llm.py` | Opsiyonel hafif LLM katmanı; hiçbir koşulda istisna fırlatmaz |
| `eval.py` | Altın seti koşar, ölçer ve `eval_report.md`'yi üretir |
| `tests/` | 75 birim test — sözleşme, güvenlik, determinizm, ölçümün kendisi |
| `tests/golden_eval.json` | 37 vakalık altın set (4 tip) |
| `data/catalog.json` | Arşivden çıkarılmış klip meta verisi (72 klip, 6 grup) |
| `data/rules.json` | Kural tablosunun arayüz için dışa aktarılmış hâli |
| `index.html` | Arayüz: klip + bekleme döngüsü + eğitsel panel + ham sözleşme |
| `src/router.js` | `router.py`'nin tarayıcı yansıması; parite ölçümle doğrulanır |
| `data/golden_expected.json` | Python'ın altın sette fiilen döndürdüğü değerler (parite fixture'ı) |
| `docs/arayuz-tasarim.md` | Arayüz tasarım belgesi: hedefler, karşı-hedef, elenen yaklaşımlar |
| `tools/` | Üretim ve denetim betikleri: `extract_catalog.py`, `export_rules.py`, `export_golden_expected.py`, `parity_check.js` |
