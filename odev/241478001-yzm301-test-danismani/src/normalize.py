# -*- coding: utf-8 -*-
"""Türkçe-doğru metin normalizasyonu.

Neden ayri bir modul: naif `str.lower()` Turkce icin bozuktur.

- `"İ".lower()` sonucu `"i\u0307"`, yani `i` + birlesen nokta. Iki karakter.
  Anahtar kelime `"injection"` ile karsilastirildiginda sessizce eslesmez.
- `"ı".lower()` sonucu `"ı"` olarak kalir; `"kapsami"` ile eslesmez.

Bu iki durum `examples/akademi-lab/index.html` icindeki `searchKey()`
fonksiyonunda dogru ele alinmis, referans `odev/000000000-hackertubes-ornek/
src/router.py` icinde ele alinmamistir. Bu modul dogru olani yapar.
"""

from __future__ import annotations

import re
import unicodedata

# Turkce'ye ozgu, NFD ayrismasinin cozemedigi harfler.
# `ı` ayrismaz (tek kod noktasi), `İ` ise ayristiginda birlesen nokta birakir.
_PRE_MAP = str.maketrans({
    "İ": "i",
    "ı": "i",
    "I": "i",
})

_WHITESPACE_RE = re.compile(r"\s+")


def search_key(text: str) -> str:
    """Eşleştirmeye hazır anahtar metin döndürür.

    Sira onemli: once acik eslemeler, sonra `lower()`, sonra NFD ayrismasi ve
    birlesen isaretlerin atilmasi, en sonda bosluk sadelestirmesi.
    """
    if not text:
        return ""

    mapped = text.translate(_PRE_MAP).lower()
    decomposed = unicodedata.normalize("NFD", mapped)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _WHITESPACE_RE.sub(" ", stripped).strip()


def tokens(text: str) -> list[str]:
    """`search_key` çıktısının kelimeleri."""
    key = search_key(text)
    return key.split() if key else []
