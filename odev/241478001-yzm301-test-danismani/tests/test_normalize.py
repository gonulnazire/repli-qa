# -*- coding: utf-8 -*-
"""`src/normalize.py` birim testleri."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from normalize import search_key, tokens  # noqa: E402


class TestSearchKey(unittest.TestCase):
    def test_turkish_dotted_capital_i(self):
        self.assertEqual(search_key("İNJECTION"), "injection")

    def test_dotless_i_maps_to_i(self):
        self.assertEqual(search_key("SINIR DEĞER"), "sinir deger")

    def test_strips_combining_marks(self):
        self.assertEqual(search_key("Kapsamı %60'ta"), "kapsami %60'ta")

    def test_collapses_whitespace(self):
        self.assertEqual(search_key("  çok   boşluk \n"), "cok bosluk")

    def test_naive_lower_would_fail_this(self):
        # "İ".lower() == "i\u0307"; normalizasyon bunu "i" yapmalı
        self.assertNotIn("\u0307", search_key("İ"))

    def test_tokens_splits_words(self):
        self.assertEqual(tokens("Sınır Değer Analizi"), ["sinir", "deger", "analizi"])


if __name__ == "__main__":
    unittest.main()
