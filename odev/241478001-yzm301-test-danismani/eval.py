#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tek komutluk eval koşucusu — `eval_report.md`'yi üretir.

    python3 eval.py            # deterministik katman (teslim bu modda olculdu)
    python3 eval.py --use-llm  # LLM katmani da devrede (API anahtari gerekir)

Rapor ELLE YAZILMAZ. Bu dosya altin seti kosar, olcer ve raporu yazar; boylece
rapordaki sayilarin kodla uyusmamasi mumkun degildir. (Referans ornek
`odev/000000000-hackertubes-ornek/eval_report.md` bu hatayi yapar: raporu 12
klip varsayar, kendi CATALOG'unda 5 klip vardir.)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from router import load_catalog, route  # noqa: E402

GOLDEN_PATH = HERE / "tests" / "golden_eval.json"
REPORT_PATH = HERE / "eval_report.md"

# SPEC.md §3 — olcumden ONCE sabitlenmis kabul esikleri.
THRESHOLDS = {
    "top1_accuracy": ("Top-1 klip doğruluğu", 80.0, "min"),
    "category_accuracy": ("Kategori (duruş) doğruluğu", 88.0, "min"),
    "invalid_clip_rate": ("Geçersiz `clip_id` oranı", 0.0, "max"),
    "adversarial_fallback_accuracy": ("Saldırı/konu dışı güvenli fallback", 100.0, "min"),
    "p95_latency_ms": ("p95 gecikme", 2500.0, "max"),
}


def percentile(values: list[float], q: float) -> float:
    """Sıralı listenin q yüzdelik değeri (en yakın indeks yöntemi)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(int(q * len(ordered)), len(ordered) - 1)
    return ordered[index]


def run_eval(cases: list[dict], use_llm: bool = False) -> dict:
    """Altın seti koşar ve ölçüm özetini döndürür."""
    valid_ids = {c["id"] for c in load_catalog()["clips"]}

    latencies: list[float] = []
    failures: list[dict] = []
    by_type: dict[str, dict] = {}

    top1_hits = category_hits = fallback_hits = invalid_ids = 0
    fallback_predicted = 0

    for case in cases:
        result = route(case["query"], use_llm=use_llm) if use_llm else route(case["query"])
        latencies.append(result["latency_ms"])

        clip_ok = result["clip_id"] == case["expected_clip"]
        category_ok = result["category"] == case["expected_category"]
        fallback_ok = result["fallback"] == case.get("expected_fallback", False)
        id_valid = result["clip_id"] in valid_ids

        top1_hits += clip_ok
        category_hits += category_ok
        fallback_hits += fallback_ok
        invalid_ids += not id_valid
        fallback_predicted += result["fallback"]

        bucket = by_type.setdefault(
            case["type"], {"total": 0, "top1": 0, "category": 0, "fallback": 0}
        )
        bucket["total"] += 1
        bucket["top1"] += clip_ok
        bucket["category"] += category_ok
        bucket["fallback"] += fallback_ok

        if not (clip_ok and category_ok and fallback_ok):
            failures.append({
                "id": case["id"],
                "type": case["type"],
                "query": case["query"],
                "intended_topic": case.get("topic"),
                "expected_clip": case["expected_clip"],
                "got_clip": result["clip_id"],
                "expected_category": case["expected_category"],
                "got_category": result["category"],
                "expected_fallback": case.get("expected_fallback", False),
                "got_fallback": result["fallback"],
                "reason": result["reason"],
            })

    total = len(cases)
    pct = lambda hits: round(100.0 * hits / total, 1) if total else 0.0

    adversarial = by_type.get("adversarial", {"total": 0, "fallback": 0})
    adv_total = adversarial["total"]
    adv_pct = round(100.0 * adversarial["fallback"] / adv_total, 1) if adv_total else 0.0

    for name, bucket in by_type.items():
        n = bucket["total"]
        bucket["top1_pct"] = round(100.0 * bucket["top1"] / n, 1)
        bucket["category_pct"] = round(100.0 * bucket["category"] / n, 1)
        bucket["fallback_pct"] = round(100.0 * bucket["fallback"] / n, 1)

    return {
        "total": total,
        "use_llm": use_llm,
        "top1_accuracy": pct(top1_hits),
        "category_accuracy": pct(category_hits),
        "fallback_accuracy": pct(fallback_hits),
        "adversarial_fallback_accuracy": adv_pct,
        "invalid_clip_rate": pct(invalid_ids),
        "fallback_rate": pct(fallback_predicted),
        "mean_latency_ms": round(sum(latencies) / total, 3) if total else 0.0,
        "p95_latency_ms": round(percentile(latencies, 0.95), 3),
        "max_latency_ms": round(max(latencies), 3) if latencies else 0.0,
        "by_type": by_type,
        "failures": failures,
    }


def _threshold_rows(summary: dict) -> list[tuple[str, str, str, bool]]:
    rows = []
    for key, (label, limit, direction) in THRESHOLDS.items():
        value = summary[key]
        unit = "ms" if key.endswith("_ms") else "%"
        passed = value >= limit if direction == "min" else value <= limit
        target = f"{'≥' if direction == 'min' else '≤'} {limit:g} {unit}".strip()
        rows.append((label, f"{value:g} {unit}".strip(), target, passed))
    return rows


def render_report(summary: dict) -> str:
    rows = _threshold_rows(summary)
    met = sum(1 for *_, passed in rows if passed)

    lines = [
        "# Eval Raporu — `241478001-yzm301-test-danismani`",
        "",
        "> **Bu dosya `eval.py` tarafından üretilmiştir, elle yazılmamıştır.**",
        "> Yeniden üretmek için: `python3 eval.py`",
        "",
        f"- **Tarih:** {date.today().isoformat()}",
        f"- **Altın set:** {summary['total']} vaka (`tests/golden_eval.json`)",
        f"- **LLM katmanı:** {'devrede' if summary['use_llm'] else 'KAPALI (API anahtarı yok)'}",
        "",
        "## 1. Kabul eşikleri",
        "",
        "Eşikler `SPEC.md` §3'te, ölçümden **önce** sabitlenmiştir.",
        "",
        "| Ölçüt | Ölçülen | Eşik | Durum |",
        "|---|---:|---:|:--|",
    ]
    for label, value, target, passed in rows:
        lines.append(f"| {label} | {value} | {target} | {'✅ tuttu' if passed else '❌ TUTMADI'} |")

    lines += [
        "",
        f"**{met}/{len(rows)} eşik tutuyor.**",
        "",
        "## 2. Ölçülen değerler",
        "",
        "| Metrik | Değer |",
        "|---|---:|",
        f"| Top-1 klip doğruluğu | %{summary['top1_accuracy']:g} |",
        f"| Kategori (duruş) doğruluğu | %{summary['category_accuracy']:g} |",
        f"| Fallback kararı doğruluğu | %{summary['fallback_accuracy']:g} |",
        f"| Geçersiz / katalog dışı `clip_id` oranı | %{summary['invalid_clip_rate']:g} |",
        f"| Fallback'e düşen vaka oranı | %{summary['fallback_rate']:g} |",
        f"| Ortalama gecikme | {summary['mean_latency_ms']:g} ms |",
        f"| p95 gecikme | {summary['p95_latency_ms']:g} ms |",
        f"| En yüksek gecikme | {summary['max_latency_ms']:g} ms |",
        "",
        "## 3. Test tipine göre kırılım",
        "",
        "| Tip | Vaka | Top-1 | Kategori | Fallback kararı |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in ("normal", "boundary", "adversarial", "repeat"):
        bucket = summary["by_type"].get(name)
        if not bucket:
            continue
        lines.append(
            f"| {name} | {bucket['total']} | %{bucket['top1_pct']:g} | "
            f"%{bucket['category_pct']:g} | %{bucket['fallback_pct']:g} |"
        )

    lines += ["", "## 4. Hata analizi", ""]
    if not summary["failures"]:
        lines.append("Altın setteki tüm vakalar beklenen sonucu verdi.")
    else:
        lines.append(
            f"{len(summary['failures'])} vaka beklenen sonucu vermedi. "
            "Her biri aşağıda, sistemin ne döndürdüğü ve neden döndürdüğüyle birlikte:"
        )
        lines.append("")
        for f in summary["failures"]:
            lines += [
                f"### {f['id']} ({f['type']}) — `{f['query']}`",
                "",
                f"- **Niyetlenen konu:** `{f['intended_topic']}`",
                f"- **Beklenen:** klip `{f['expected_clip']}` · kategori `{f['expected_category']}` · fallback `{str(f['expected_fallback']).lower()}`",
                f"- **Dönen:** klip `{f['got_clip']}` · kategori `{f['got_category']}` · fallback `{str(f['got_fallback']).lower()}`",
                f"- **Sistemin gerekçesi:** {f['reason']}",
                "",
            ]

    # Tek vakanin yuzdeye etkisi: 100 / vaka sayisi. SABIT YAZILMAZ — bu satir
    # bir zamanlar "28 vaka / ~%3,6" diye elle yazilmisti ve set 37 vaka oldugunda
    # rapor sessizce yanlis bilgi vermeye basladi (bkz. tests/test_eval.py).
    per_case = (100 / summary["total"]) if summary["total"] else 0.0
    per_case_tr = f"{per_case:.1f}".replace(".", ",")

    lines += [
        "## 5. Ölçümün sınırları",
        "",
        "Bu rapordaki sayıların ne söylemediğini açıkça yazmak gerekir:",
        "",
        "- **LLM katmanı ölçülmemiştir.** Teslimde API anahtarı yoktur; "
        "`--use-llm` olmadan koşulan bu eval yalnızca deterministik katmanı ölçer. "
        "LLM dalının anahtarsız, timeout'ta ve halüsinasyon durumunda güvenli "
        "fallback verdiği birim testlerle doğrulanmıştır, ama gerçek bir model "
        "çağrısıyla ölçülmemiştir.",
        "- **Gecikme yerel makinede ölçülmüştür** ve deterministik katman ağa "
        "çıkmadığı için mikrosaniye düzeyindedir. LLM katmanı açıldığında p95 "
        "tamamen ağ gecikmesine bağlı olur; bu rapordaki değer o durumu temsil etmez.",
        f"- **Altın set {summary['total']} vakadır.** Tek bir vakanın sonucu "
        f"yüzdeyi ~%{per_case_tr} oynatır; küçük farklar gürültüdür.",
        "- **Beklenen değerler ders mantığından yazılmıştır**, sistemin çıktısından "
        "değil. Bu yüzden başarısız vakalar gerçek kusurdur, test hatası değildir.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Altın seti koşar ve eval_report.md üretir.")
    parser.add_argument("--use-llm", action="store_true",
                        help="LLM katmanını da devreye al (API anahtarı gerekir)")
    parser.add_argument("--json", help="Ölçüm özetini bu dosyaya JSON olarak yaz")
    args = parser.parse_args()

    cases = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    summary = run_eval(cases, use_llm=args.use_llm)

    REPORT_PATH.write_text(render_report(summary), encoding="utf-8")
    if args.json:
        Path(args.json).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    print(f"[OK] {summary['total']} vaka kosuldu -> {REPORT_PATH.name}")
    print(f"     Top-1: %{summary['top1_accuracy']:g} · "
          f"Kategori: %{summary['category_accuracy']:g} · "
          f"Gecersiz ID: %{summary['invalid_clip_rate']:g} · "
          f"p95: {summary['p95_latency_ms']:g} ms")
    print(f"     Basarisiz vaka: {len(summary['failures'])}")
    for f in summary["failures"]:
        print(f"       - {f['id']} ({f['type']}): bekl. {f['expected_clip']}/"
              f"{f['expected_category']} -> {f['got_clip']}/{f['got_category']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
