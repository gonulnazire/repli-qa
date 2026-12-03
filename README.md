# `repli-qa` — Replik × Q&A × QA (Eval)

> **YZM301 — Yazılım Mühendisliği Gerçekleme ve Test** · Canlı Hackathon & 1 Haftalık Sprint  
> **Öğretim Üyesi:** Dr. Nurettin ŞENYER · **Tarih:** 27 Kasım 2026

**`repli-qa`**, iki güçlü tasarım desenini birleştirir:
1. **JEV System One Hızı (`xtatistix` Power Analysis):** Kullanıcının doğal dildeki sorusundan/hipotezinden ve anahtar kelimelerinden hareketle, tek adımda **"en mantıklı adımda en mantıklı seçimi"** yapma (deterministik ön-katman + hafif/hızlı LLM).
2. **Etkileşimli Video Klip & Bekleme Döngüsü ("Recep Abiye Sor" Deseni):** Kullanıcı düşünürken veya sistem karar verirken sıkıcı bir dönen ikon yerine eğlenceli, sesli bir **bekleme döngüsü** oynatan; soru geldiğinde en uygun video/ses klibini seçip kesintisiz oynatan arayüz.

Ve tüm bunları **YZM301 Test & Eval Disiplini** ile birleştirir: **25 soruluk Altın Eval Seti**, sınır değer / prompt-injection koruması, güvenli fallback ve deterministik CI/CD değerlendirme kapısı.

---

## Hızlı Başlangıç (Öğrenciler İçin)

1. Repoyu fork'la veya klonla:
   ```bash
   git clone https://github.com/seyyah/repli-qa.git
   cd repli-qa
   ```
2. Kendine **sıra dışı bir eğitsel/niş alan** seç (örneğin [hackertubes.com](https://hackertubes.com) tarzı siber güvenlik klipleri, astronomi, satranç tuzakları, Git felaket kurtarma, SQL dedektifliği, tıbbi triyaj vb.) ve bir **kod adı** belirle.
3. Yalnızca kendi klasöründe geliştirme yap:
   ```text
   odev/<ogrenci-no>-<kod-adi>/
   ```
   Örnek: `odev/220101042-hackertubes/`
4. Kendi PR'ını aç! `.github/workflows/validate-pr.yml` seni deterministik olarak değerlendirecek, PR altına **otomatik geri bildirim yorumu** bırakacak ve tüm sert kapıları geçtiğinde merge sürecini tetikleyecektir.

> **Referans Teslim Şablonu:** `odev/000000000-hackertubes-ornek/` klasörünü inceleyerek geçerli bir PR yapısını görebilirsin.  
> **Canlı Klip & Bekleme Döngüsü Örneği (`akademi-lab`):** **[seyyah.github.io/repli-qa](https://seyyah.github.io/repli-qa/)** · Kaynak: [`examples/akademi-lab/`](examples/akademi-lab/) (100 klip, 13 kategori, transkriptler ve bekleme döngüsü).

---

## Proje Dokümantasyonu

| Dosya | Amaç |
|---|---|
| [AGENTS.md](AGENTS.md) | Kodlama ajanları ve öğrenciler için çalışma sözleşmesi (Karpathy kuralları & sınırlar) |
| [WALKTHROUGH.md](WALKTHROUGH.md) | Adım adım klonlama, geliştirme, yerel test ve PR rehberi |
| [KANBAN.md](KANBAN.md) | Hackathon ve 1 haftalık sprint görev panosu |
| [TODO.md](TODO.md) | Yapılacaklar listesi ve kontrol noktaları |
| [CHANGELOG.md](CHANGELOG.md) | Sürüm ve değişiklik günlüğü |
| [LEADERBOARD.md](LEADERBOARD.md) | CI/CD tarafından otomatik güncellenen deterministik ön-değerlendirme tablosu |
| [odev/README.md](odev/README.md) | Klasör adlandırma kuralları, zorunlu dosyalar ve örnek sıra dışı fikirler |
| [examples/akademi-lab/](examples/akademi-lab/README.md) | 100 kliplik çalışan bekleme döngüsü + katalog referans örneği |
