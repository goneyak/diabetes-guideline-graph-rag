import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from clinical_mentions import extract,mention,validate_mentions,evaluate,gold_template,gold_by_chunk

class MentionTests(unittest.TestCase):
    def test_span_and_longest_match(self):
        text="Type 2 diabetes\nmellitus and metformin, A1C, 70 mg/dL."
        m=extract(text)
        self.assertIn("Type 2 diabetes\nmellitus",[x["surface"] for x in m])
        self.assertNotIn("diabetes",[x["surface"] for x in m])
        self.assertIn("70 mg/dL",[x["surface"] for x in m])
        validate_mentions(text,m)

    def test_case_whitespace_and_numeric_sign(self):
        text="METFORMIN; glucose ≥ 7.0 mmol/L and 5–10 mg."
        m=extract(text)
        self.assertIn("METFORMIN",[x["surface"] for x in m])
        self.assertIn("≥ 7.0 mmol/L",[x["surface"] for x in m])
        self.assertIn("5–10 mg",[x["surface"] for x in m])

    def test_no_inferred_entities(self):
        self.assertEqual(extract("A study published in 2025 reported 32% and metforminx."),[])

    def test_invalid_offsets_and_duplicates(self):
        text="metformin"
        m=mention("Medication",0,9,text)
        with self.assertRaisesRegex(ValueError,"Ungrounded"):
            validate_mentions(text,[{**m,"surface":"insulin"}])
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            validate_mentions(text,[m,m])

    def test_exact_micro_metrics(self):
        text="metformin insulin diabetes"
        c={"chunk_id":"a","text":text}
        p={"a":[mention("Medication",0,9,text),mention("Medication",10,17,text)]}
        g={"a":[mention("Medication",0,9,text),mention("Disease",18,26,text)]}
        r=evaluate([c],p,g)
        self.assertEqual(r["micro"],{"tp":1,"fp":1,"fn":1,"precision":.5,"recall":.5,"f1":.5})
        self.assertIsNone(r["by_type"]["Procedure"]["f1"])

    def test_wrong_type_is_fp_and_fn(self):
        text="diabetes";c={"chunk_id":"a","text":text}
        r=evaluate([c],{"a":[mention("Symptom",0,8,text)]},{"a":[mention("Disease",0,8,text)]})
        self.assertEqual((r["micro"]["tp"],r["micro"]["fp"],r["micro"]["fn"]),(0,1,1))

    def test_pending_gold_cannot_score(self):
        c={"chunk_id":"a","text":"diabetes"}
        packet={"entries":[{"chunk":c,"chunk_sha256":"fixture"}]}
        g=gold_template(packet)
        with self.assertRaisesRegex(ValueError,"pending"):
            gold_by_chunk(g,packet,{"chunks":[c]})

    def test_reviewed_empty_gold_distinct_from_pending(self):
        c={"chunk_id":"a","text":"nothing to extract"}
        packet={"entries":[{"chunk":c,"chunk_sha256":"fixture"}]}
        g=gold_template(packet)
        g["labels"][0].update(status="COMPLETE",reviewer="synthetic")
        self.assertEqual(gold_by_chunk(g,packet,{"chunks":[c]}),{"a":[]})

if __name__=="__main__":
    unittest.main()
