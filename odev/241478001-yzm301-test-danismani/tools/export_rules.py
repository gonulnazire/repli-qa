#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kural tablosunu `knowledge.py`'dan `data/rules.json`'a aktarır.

Neden: arayuzun (`index.html`/`src/router.js`) kural tablosuna ihtiyaci var.
Tabloyu JS'e ELLE kopyalamak iki kaynak yaratir ve biri degistiginde digeri
sessizce kayar. Tablo tek yerde (`knowledge.py`) durur, buradan uretilir.

Kullanim (teslim klasorunden):
    python3 tools/export_rules.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUBMISSION = HERE.parent
sys.path.insert(0, str(SUBMISSION / "src"))

from knowledge import (  # noqa: E402
    BLOCKED_PATTERNS,
    ROUTABLE_STANCES,
    STANCE_TOPIC_INDEX,
    TOPICS,
)
from router import _FALLBACK_GROUP, _fallback_clip_id  # noqa: E402

OUT_PATH = SUBMISSION / "data" / "rules.json"


def build_rules() -> dict:
    return {
        "generated_by": "tools/export_rules.py",
        "routable_stances": list(ROUTABLE_STANCES),
        "fallback": {
            "group": _FALLBACK_GROUP,
            "clip_id": _fallback_clip_id(),
        },
        "blocked_patterns": list(BLOCKED_PATTERNS),
        "topics": [
            {
                "key": t.key,
                "keywords": list(t.keywords),
                "stance": t.stance,
                "stance_index": STANCE_TOPIC_INDEX[t.key],
                "advice_title": t.advice_title,
                "advice_why": t.advice_why,
                "advice_cases": list(t.advice_cases),
            }
            for t in TOPICS
        ],
    }


def main() -> int:
    rules = build_rules()
    OUT_PATH.write_text(
        json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[OK] {len(rules['topics'])} konu, {len(rules['blocked_patterns'])} guvenlik kalibi")
    print(f"     fallback: {rules['fallback']['clip_id']} ({rules['fallback']['group']})")
    print(f"     yazildi: data/{OUT_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
