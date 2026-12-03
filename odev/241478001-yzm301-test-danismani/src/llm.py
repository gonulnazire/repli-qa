# -*- coding: utf-8 -*-
"""Opsiyonel hafif LLM katmanı (OpenRouter).

Bu katman UCTAN UCA OPSIYONELDIR ve bu teslimde API anahtari YOKTUR.
Tasarim kurali: `classify` hicbir kosulda yukariya istisna firlatmaz.
Anahtar yok, ag yok, timeout, bozuk JSON, beklenmeyen cevap — hepsinde
`None` doner ve `router.py` guvenli fallback'e duser.

Gerekce: teslimin calismasi bir ag kaynagina baglanmamali. Eval ve arayuz
anahtarsiz da uctan uca kosar; bedeli `eval_report.md`'de aciktir
(anahtarsiz kosuda bu katman olculmemistir).

Bagimlilik yok: `urllib.request` standart kutuphanededir.
"""

from __future__ import annotations

import json
import os
import urllib.request

from normalize import search_key

_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
_DEFAULT_MODEL = "qwen/qwen-2.5-7b-instruct:free"

_SYSTEM_PROMPT = (
    "Sen bir yazilim testi danismaninin siniflandirma katmanisin. "
    "Kullanicinin sorusuna verilecek DURUSU sec. "
    "YALNIZCA verilen secenek listesinden tek bir kelime dondur, aciklama yazma."
)


def llm_available() -> bool:
    """API anahtarı tanımlı mı?"""
    return bool(os.environ.get("OPENROUTER_API_KEY", "").strip())


def classify(query: str, candidates: list[str], timeout_ms: int) -> str | None:
    """Soruyu `candidates` içinden bir duruşa eşler; başarısızlıkta `None`.

    `candidates` disinda bir cevap KABUL EDILMEZ. Model uydurursa, halusine
    ederse veya yonlendirmeye kapali bir grup adi dondurursa sonuc `None`
    olur — yani model, katalog kisitlarini asamaz.
    """
    if not llm_available():
        return None
    if not candidates:
        return None

    body = json.dumps({
        "model": os.environ.get("OPENROUTER_MODEL", _DEFAULT_MODEL),
        "temperature": 0,
        "max_tokens": 8,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",
             "content": f"Secenekler: {', '.join(candidates)}\nSoru: {query}"},
        ],
    }).encode("utf-8")

    request = urllib.request.Request(
        _ENDPOINT,
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY'].strip()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=max(timeout_ms, 1) / 1000) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        answer = payload["choices"][0]["message"]["content"]
    except Exception:
        # Bilincli genis yakalama: bu katmanin tek sozu "ya cevap, ya None".
        # Hangi istisna oldugu cagiranin kararini degistirmez.
        return None

    normalized = search_key(str(answer))
    return normalized if normalized in candidates else None
