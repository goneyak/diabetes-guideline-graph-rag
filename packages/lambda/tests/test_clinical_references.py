import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from clinical_references import analyze_reference_boundary,reference_boundary

def page(text, table=False):
    p={"text":text,"blocks":[{"char_start":0,"char_end":len(text),"bbox":[10,10,20,20]}],"tables":[]}
    if table:
        p["tables"]=[{"table_index":0,"bbox":[0,0,30,30],"row_count":3,"col_count":2}]
    return p


class ReferenceTests(unittest.TestCase):
    def test_table_headers_do_not_block_real_heading(self):
        pages=[page("References\nVaccine schedule",True),page("References\nMore table cells",True),
               page("Clinical body"),page("References\n1. Author\n2. Author")]
        boundary,status,ev=analyze_reference_boundary(pages)
        self.assertEqual(boundary,(3,0))
        self.assertEqual(status,"reference_boundary_candidate_review")
        self.assertEqual([e["classification"] for e in ev],
            ["table_header_candidate","table_header_candidate","bibliography_candidate"])

    def test_table_with_immediate_bibliography_is_ambiguous(self):
        boundary,_,ev=analyze_reference_boundary([page("Body"),page("References\n1. A\n2. B",True)])
        self.assertIsNone(boundary)
        self.assertEqual(ev[0]["classification"],"ambiguous_table_and_bibliography")

    def test_second_heading_not_silently_discarded(self):
        self.assertIsNone(reference_boundary([page("Body"),page("References\nOther content"),
                                              page("References\n1. A\n2. B")])[0])

    def test_reference_number_sequence_required(self):
        for text in ["References\n2. A\n3. B","References\n1. A\n3. B",
                     "References\nNarrative text\n1. A\n2. B"]:
            self.assertIsNone(reference_boundary([page("Body"),page(text)])[0])

    def test_late_heading_with_table_elsewhere(self):
        p=page("References\n1. A\n2. B",True)
        p["tables"][0]["bbox"]=[40,40,60,60]
        self.assertEqual(reference_boundary([page("Body"),p])[0],(1,0))

    def test_early_heading_preserved(self):
        self.assertIsNone(reference_boundary([page("References\n1. A\n2. B"),
                                             page("Body"),page("Body")])[0])


if __name__=="__main__":
    unittest.main()
