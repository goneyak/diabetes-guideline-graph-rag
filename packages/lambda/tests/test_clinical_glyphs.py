import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from clinical_glyphs import analyze_glyphs, FONT, SOURCE_SHA256, TARGETS


def fixture(page=3):
    chars = [{"c": "$", "bbox": list(b)} for b in TARGETS[page]]
    raw = "$" * len(chars) + "\n"
    blocks = [{"block_number": 0, "char_start": 0, "char_end": len(raw)}]
    data = {"blocks": [{"number": 0, "lines": [{"dir": (0,-1),
             "spans": [{"font": FONT, "chars": chars}]}]}]}
    return raw, blocks, data


class GlyphTests(unittest.TestCase):
    def test_exact_pinned_targets_and_reversible(self):
        raw, blocks, data = fixture()
        out = analyze_glyphs(raw, blocks, data, SOURCE_SHA256, 3)
        self.assertEqual(out["text"], "≥"*5 + "\n")
        self.assertEqual(len(out["glyph_corrections"]), 5)
        self.assertIn("rotated_content_unresolved", out["review_flags"])
        self.assertNotIn("unresolved_special_font_dollar", out["review_flags"])

    def test_other_document_never_patched(self):
        raw, blocks, data = fixture()
        out = analyze_glyphs(raw, blocks, data, "0"*64, 3)
        self.assertEqual(out["text"], raw)
        self.assertIn("unresolved_special_font_dollar", out["review_flags"])

    def test_missing_target_fails_closed(self):
        raw, blocks, data = fixture()
        data["blocks"][0]["lines"][0]["spans"][0]["chars"][0]["bbox"][0] += 1
        out = analyze_glyphs(raw, blocks, data, SOURCE_SHA256, 3)
        self.assertEqual(out["text"], raw)
        self.assertEqual(out["glyph_corrections"], [])
        self.assertIn("glyph_alignment_unresolved", out["review_flags"])

    def test_block_alignment_fails_closed(self):
        raw, blocks, data = fixture()
        out = analyze_glyphs("!" + raw, blocks, data, SOURCE_SHA256, 3)
        self.assertEqual(out["text"], "!" + raw)
        self.assertIn("glyph_alignment_unresolved", out["review_flags"])

    def test_unrelated_dollar_preserved(self):
        raw, blocks, data = fixture()
        out = analyze_glyphs(raw + "$100", blocks, data, SOURCE_SHA256, 3)
        self.assertEqual(out["text"], "≥"*5 + "\n$100")


if __name__ == "__main__":
    unittest.main()
