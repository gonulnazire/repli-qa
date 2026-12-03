# `examples/akademi-lab` — Etkileşimli Klip & Bekleme Döngüsü Referans Örneği

Bu klasör, `xtatistix/akademi-lab` projesindeki deneysel **Recep Abiye Sor** klip arşivini (`100` orijinal klip, `13` kategori, MP4 videoları, TXT transkriptler, poster kareleri ve `soru-bekleme-dongusu.mp4`) içerir.

## Canlı Demo (GitHub Pages)

- **Canlı Adres:** [https://seyyah.github.io/repli-qa/](https://seyyah.github.io/repli-qa/)

## Yerelde Çalıştırma

Repo kök dizininden:
```bash
python3 -m http.server 8000
```
Tarayıcıda açın: `http://localhost:8000/examples/akademi-lab/`

## Neleri İncelemelisiniz?
- `index.html` içindeki `<script id="catalog-data" type="application/json">` bloğu: Tüm kliplerin `id`, `title`, `group`, `duration`, `video`, `poster` ve `transcript` meta verileri.
- `klipler/loop/soru-bekleme-dongusu.mp4`: Kullanıcı soru yazarken / sistem karar verirken oynayan eğlenceli bekleme döngüsü.
- `klipler/<kategori>/`: 13 kategoriye ayrılmış video ve transkript çiftleri.

> **Not:** Öğrenci PR'ları bu klasörü **değiştirmemelidir**; kendi çalışmanızı yalnızca `odev/<ogrenci-no>-<kod-adi>/` klasöründe geliştirin (isterseniz bu örneği kendi klasörünüzden referans alabilirsiniz).
