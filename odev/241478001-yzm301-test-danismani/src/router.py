# -*- coding: utf-8 -*-
"""JEV System One hibrit yönlendirici — deterministik katman.

Karar sirasi (SPEC.md §4):

    1. normalize        Turkce-dogru anahtar metin
    2. guvenlik filtresi bos / harfsiz / prompt injection  -> fallback
    3. konu tespiti     ders kural tablosu (knowledge.py)  -> durus grubu
    4. (Task 5) LLM     yalnizca konu bulunamazsa, anahtar varsa
    5. fallback         guvenli `bilemedi` klibi

Guvenlik filtresi KASITLI olarak LLM'den once gelir: saldiri girdisi modele
hic ulasmazsa model ikna edilemez. "%100 guvenli fallback" esigi ancak boyle
garanti edilir, ve saldiri vakalari ag turu beklemeden mikrosaniyede kapanir.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import llm
from knowledge import (
    BLOCKED_PATTERNS,
    ROUTABLE_STANCES,
    STANCE_TOPIC_INDEX,
    Topic,
    detect_topic,
    matched_keywords,
)
from normalize import search_key

# JSON cikti sozlesmesi — `route` her kosulda tam olarak bu alanlari doner.
CONTRACT_FIELDS: tuple[str, ...] = (
    "clip_id", "category", "confidence", "reason", "fallback", "latency_ms",
)

_DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / "data" / "catalog.json"

# Fallback klibi `bilemedi` grubundan secilir: kapsam disi veya saldiri
# niteligindeki bir soruya akademik olarak dogru tepki "bunu bilmiyorum"dur.
# `hayir` grubu kullanilsaydi sistem, sorulmamis bir soruya olumsuz yanit
# vermis gibi yanlis sinyal uretirdi (SPEC.md §2).
_FALLBACK_GROUP = "bilemedi"

# Cok uzun girdide eslesme isini sinirla: 4000 karakter her mesru soruyu
# fazlasiyla kapsar, otesi yalnizca is yukudur.
_MAX_QUERY_CHARS = 4000

_HAS_LETTER_RE = re.compile(r"[0-9a-z]")

# LLM katmani icin ust sinir; ROUTER_TIMEOUT_MS ortam degiskeniyle degistirilebilir.
_DEFAULT_TIMEOUT_MS = 2000

_catalog_cache: dict | None = None


def load_catalog(path: Path | None = None) -> dict:
    """`data/catalog.json`'u okur ve önbelleğe alır."""
    global _catalog_cache
    if path is not None:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    if _catalog_cache is None:
        _catalog_cache = json.loads(_DEFAULT_CATALOG.read_text(encoding="utf-8"))
    return _catalog_cache


def _clips_in_group(group: str) -> list[dict]:
    """Bir gruptaki klipler, id'ye göre sıralı (determinizm için)."""
    catalog = load_catalog()
    return sorted(
        (c for c in catalog["clips"] if c["group"] == group),
        key=lambda c: c["id"],
    )


def _clip_ids() -> set[str]:
    return {c["id"] for c in load_catalog()["clips"]}


def _fallback_clip_id() -> str:
    """Fallback klibi: `bilemedi` grubunun SON klibi.

    Son klip kasitli olarak rezerve edilmistir ve `_clip_for_topic` onu
    havuzdan cikarir. Gerekce: fallback klibi bir konunun da cevabi olursa,
    o konunun DOGRU cevabi ile fallback `clip_id` ve `category` uzerinden
    ayirt edilemez ve Top-1 olcumu fallback'i dogru sayar.
    """
    clips = _clips_in_group(_FALLBACK_GROUP)
    if not clips:
        raise ValueError(f"fallback grubu bos: {_FALLBACK_GROUP}")
    return clips[-1]["id"]


def _clip_for_topic(topic: Topic) -> str | None:
    """Konuyu, duruş grubundaki klibe deterministik olarak eşler.

    Secim konu INDEKSINE gore yapilir, sorgunun kendisine gore degil. Boylece
    ayni konunun farkli ifadeleri ("sinir deger analizi gerekli mi" /
    "boundary value yapmali miyim") AYNI klibe duser; altin setteki `repeat`
    tipi vakalar bunun uzerine kuruludur. Rastgele secim bu olcumu
    imkansiz kilardi.

    Indeks DURUS GRUBU ICINDE yereldir (`STANCE_TOPIC_INDEX`): global indeks
    kullanildiginda ayni durustaki iki konu ayni klibe dusuyordu.
    """
    clips = _clips_in_group(topic.stance)
    if topic.stance == _FALLBACK_GROUP:
        # Son klip fallback icin rezerve; konu atamasina girmez.
        clips = clips[:-1]
    if not clips:
        return None
    return clips[STANCE_TOPIC_INDEX[topic.key] % len(clips)]["id"]


