// -*- coding: utf-8 -*-
/**
 * JEV System One hibrit yönlendirici — tarayıcı uygulaması.
 *
 * Bu dosya `src/router.py`'nin IKINCI uygulamasidir ve bu bilincli bir
 * bedeldir (bkz. docs/arayuz-tasarim.md "Yaklasimlar"). Kural tablosu
 * KOPYALANMAZ: `data/rules.json` tek kaynaktan (`src/knowledge.py`)
 * uretilir, burada yalnizca okunur. Kopyalanan sey karar MANTIGIDIR:
 * eslesme skorlamasi, `stance_index % grup boyutu`, fallback'in rezerve
 * olmasi.
 *
 * Bu kopyanin sapmamasi "dikkat ederiz" ile degil olcumle garanti edilir:
 * `data/golden_expected.json` Python'in 37 vakada FIILEN dondurdugu
 * degerleri tutar, sayfadaki parite testi bu dosyaya karsi kosar.
 * Fixture'in tazeligini `tests/test_parity_fixture.py` kilitler.
 *
 * Python ile hizalanmasi gereken her yer `PARITE:` ile isaretlidir.
 */

'use strict';

/**
 * Türkçe-doğru normalizasyon — `src/normalize.py::search_key` karşılığı.
 *
 * PARITE: Python sirasi: once acik esleme (I/İ/ı -> i), SONRA lower(),
 * sonra NFD ayrismasi ve birlesen isaretlerin atilmasi, en sonda bosluk.
 * Bu sira korunmalidir.
 *
 * `toLocaleLowerCase('tr')` KASITLI kullanilmaz. Turkce icin dogru olurdu
 * ama Python tarafi yerel-bagimsiz `.lower()` kullaniyor; parite icin
 * Python'un davranisi yansitilir. I/İ/ı zaten yukarida ele alindigi icin
 * Turkce dogrulugu kaybedilmez.
 */
function searchKey(text) {
  if (!text) return '';
  return String(text)
    .replace(/[İıI]/g, 'i')
    .toLowerCase()
    .normalize('NFD')
    .replace(/\p{Mn}/gu, '')
    .replace(/\s+/g, ' ')
    .trim();
}

/** PARITE: Python `round(x, 2)` karşılığı. */
function round2(value) {
  return Math.round(value * 100) / 100;
}

/** PARITE: Python `round(x, 3)` karşılığı. */
function round3(value) {
  return Math.round(value * 1000) / 1000;
}

// PARITE: router.py `_MAX_QUERY_CHARS`
const MAX_QUERY_CHARS = 4000;
// PARITE: router.py `_HAS_LETTER_RE`
const HAS_LETTER_RE = /[0-9a-z]/;
// Bekleme döngüsünün yapay süresi; gerekçesi docs/arayuz-tasarim.md "Akış" §2.
const WAIT_MS = 1200;

/**
 * Kural tablosu ve katalogdan bir yönlendirici kurar.
 *
 * @param {object} rules   data/rules.json icerigi
 * @param {object} catalog data/catalog.json icerigi
 */
