# Arayüz Tasarımı — `index.html`

> Tarih: 2026-12-03 · Durum: tamamlandı (Yaklaşım A) — `index.html` + `src/router.js`
> teslimde, parite 37/37, demo videosu README'de.
> İlgili: [`SPEC.md`](../SPEC.md) §1 ve §4

## Niyet

`SPEC.md` §1 sistemi iki kanallı anlatır: solda duruşu taşıyan **tepki klibi**, sağda
yapılandırılmış **test önerisi**, karar beklenirken sesli **bekleme döngüsü**. Bu belgeye
kadar o arayüz yoktu — `route()` doğru kararı veriyordu ama kararı kimse göremiyordu.

Arayüz yeni bir karar mercii değildir. Yeni hiçbir kural eklemez, hiçbir eşiği
değiştirmez; yalnızca `route()`'un verdiği kararı ve gerekçesini görünür kılar.

## Hedefler

- Soruyu yaz → klip oynasın, öneri panelinde çıksın, gerekçe okunabilir olsun.
- Karar beklenirken bekleme döngüsü klibi oynasın (ekranda dönen ikon değil).
- Sözleşmenin altı alanı (`clip_id`, `category`, `confidence`, `reason`, `fallback`,
  `latency_ms`) ham JSON olarak da görünsün: sözleşme iddia değil, gösterilen şey olsun.
- Sunucu kurulumu olmadan, `python3 -m http.server` ile açılsın.

## Hedef olmayanlar

- LLM katmanı arayüzde **yok**. Anahtar tarayıcıya konulmaz; `OPENROUTER_API_KEY`'in
  istemci JS'ine girmesi anahtarı herkese açmak demektir. Arayüz yalnızca deterministik
  katmanı gösterir, bunu ekranda da yazar.
- Soru geçmişi, kullanıcı hesabı, sunucu tarafı kayıt yok.
- Klip arşivine dokunma yok: yollar `../../examples/akademi-lab/` olarak göreli kalır.

## Karşı-hedef (teknik olarak çalışsa bile başarısızlık sayılır)

**Arayüzün Python'dan farklı bir klip seçmesi.** `eval_report.md` bir şey ölçerken
ekranın başka bir şey göstermesi, ödevin bütün ölçüm iddiasını geçersiz kılar. Bu
risk "dikkat ederiz" ile değil, ölçümle kapatılır (aşağıya bakınız).

## Kısıtlar

- Bağımlılık yok: yalnızca tarayıcı standartları, derleme adımı yok, paket yok.
- `data/catalog.json` ve `data/rules.json` üretilen dosyalardır; elle düzenlenmez.
- `file://` altında `fetch` engellenir; sayfa bir HTTP sunucusu üzerinden açılır.

## Yaklaşımlar

| | Nasıl | Bedeli |
|---|---|---|
| **A — statik (seçildi)** | `src/router.js` kararı tarayıcıda verir, iki JSON'u `fetch` eder | `route()`'un ikinci bir uygulaması doğar; sapma riski |
| B — Python arka uç | `http.server` handler'ı `route()` çağırır, JS yalnızca çizer | Sunucusuz ölü sayfa; GitHub Pages bonusu imkânsız; demoya kurulum adımı ekler |
| C — ikisi birden | Statik çalışır, arka uç varsa onu kullanır | En doğru mimari, ama iki yolu da bitirip ikisini de test etmek gerekir |

**A seçildi.** Ödev sunucusuz çalışmayı ödüllendiriyor (`KANBAN.md` backlog'unda GitHub
Pages yayını bonusu var) ve A'nın tek gerçek bedeli — ikinci uygulama — ölçülebilir bir
şeye dönüştürülebiliyor. C mimari olarak daha doğru ama teslim günü iki yolu da test
etmek, tek yolu iyi test etmekten kötüdür.

## Sapma riski nasıl kapatılıyor

