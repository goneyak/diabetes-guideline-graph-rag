import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from clinical_tables import rotate_box, source_box, locate, make_cell, reconstruct_rotated_table
from clinical_glyphs import SOURCE_SHA256


class TableTests(unittest.TestCase):
    def test_coordinate_roundtrip(self):
        b = [12,34,56,78]
        self.assertEqual(source_box(rotate_box(b,100),100),b)

    def test_grid_boundary_single_assignment(self):
        self.assertEqual(locate([0,10,20],10),1)
        self.assertIsNone(locate([0,10,20],20))

    def test_cell_line_order_and_correction_provenance(self):
        def c(t,x,y,n=None):
            return {"text":t,"upright_bbox":[x,y,x+1,y+2],
                    "source_bbox":[y,100-x-1,y+2,100-x],
                    "baseline":y+1,"offset":n}
        cell = make_cell([c("B",3,10),c("A",0,10),c("≥",0,20,9)],
                         [0,0,20,30],100)
        self.assertEqual(cell["text"],"A B\n≥")
        self.assertEqual(cell["glyph_correction_offsets"],[9])
        self.assertEqual(cell["source_character_count"],3)

    def test_unknown_source_not_reconstructed(self):
        self.assertIsNone(reconstruct_rotated_table({}, "0"*64,2,593.972,782.986,[]))

    def test_changed_geometry_fails_closed(self):
        result = reconstruct_rotated_table({},SOURCE_SHA256,2,600,782.986,[])
        self.assertEqual(result["status"],"unresolved")
        self.assertIn("unexpected_page_size",result["validation_errors"])

    def test_missing_content_is_not_approved(self):
        result = reconstruct_rotated_table({},SOURCE_SHA256,2,593.972,782.986,[])
        self.assertEqual(result["status"],"unresolved")
        self.assertIn("empty_expected_body_cell",result["validation_errors"])
        self.assertTrue(result["requires_clinical_review"])


if __name__ == "__main__":
    unittest.main()