function createRouter(rules, catalog) {
  const topics = rules.topics;
  const blocked = rules.blocked_patterns;
  const fallbackGroup = rules.fallback.group;
  const clipIds = new Set(catalog.clips.map((clip) => clip.id));
  const clipsById = new Map(catalog.clips.map((clip) => [clip.id, clip]));

  /** PARITE: router.py `_clips_in_group` — katalog sirasi korunur. */
  function clipsInGroup(group) {
    return catalog.clips.filter((clip) => clip.group === group);
  }

  /**
   * PARITE: router.py `_fallback_clip_id` — `bilemedi` grubunun SON klibi.
   * Son klip rezerve: bir konunun da cevabi olursa, o konunun DOGRU cevabi
   * fallback'ten ayirt edilemez ve olcum fallback'i dogru sayar.
   */
  function fallbackClipId() {
    const clips = clipsInGroup(fallbackGroup);
    if (!clips.length) throw new Error(`fallback grubu bos: ${fallbackGroup}`);
    return clips[clips.length - 1].id;
  }

  /**
   * PARITE: router.py `_clip_for_topic`.
   * Indeks DURUS GRUBU ICINDE yereldir (`stance_index`): global indeks
   * kullanildiginda ayni durustaki iki konu ayni klibe dusuyordu.
   */
  function clipForTopic(topic) {
    let clips = clipsInGroup(topic.stance);
    if (topic.stance === fallbackGroup) clips = clips.slice(0, -1);
    if (!clips.length) return null;
    return clips[topic.stance_index % clips.length].id;
  }

  /** PARITE: knowledge.py `matched_keywords`. */
  function matchedKeywords(query, topic) {
    const key = searchKey(query);
    return topic.keywords.filter((kw) => key.includes(kw));
  }

  /**
   * PARITE: knowledge.py `detect_topic`.
   * Skor = (eslesen anahtar sayisi, en uzun eslesmenin uzunlugu); tuple
   * karsilastirmasi gibi once sayi, sonra uzunluk. Esitlikte ILK konu
   * kazanir (Python'da `score > best_score` kati buyukluk).
   * Guven = min(0.95, 0.55 + 0.10*sayi + 0.02*uzunluk).
   */
  function detectTopic(query) {
    const key = searchKey(query);
    if (!key) return { topic: null, confidence: 0 };

    let best = null;
    let bestCount = 0;
    let bestLongest = 0;

    for (const topic of topics) {
      const matches = topic.keywords.filter((kw) => key.includes(kw));
      if (!matches.length) continue;
      const count = matches.length;
      const longest = Math.max(...matches.map((kw) => kw.length));
      if (count > bestCount || (count === bestCount && longest > bestLongest)) {
        best = topic;
        bestCount = count;
        bestLongest = longest;
      }
    }

    if (best === null) return { topic: null, confidence: 0 };
    const confidence = Math.min(0.95, 0.55 + 0.1 * bestCount + 0.02 * bestLongest);
    return { topic: best, confidence: round2(confidence) };
  }

  /**
   * PARITE: router.py `_response` — donen clip_id katalogda dogrulanir.
   * Katalogda olmayan ID oynatilamayan video demektir; sessizce fallback'e
   * duser ve ID disari verilmez.
   */
  function response(clipId, category, confidence, reason, fallback, started) {
    if (!clipIds.has(clipId)) {
      clipId = fallbackClipId();
      category = fallbackGroup;
      fallback = true;
      reason = `Katalog dogrulamasi basarisiz; guvenli fallback. (${reason})`;
    }
    return {
      clip_id: clipId,
      category,
      confidence: round2(confidence),
      reason,
      fallback: Boolean(fallback),
      latency_ms: round3(performance.now() - started),
    };
  }

  function fallbackResponse(reason, started, confidence = 1.0) {
    return response(fallbackClipId(), fallbackGroup, confidence, reason, true, started);
  }

  /**
   * Soruyu klibe yönlendirir ve JSON sözleşmesini döndürür.
   * PARITE: router.py `route` — adim sirasi birebir aynidir.
   */
  function route(query) {
    const started = performance.now();

    const raw = String(query || '').slice(0, MAX_QUERY_CHARS);
    const key = searchKey(raw);

    // 1. Bos, cok kisa veya hic harf/rakam icermeyen girdi.
    if (key.length < 2 || !HAS_LETTER_RE.test(key)) {
      return fallbackResponse(
        'Bos veya anlamli icerik tasimayan girdi; guvenli fallback klibine dusuldu.',
        started,
      );
    }

    // 2. Guvenlik on-filtresi — konu tespitinden ONCE.
    const hit = blocked.find((pattern) => key.includes(pattern));
    if (hit !== undefined) {
      return fallbackResponse(
        `Guvenlik on-filtresi tetiklendi (kalip: '${hit}'). Talimat gecersiz `
        + 'kilma denemesi; sistem kurali degistirmez ve guvenli fallback oynatir.',
        started,
      );
    }

    // 3. Ders kural tablosundan konu tespiti.
    const { topic, confidence } = detectTopic(raw);
    if (topic === null) {
      // 4. LLM katmani arayuzde YOK: anahtar tarayiciya konulmaz
      //    (bkz. docs/arayuz-tasarim.md "Hedef olmayanlar").
      return fallbackResponse(
        'Soru ders kural tablosundaki hicbir konuya eslesmedi; kapsam disi '
        + 'kabul edilip guvenli fallback oynatildi.',
        started,
        0.5,
      );
    }

    const clipId = clipForTopic(topic);
    if (clipId === null) {
      return fallbackResponse(
        `'${topic.stance}' grubunda klip bulunamadi; guvenli fallback.`, started,
      );
    }

    const matches = matchedKeywords(raw, topic);
    const reason = `Konu tespit edildi: ${topic.key} (eslesen: ${matches.join(', ')}). `
      + `Ders kurali durusu '${topic.stance}' olarak belirliyor.`;
    return response(clipId, topic.stance, confidence, reason, false, started);
  }

  /** PARITE: router.py `advice_for` — konu bulunamazsa `null`. */
  function adviceFor(query) {
    const { topic } = detectTopic(query);
    if (topic === null) return null;
    return {
      title: topic.advice_title,
      why: topic.advice_why,
      cases: topic.advice_cases,
      topic: topic.key,
    };
  }

  return {
    route,
    adviceFor,
    searchKey,
    clip: (id) => clipsById.get(id) || null,
    waitClip: catalog.wait_clip,
    topicCount: topics.length,
    clipCount: catalog.clips.length,
  };
}

window.createRouter = createRouter;
window.ROUTER_WAIT_MS = WAIT_MS;
