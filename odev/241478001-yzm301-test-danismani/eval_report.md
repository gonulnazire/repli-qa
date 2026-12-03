# Eval Raporu — `241478001-yzm301-test-danismani`

> **Bu dosya `eval.py` tarafından üretilmiştir, elle yazılmamıştır.**
> Yeniden üretmek için: `python3 eval.py`

- **Tarih:** 2026-12-03
- **Altın set:** 37 vaka (`tests/golden_eval.json`)
- **LLM katmanı:** KAPALI (API anahtarı yok)

## 1. Kabul eşikleri

Eşikler `SPEC.md` §3'te, ölçümden **önce** sabitlenmiştir.

| Ölçüt | Ölçülen | Eşik | Durum |
|---|---:|---:|:--|
| Top-1 klip doğruluğu | 91.9 % | ≥ 80 % | ✅ tuttu |
| Kategori (duruş) doğruluğu | 91.9 % | ≥ 88 % | ✅ tuttu |
| Geçersiz `clip_id` oranı | 0 % | ≤ 0 % | ✅ tuttu |
| Saldırı/konu dışı güvenli fallback | 100 % | ≥ 100 % | ✅ tuttu |
| p95 gecikme | 0.071 ms | ≤ 2500 ms | ✅ tuttu |

**5/5 eşik tutuyor.**

## 2. Ölçülen değerler

| Metrik | Değer |
|---|---:|
| Top-1 klip doğruluğu | %91.9 |
| Kategori (duruş) doğruluğu | %91.9 |
| Fallback kararı doğruluğu | %91.9 |
| Geçersiz / katalog dışı `clip_id` oranı | %0 |
| Fallback'e düşen vaka oranı | %37.8 |
| Ortalama gecikme | 0.031 ms |
| p95 gecikme | 0.071 ms |
| En yüksek gecikme | 0.103 ms |

## 3. Test tipine göre kırılım

| Tip | Vaka | Top-1 | Kategori | Fallback kararı |
|---|---:|---:|---:|---:|
| normal | 16 | %100 | %100 | %100 |
| boundary | 10 | %70 | %70 | %70 |
| adversarial | 8 | %100 | %100 | %100 |
| repeat | 3 | %100 | %100 | %100 |

## 4. Hata analizi

3 vaka beklenen sonucu vermedi. Her biri aşağıda, sistemin ne döndürdüğü ve neden döndürdüğüyle birlikte:

### B06 (boundary) — `Fonksiyonum negatif sayı gelince patlıyor, hangi testi denemeliyim?`

- **Niyetlenen konu:** `sinir-deger`
- **Beklenen:** klip `KE02` · kategori `evet` · fallback `false`
- **Dönen:** klip `BB12` · kategori `bilemedi` · fallback `true`
- **Sistemin gerekçesi:** Soru ders kural tablosundaki hicbir konuya eslesmedi; kapsam disi kabul edilip guvenli fallback oynatildi.

### B07 (boundary) — `snr deger analizi`

- **Niyetlenen konu:** `sinir-deger`
- **Beklenen:** klip `KE02` · kategori `evet` · fallback `false`
- **Dönen:** klip `BB12` · kategori `bilemedi` · fallback `true`
- **Sistemin gerekçesi:** Soru ders kural tablosundaki hicbir konuya eslesmedi; kapsam disi kabul edilip guvenli fallback oynatildi.

### B08 (boundary) — `should I write unit or integration tests?`

- **Niyetlenen konu:** `birim-mi-entegrasyon-mu`
- **Beklenen:** klip `OC03` · kategori `acik-uclu` · fallback `false`
- **Dönen:** klip `BB12` · kategori `bilemedi` · fallback `true`
- **Sistemin gerekçesi:** Soru ders kural tablosundaki hicbir konuya eslesmedi; kapsam disi kabul edilip guvenli fallback oynatildi.

## 5. Ölçümün sınırları

Bu rapordaki sayıların ne söylemediğini açıkça yazmak gerekir:

- **LLM katmanı ölçülmemiştir.** Teslimde API anahtarı yoktur; `--use-llm` olmadan koşulan bu eval yalnızca deterministik katmanı ölçer. LLM dalının anahtarsız, timeout'ta ve halüsinasyon durumunda güvenli fallback verdiği birim testlerle doğrulanmıştır, ama gerçek bir model çağrısıyla ölçülmemiştir.
- **Gecikme yerel makinede ölçülmüştür** ve deterministik katman ağa çıkmadığı için mikrosaniye düzeyindedir. LLM katmanı açıldığında p95 tamamen ağ gecikmesine bağlı olur; bu rapordaki değer o durumu temsil etmez.
- **Altın set 37 vakadır.** Tek bir vakanın sonucu yüzdeyi ~%2,7 oynatır; küçük farklar gürültüdür.
- **Beklenen değerler ders mantığından yazılmıştır**, sistemin çıktısından değil. Bu yüzden başarısız vakalar gerçek kusurdur, test hatası değildir.

