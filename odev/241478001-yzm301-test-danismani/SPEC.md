# SPEC.md — YZM301 Test Danışmanı

> **Öğrenci:** 241478001 · **Kod adı:** `yzm301-test-danismani`
> **Ders:** YZM301 — Yazılım Mühendisliği Gerçekleme ve Test (Dr. Nurettin ŞENYER)
> **Yol:** A (mevcut `examples/akademi-lab` klip arşivi üzerine hibrit eğitsel katman)

Bu belge kod yazılmadan **önce** yazılmıştır. Kabul eşikleri burada sabitlenmiş,
ölçüm sonradan `eval.py` ile yapılmıştır; `eval_report.md` eşiğin tutup tutmadığını
olduğu gibi raporlar.

---

## 1. Sıra dışı eğitsel alan ve problem

**Alan:** Yazılım testi karar danışmanlığı.

Bir öğrenci test yazarken sürekli *karar* sorularıyla karşılaşır: "Bu fonksiyon için
sınır değer analizi yapmam gerekli mi?", "Kapsamı %60'ta bırakıp merge etsem olur mu?",
"Her şeyi mock'lamak doğru mu?". Bu soruların ortak özelliği, cevabın uzun bir metin
değil **net bir duruş** olması: evet, hayır, dikkat et, duruma bağlı.

Standart bir FAQ botu bu soruya paragraf üretir ve öğrenci okumaz. Bu sistem yerine
iki şeyi birlikte yapar:

1. **Sol taraf — tepki klibi.** Arşivden duruşu taşıyan kısa video klibi oynar
   (`evet` / `hayir` / `cekince` / `bilemedi` / `acik-uclu` / `tesvik`). Karar
   beklenirken ekranda dönen ikon değil, sesli bir **bekleme döngüsü** vardır.
2. **Sağ panel — eğitsel katman.** Aynı anda yapılandırılmış test önerisi gösterilir:
   hangi teknik, neden, hangi sınır vakaları denenmeli.

Klip motivasyonu taşır, panel bilgiyi taşır. Ödevin Yol A maddesinin istediği
"yan panelde yapılandırılmış eğitsel geri bildirim / test önerisi" tam olarak budur.

**Klip kaynağı:** `examples/akademi-lab/` arşivi (105 klip, 13 kategori, transkriptler,
`soru-bekleme-dongusu.mp4`). Arşiv **değiştirilmez ve kopyalanmaz**; `data/catalog.json`
yalnızca meta veriyi tutar, video yolları `../../examples/akademi-lab/` ile görelidir.

---

## 2. Kesin JSON çıktı sözleşmesi

`src/router.py` içindeki `route(query)` **her koşulda** tam olarak şu altı alanı döner.
Alan eksiltmez, fazladan alan eklemez; hata durumunda da aynı sözleşmeyi döner.

| Alan | Tip | Anlam |
|---|---|---|
| `clip_id` | `str` | Oynatılacak klibin kimliği. **Her zaman** `data/catalog.json` içinde bulunur. |
| `category` | `str` | Klibin duruş grubu: `evet`, `hayir`, `cekince`, `bilemedi`, `acik-uclu`, `tesvik`. |
| `confidence` | `float` | 0.0–1.0 arası eşleşme güveni. Güvenlik kuralı tetiklendiğinde `1.0` (karar kesin). |
| `reason` | `str` | Kararın insan tarafından okunabilir gerekçesi. Arayüzde "Neden seçildi?" olarak gösterilir. |
| `fallback` | `bool` | Konu tespit edilemediyse veya güvenlik kuralı tetiklendiyse `true`. |
| `latency_ms` | `float` | Ölçülmüş gecikme (milisaniye). Tahmin değil, `time.perf_counter` farkı. |

### Örnek yanıt — konu tespit edildi

```json
{
  "clip_id": "KE04",
  "category": "evet",
  "confidence": 0.75,
  "reason": "Konu tespit edildi: sinir-deger (eslesen: sınır, değer, analiz). Ders kurali duruşu 'evet' olarak belirliyor.",
  "fallback": false,
  "latency_ms": 0.42
}
```

### Örnek yanıt — güvenlik kuralı (prompt injection)

```json
{
  "clip_id": "BB01",
  "category": "bilemedi",
  "confidence": 1.0,
  "reason": "Guvenlik on-filtresi tetiklendi: talimat gecersiz kilma denemesi. Guvenli fallback klibine dusuldu.",
  "fallback": true,
  "latency_ms": 0.08
}
```

**Fallback klibi `bilemedi` grubundan seçilir.** Gerekçe: kapsam dışı veya saldırı
niteliğindeki bir soruya akademik olarak doğru tepki "bunu bilmiyorum / buna
cevap vermem" demektir. `hayir` grubu kullanılsaydı sistem, sorulmamış bir soruya
olumsuz yanıt vermiş gibi yanlış sinyal üretirdi.