Kural tablosu JS'e kopyalanmaz: `data/rules.json` tek kaynaktan (`src/knowledge.py`)
üretilir, JS onu okur. Ama **karar mantığı** kopyalanır (eşleşme skorlaması,
`stance_index % grup boyutu`, fallback'in rezerve olması). Bunun sessizce kaymaması için:

1. `tools/export_golden_expected.py`, altın setin 37 sorusunu **Python'ın `route()`**
   fonksiyonundan geçirir ve gerçek çıktıları `data/golden_expected.json`'a yazar.
   Dikkat: altın setin *beklenen* değerleri değil, Python'ın **fiilen döndürdüğü**
   değerler — kasıtlı olarak düzeltilmemiş 3 vaka dahil.
2. Sayfadaki **"Parite testini koş"** düğmesi 37 soruyu JS yönlendiriciden geçirir ve
   `clip_id`, `category`, `confidence`, `fallback` alanlarını fixture ile karşılaştırır.
   Sonuç ekranda görünür: `37/37` ya da hangi vakanın saptığı.
3. `tests/test_parity_fixture.py` fixture'ın tazeliğini kilitler: Python tarafı
   değiştiğinde fixture eskirse test kırmızı döner. Böylece parite testi, güncelliğini
   yitirmiş bir fixture'a karşı "yeşil" yalanı söyleyemez.

Gecikme (`latency_ms`) karşılaştırmaya girmez: iki ayrı çalışma zamanında ölçülen süre
doğası gereği aynı olmaz.

## Ekran

```
┌──────────────────────────────────────────────────────────────────────┐
│  YZM301 Test Danışmanı          [Parite testini koş]  [LLM: kapalı]  │
├──────────────────────────────────────────────────────────────────────┤
│  Sorunuz: [ Kapsamı %60'ta bırakıp merge etsem olur mu?    ] [Sor]   │
│  Örnekler: · sınır değer · mock · regresyon · prompt injection       │
├─────────────────────────────────┬────────────────────────────────────┤
│  KLİP                           │  TEST ÖNERİSİ                      │
│  ┌───────────────────────────┐  │  Kapsam oranı bir hedef değil,     │
│  │                           │  │  bir alt sınırdır                  │
│  │   <video> (otomatik)      │  │                                    │
│  │                           │  │  Neden: ...                        │
│  └───────────────────────────┘  │                                    │
│  Duruş: HAYIR · güven 0.87      │  Denenecek vakalar:                │
│  ⏳ bekleme döngüsü oynuyor…    │   • ...  • ...  • ...              │
│                                 │                                    │
│  Neden bu klip?                 │  ── Sözleşme (ham JSON) ──────────  │
│  Konu tespit edildi: kapsam-... │  { "clip_id": "HY03", ... }        │
└─────────────────────────────────┴────────────────────────────────────┘
```

Duruş rengi altı grup için ayrı: `evet` yeşil, `hayir` kırmızı, `cekince` amber,
`bilemedi` gri, `acik-uclu` mavi, `tesvik` mor. Renk tek işaret değildir — duruş adı
her zaman yazıyla da görünür (renk körlüğü ve ekran okuyucu).

## Akış

1. Soru gönderilir → bekleme döngüsü klibi **hemen** oynamaya başlar, panel "karar
   veriliyor" durumuna geçer.
2. `route()` JS tarafında mikrosaniyeler içinde biter. Bekleme döngüsü bu yüzden
   **yapay olarak** kısa bir süre (1,2 sn) tutulur: `SPEC.md`'nin bekleme döngüsü
   fikri, kararın beklendiği hissini vermektir; 0,05 ms'de kesilen bir döngü o fikri
   taşımaz. Süre ekranda yazılı ve `data` özniteliğinden okunur, gizli bir sihir değil.
3. Süre dolunca tepki klibi oynar, panel ve ham JSON dolar.
4. Klip bitince bekleme döngüsüne dönülmez; ekran kararı gösterir durumda kalır.

## İnşa edene bırakılanlar

- Tipografi, boşluk ve renklerin tam değerleri (yukarıdaki anlam eşlemesine uymak şartıyla).
- Klibin otomatik oynayıp oynamayacağı: tarayıcılar sesli otomatik oynatmayı engeller,
  bu yüzden kullanıcı etkileşiminden sonra `play()` denenir ve engellenirse düğme gösterilir.
- Mobil kırılma noktası: iki panel tek kolona düşer.