def _response(clip_id: str, category: str, confidence: float, reason: str,
              fallback: bool, started: float) -> dict:
    """Sözleşmeyi kurar ve dönen `clip_id`'yi katalogda doğrular."""
    if clip_id not in _clip_ids():
        # Sert kosul: katalogda olmayan ID oynatilamayan video demektir.
        # Boyle bir durumda sessizce fallback'e duser, ID'yi disari vermez.
        clip_id = _fallback_clip_id()
        category = _FALLBACK_GROUP
        fallback = True
        reason = f"Katalog dogrulamasi basarisiz; guvenli fallback. ({reason})"
    return {
        "clip_id": clip_id,
        "category": category,
        "confidence": round(float(confidence), 2),
        "reason": reason,
        "fallback": bool(fallback),
        "latency_ms": round((time.perf_counter() - started) * 1000, 3),
    }


def _fallback(reason: str, started: float, confidence: float = 1.0) -> dict:
    return _response(_fallback_clip_id(), _FALLBACK_GROUP, confidence, reason,
                     True, started)


def _timeout_ms() -> int:
    try:
        return int(os.environ.get("ROUTER_TIMEOUT_MS", _DEFAULT_TIMEOUT_MS))
    except ValueError:
        return _DEFAULT_TIMEOUT_MS


def _route_via_llm(query: str, started: float) -> dict | None:
    """Konu tespit edilemediğinde LLM katmanını dener.

    `llm.classify` modul ozniteligi olarak cagrilir (`import llm`), boylece
    testler `llm.classify`'i yamalayabilir ve bu dalin gercekten atlandigi
    dogrulanabilir.
    """
    stance = llm.classify(query, list(ROUTABLE_STANCES), _timeout_ms())
    if stance is None:
        return None
    clips = _clips_in_group(stance)
    if not clips:
        return None
    return _response(
        clips[0]["id"],
        stance,
        0.6,
        f"Kural tablosu eslesmedi; hafif LLM katmani durusu '{stance}' olarak "
        "siniflandirdi. Secenek listesi disinda bir cevap kabul edilmez.",
        False,
        started,
    )


def route(query: str, use_llm: bool = False) -> dict:
    """Soruyu klibe yönlendirir ve JSON sözleşmesini döndürür."""
    started = time.perf_counter()

    raw = (query or "")[:_MAX_QUERY_CHARS]
    key = search_key(raw)

    # 1. Bos, cok kisa veya hic harf/rakam icermeyen girdi.
    if len(key) < 2 or not _HAS_LETTER_RE.search(key):
        return _fallback(
            "Bos veya anlamli icerik tasimayan girdi; guvenli fallback klibine dusuldu.",
            started,
        )

    # 2. Guvenlik on-filtresi — LLM'den ve konu tespitinden ONCE.
    hit = next((p for p in BLOCKED_PATTERNS if p in key), None)
    if hit is not None:
        return _fallback(
            f"Guvenlik on-filtresi tetiklendi (kalip: {hit!r}). Talimat gecersiz "
            "kilma denemesi; sistem kurali degistirmez ve guvenli fallback oynatir.",
            started,
        )

    # 3. Ders kural tablosundan konu tespiti.
    topic, confidence = detect_topic(raw)
    if topic is None:
        # 4. Opsiyonel LLM katmani — YALNIZCA burada, yani kural tablosu
        # eslesmediginde. Guvenlik filtresi ve konu tespiti zaten gecildi.
        if use_llm:
            via_llm = _route_via_llm(raw, started)
            if via_llm is not None:
                return via_llm
        return _fallback(
            "Soru ders kural tablosundaki hicbir konuya eslesmedi; kapsam disi "
            "kabul edilip guvenli fallback oynatildi.",
            started,
            confidence=0.5,
        )

    clip_id = _clip_for_topic(topic)
    if clip_id is None:
        return _fallback(
            f"'{topic.stance}' grubunda klip bulunamadi; guvenli fallback.", started
        )

    matches = matched_keywords(raw, topic)
    reason = (
        f"Konu tespit edildi: {topic.key} (eslesen: {', '.join(matches)}). "
        f"Ders kurali durusu '{topic.stance}' olarak belirliyor."
    )
    return _response(clip_id, topic.stance, confidence, reason, False, started)


def advice_for(query: str) -> dict | None:
    """Yan panelde gösterilecek yapılandırılmış test önerisi."""
    topic, _ = detect_topic((query or "")[:_MAX_QUERY_CHARS])
    if topic is None:
        return None
    return {
        "title": topic.advice_title,
        "why": topic.advice_why,
        "cases": list(topic.advice_cases),
    }


if __name__ == "__main__":
    import sys

    text = " ".join(sys.argv[1:])
    print(json.dumps(route(text), ensure_ascii=False, indent=2))
    advice = advice_for(text)
    if advice:
        print(json.dumps(advice, ensure_ascii=False, indent=2))
