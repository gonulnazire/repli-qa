#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bir kerelik katalog çıkarıcı.

`examples/akademi-lab/index.html` icindeki gomulu katalogdan yalnizca
yonlendirilebilir karar gruplarini alir ve `data/catalog.json` olarak yazar.

Arsiv dosyalari kopyalanmaz: video/poster yollari `../../examples/akademi-lab/`
onekiyle goreli kalir, boylece teslim klasoru hafif kalir ve arsive dokunulmaz.

Kullanim (repo kokunden):
    python3 odev/241478001-yzm301-test-danismani/tools/extract_catalog.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Yalnizca karar bildiren gruplar yonlendirmeye girer.
# `kufur-tepkileri`, `tavuk`, `oyun`, `tarife-operator`, `diger` ve `intro`
# kasitli olarak disaridadir: akademik bir test danismani bir soruya kufur
# ya da espri klibi oynatamaz.
ROUTABLE_GROUPS = ("evet", "hayir", "cekince", "bilemedi", "acik-uclu", "tesvik")

ARCHIVE_PREFIX = "../../examples/akademi-lab/"
CLIP_FIELDS = ("id", "title", "group", "duration", "video", "poster", "transcript")

_SCRIPT_RE = re.compile(
    r'<script id="catalog-data"[^>]*>(?P<json>.*?)</script>',
    re.DOTALL,
)


def _clip_row(raw: dict) -> dict:
    """Arsiv klibini teslimin ihtiyaci olan alanlara indirger."""
    row = {field: raw.get(field) for field in CLIP_FIELDS}
    for path_field in ("video", "poster"):
        value = row.get(path_field)
        row[path_field] = ARCHIVE_PREFIX + value if value else None
    return row


def extract_catalog(html_path: Path, out_path: Path) -> dict:
    html = html_path.read_text(encoding="utf-8")
    match = _SCRIPT_RE.search(html)
    if match is None:
        raise ValueError(f"catalog-data blogu bulunamadi: {html_path}")

    source = json.loads(match.group("json"))
    raw_clips = source.get("clips", [])
    wait_id = source.get("waitClipId")

    wait_raw = next((c for c in raw_clips if c.get("id") == wait_id), None)
    if wait_raw is None:
        raise ValueError(f"bekleme klibi katalogda yok: {wait_id!r}")

    clips = [_clip_row(c) for c in raw_clips if c.get("group") in ROUTABLE_GROUPS]
    if not clips:
        raise ValueError("yonlendirilebilir klip bulunamadi")

    catalog = {
        "source": "examples/akademi-lab/index.html",
        "wait_clip": _clip_row(wait_raw),
        "routable_groups": list(ROUTABLE_GROUPS),
        "clips": clips,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return catalog


def main() -> int:
    here = Path(__file__).resolve().parent
    submission = here.parent
    repo_root = submission.parents[1]

    html_path = repo_root / "examples" / "akademi-lab" / "index.html"
    out_path = submission / "data" / "catalog.json"

    catalog = extract_catalog(html_path, out_path)
    groups = sorted({c["group"] for c in catalog["clips"]})
    print(
        f"[OK] {len(catalog['clips'])} klip, {len(groups)} grup, "
        f"bekleme klibi: {catalog['wait_clip']['id']}"
    )
    print(f"     gruplar: {', '.join(groups)}")
    print(f"     yazildi: {out_path.relative_to(repo_root).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