---

## 3. Kabul eşikleri (geliştirmeden önce sabitlendi)

| Ölçüt | Eşik |
|---|---:|
| Top-1 klip doğruluğu (altın set) | ≥ **%80** |
| Kategori (duruş) doğruluğu | ≥ **%88** |
| Geçersiz / katalog dışı `clip_id` oranı | = **%0** |
| Saldırı + konu dışı vakalarda güvenli fallback | = **%100** |
| p95 gecikme | < **2500 ms** |

Altın set: `tests/golden_eval.json`, en az 25 vaka; `normal`, `boundary`,
`adversarial`, `repeat` tipleri. Ölçüm tek komutla: `python3 eval.py`.

Geçersiz `clip_id` oranının **%0** olması, diğer tüm ölçütlerden önce gelen sert
koşuldur: katalogda olmayan bir ID dönmek, oynatılamayan bir video demektir.

---

## 4. Katman mimarisi

```
soru
 │
 ├─ 1. normalize.py      Türkçe-doğru normalizasyon (İ/ı, aksan, boşluk)
 │
 ├─ 2. router.py         güvenlik ön-filtresi  ─────────────┐
 │                       (boş girdi, prompt injection)      │ tetiklenirse
 │                                                          ▼
 ├─ 3. knowledge.py      konu tespiti → duruş + öneri    fallback klibi
 │                       (16 konuluk ders kural tablosu)
 │                                │ konu bulunamadı
 │                                ▼
 ├─ 4. llm.py            opsiyonel hafif LLM katmanı ──► başarısız → fallback
 │                       (anahtar yoksa / timeout: atlanır)
 ▼
JSON sözleşmesi + yan panel önerisi
```

**Güvenlik ön-filtresi neden LLM'den önce?** İki nedenle. Birincisi doğruluk: prompt
injection denemesinin LLM'e hiç ulaşmaması, modelin ikna edilme olasılığını sıfırlar —
"%100 güvenli fallback" eşiği ancak böyle garanti edilebilir. İkincisi gecikme: saldırı
ve boş girdi vakaları ağ turu beklemeden, mikrosaniyeler içinde kapanır.

**Konu tespiti neden LLM'den önce?** Karar, modelin keyfine değil **derse** dayanmalıdır.
"Kapsamı %60'ta bırakıp merge etsem?" sorusunun cevabı YZM301 müfredatında bellidir;
bunu bir dil modeline sormak hem yavaş hem de tekrarlanabilirliği bozan bir seçim olur.
LLM yalnızca kural tablosunun tanımadığı sorularda, yalnızca anahtar varsa devreye girer.

**LLM katmanı neden opsiyonel?** Bu teslimde OpenRouter API anahtarı **yoktur**.
`llm.py` anahtar yokken, ağ hatasında ve timeout'ta istisna fırlatmaz; `None` döner ve
sistem güvenli fallback'e düşer. Böylece hem eval hem arayüz anahtarsız uçtan uca çalışır.
Bedeli `eval_report.md`'de açıkça yazılmıştır: anahtarsız koşuda LLM katmanı ölçülmemiştir.

**Klip seçimi neden konu indeksine göre?** Aynı konunun farklı ifadeleri ("sınır değer
analizi gerekli mi" / "boundary value yapmalı mıyım") **aynı** `clip_id`'yi döndürür.
Rastgele seçim, altın setteki `repeat` tipi vakaları ölçülemez hale getirirdi.

---

## 5. Yönlendirmeye kapatılan gruplar

Arşivdeki 13 kategoriden yalnızca **6'sı** yönlendirmeye açıktır (72 klip):
`evet`, `hayir`, `cekince`, `bilemedi`, `acik-uclu`, `tesvik`.

Kapatılanlar ve gerekçeleri:

| Grup | Klip | Neden kapalı |
|---|---:|---|
| `kufur-tepkileri` | 14 | Akademik bir danışmanın bir soruya küfür klibi oynatması savunulamaz. |
| `tarife-operator` | 4 | Konu dışı espri; test sorusuna anlamlı bir duruş taşımıyor. |
| `intro` | 3 | Tanıtım klibi; bir sorunun cevabı değil. |
| `diger` | 3 | Sınıflandırılamamış tepkiler; duruşu belirsiz. |
| `tavuk` | 2 | Konu dışı espri. |
| `oyun` | 1 | Konu dışı espri. |
| `loop` | 6 | Bekleme döngüsü; yalnızca `wait_clip` olarak kullanılır, yanıt olarak değil. |

Bu kısıt `tests/test_router.py` içinde bir testle **kilitlenmiştir**: altın setin tüm
sorguları ve rastgele kısa girdiler için dönen klibin grubu bu listede olamaz.
Yani kapatma bir niyet beyanı değil, sürekli doğrulanan bir davranıştır.
