import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from clinical_assertions import span,make_record,validate_record,TYPES

class AssertionTests(unittest.TestCase):
    def setUp(self):
        self.c={"chunk_id":"synthetic","source":"fixture.pdf","text":"Test X 75-g if needed. A",
                "provenance":{"page":1},"structure":{"recommendation_candidates":[{"number":"1.1"}]}}
        r=make_record(self.c);t=self.c["text"]
        r["mentions"]=[{"id":"x","type":"ExaminationMethod","span":span(t,"Test X"),
                        "concept_links":[],"review_required":True},
                       {"id":"dose","type":"ExaminationAttribute","span":span(t,"75-g"),
                        "concept_links":[],"review_required":True}]
        r["assertions"]=[{"id":"a","recommendation_id":"1.1","predicate":"EXAM_ATTRIBUTE",
                          "modality":"DESCRIPTIVE","subjects":["x"],"objects":["dose"],
                          "subject_operator":"UNSPECIFIED","object_operator":"UNSPECIFIED",
                          "evidence":span(t,t),"condition":None,"grade":{"value":"A",
                          "evidence":span(t,"A"),"review_required":True},"review_required":True}]
        self.r=r

    def test_valid_new_type(self):
        self.assertIn("ExaminationAttribute",TYPES)
        validate_record(self.c,self.r)

    def test_no_fake_span(self):
        self.r["mentions"][1]["span"]["surface"]="75 mg"
        with self.assertRaisesRegex(ValueError,"Ungrounded"):
            validate_record(self.c,self.r)

    def test_no_promotion(self):
        self.r["clinical_approval"]=True
        with self.assertRaisesRegex(ValueError,"promoted"):
            validate_record(self.c,self.r)

    def test_dangling_object(self):
        self.r["assertions"][0]["objects"]=["invented"]
        with self.assertRaisesRegex(ValueError,"Unknown mention"):
            validate_record(self.c,self.r)

    def test_grade_mismatch(self):
        self.r["assertions"][0]["grade"]["value"]="B"
        with self.assertRaisesRegex(ValueError,"grade"):
            validate_record(self.c,self.r)

    def test_invalid_condition(self):
        self.r["assertions"][0]["condition"]={"op":"OR","children":[],"evidence":span(self.c["text"],"if needed")}
        with self.assertRaisesRegex(ValueError,"condition group"):
            validate_record(self.c,self.r)

    def test_shared_expression(self):
        self.r["mentions"][0]["concept_links"]=[{"label":"X1","kind":"shared_modifier","review_required":True},
                                               {"label":"X2","kind":"shared_modifier","review_required":True}]
        validate_record(self.c,self.r)
        self.r["mentions"][0]["concept_links"][0]["kind"]="literal"
        with self.assertRaisesRegex(ValueError,"shared expression"):
            validate_record(self.c,self.r)

    def test_invalid_sequence(self):
        self.r["sequence"]=[{"before":"a","after":"a","kind":"ADD_IF_NEEDED","review_required":True,"evidence":span(self.c["text"],"if needed")}]
        with self.assertRaisesRegex(ValueError,"sequence"):
            validate_record(self.c,self.r)

    def test_invalid_group(self):
        self.r["assertion_groups"]=[{"op":"AND_OR","members":["a","absent"],"evidence":span(self.c["text"],"Test X"),"review_required":True}]
        with self.assertRaisesRegex(ValueError,"assertion group"):
            validate_record(self.c,self.r)

    def test_ambiguous_span(self):
        with self.assertRaisesRegex(ValueError,"unique"):
            span("A A","A")
        self.assertEqual(span("A A","A",1)["start"],2)

if __name__=="__main__":
    unittest.main()
