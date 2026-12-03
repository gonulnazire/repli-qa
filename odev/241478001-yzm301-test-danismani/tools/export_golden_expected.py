# -*- coding: utf-8 -*-
"""Altın setin Python çıktılarını `data/golden_expected.json`'a aktarır.

Neden bu dosya var: arayuz (`src/router.js`) karari tarayicida verir, yani
`route()`'un IKINCI bir uygulamasi vardir. Kural tablosu kopyalanmaz
(`data/rules.json` tek kaynaktan uretilir) ama karar MANTIGI kopyalanir.
Iki uygulamanin ayni karari verdigini iddia etmek yetmez; olculmesi gerekir.

Bu betik altin setin her sorusunu Python'in `route()` fonksiyonundan gecirir
ve FIILEN dondurdugu degerleri yazar. Dikkat: altin setin `expected_clip`
degerleri DEGIL. Fark onemli — altin sette kasitli olarak duzeltilmemis 3
vaka var (B06/B07/B08) ve parite testi "JS, Python ile ayni mi" sorusunu
sorar, "JS dersi dogru biliyor mu" sorusunu sormaz. Ikincisini olcen zaten
`eval.py`.

Kullanim (bu klasorden):

    python3 tools/export_golden_expected.py

`latency_ms` KASITLI olarak disarida: iki ayri calisma zamaninda olculen sure
dogasi geregi ayni olmaz, karsilastirmaya sokulursa her kosu kirmizi doner.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

import router  # noqa: E402

GOLDEN_PATH = HERE / "tests" / "golden_eval.json"
OUT_PATH = HERE / "data" / "golden_expected.json"

# Paritede karsilastirilan alanlar. `latency_ms` yok (yukaridaki gerekce).
COMPARED_FIELDS = ("clip_id", "category", "confidence", "fallback")


def build() -> dict:
    cases = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        result = router.route(case["query"], use_llm=False)
        rows.append({
            "id": case["id"],
            "type": case["type"],
            "query": case["query"],
            **{field: result[field] for field in COMPARED_FIELDS},
        })
    return {
        "generated_by": "tools/export_golden_expected.py",
        "source": "tests/golden_eval.json",
        "note": (
            "Python route()'unun FIILEN dondurdugu degerler; altin setin "
            "beklenen degerleri degil. latency_ms kasitli olarak yok."
        ),
        "compared_fields": list(COMPARED_FIELDS),
        "cases": rows,
    }


def main() -> int:
    payload = build()
    OUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[OK] {len(payload['cases'])} vaka -> {OUT_PATH.relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
