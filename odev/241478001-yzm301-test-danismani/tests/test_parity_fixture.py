# -*- coding: utf-8 -*-
"""`data/golden_expected.json` tazeliği — parite testinin dürüstlük koşulu.

Arayuzdeki "Parite testini kos" dugmesi, JS yonlendiricisini bu fixture ile
karsilastirir. Fixture eskirse (Python tarafi degisti, fixture yeniden
uretilmedi) parite testi YESIL dondugu halde hicbir sey kanitlamaz: JS,
Python'in artik vermedigi bir karara uyuyor olur.

Bu test o sessiz yalani imkansiz kilar: fixture ile canli `route()` ciktisi
ayrismissa kirmizi doner ve ne yapilmasi gerektigini soyler.
"""

import json
import sys
import unittest
from pathlib import Path

SUBMISSION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUBMISSION))
sys.path.insert(0, str(SUBMISSION / "src"))

import router  # noqa: E402
from tools.export_golden_expected import COMPARED_FIELDS  # noqa: E402

FIXTURE_PATH = SUBMISSION / "data" / "golden_expected.json"
GOLDEN_PATH = SUBMISSION / "tests" / "golden_eval.json"

REGENERATE = "python3 tools/export_golden_expected.py"


class TestParityFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        cls.golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))

    def test_fixture_covers_every_golden_case(self):
        self.assertEqual(
            [c["id"] for c in self.fixture["cases"]],
            [c["id"] for c in self.golden],
            msg=f"Fixture altin setle ayni vakalari tutmuyor. Yeniden uret: {REGENERATE}",
        )

    def test_fixture_matches_live_route_output(self):
        for case in self.fixture["cases"]:
            with self.subTest(case=case["id"]):
                live = router.route(case["query"], use_llm=False)
                for field in COMPARED_FIELDS:
                    self.assertEqual(
                        case[field], live[field],
                        msg=(f"{case['id']}.{field} eskimis "
                             f"(fixture={case[field]!r}, canli={live[field]!r}). "
                             f"Yeniden uret: {REGENERATE}"),
                    )

    def test_latency_is_not_part_of_the_comparison(self):
        """Gecikme paritede karsilastirilmaz; iki calisma zamani ayni sureyi vermez."""
        self.assertNotIn("latency_ms", COMPARED_FIELDS)
        for case in self.fixture["cases"]:
            self.assertNotIn("latency_ms", case)

    def test_fixture_holds_actual_output_not_golden_expectations(self):
        """B06 kasitli basarisiz bir vaka: fixture Python'in FIILEN dondurdugunu tutar.

        Altin set B06 icin `KE02`/`evet` bekler, Python ise fallback dondurur.
        Fixture beklenen degeri tutsa, parite testi JS'i yanlis bir hedefe
        kiyaslar ve dogru calisan JS kirmizi gorunur.
        """
        b06_fixture = next(c for c in self.fixture["cases"] if c["id"] == "B06")
        b06_golden = next(c for c in self.golden if c["id"] == "B06")
        self.assertTrue(b06_fixture["fallback"])
        self.assertNotEqual(b06_fixture["clip_id"], b06_golden["expected_clip"])


if __name__ == "__main__":
    unittest.main()
