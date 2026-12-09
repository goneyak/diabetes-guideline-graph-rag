import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from docling_body_candidates import build_candidates,verify_candidates,compact_with_offsets,match_exact

def fixture(raw,orig=None,flags=None,markers=None,cutoff=None):
    item={"self_ref":"#/texts/0","children":[],"label":"text","content_layer":"body",
          "text":orig or raw,"orig":orig or raw,"prov":[{"page_no":1}]}
    data={"body":{"children":[{"$ref":"#/texts/0"}]},"texts":[item]}
    pages=[{"text":raw,"tables":[],"review_flags":flags or []}]
    audit=[{"body_characters":len(raw) if cutoff is None else cutoff,
            "recommendation_candidates":markers or []}]
    return data,pages,audit

class CandidateTests(unittest.TestCase):
    def test_exact_original_whitespace_preserved(self):
        text="This is an original clinical paragraph with a line\nbreak and numeric threshold 7.0%."
        data,pages,audit=fixture(text,text.replace("\n"," "))
        c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
        self.assertEqual(len(c),1);self.assertEqual(c[0]["text"],text)
        self.assertEqual(verify_candidates(c,"x.pdf","a"*64,pages,audit),len(text))
        self.assertFalse(r)

    def test_no_numeric_correction(self):
        text="This is an original clinical paragraph with a numeric threshold of 7.0%."
        data,pages,audit=fixture(text,text.replace("7.0","8.0"))
        c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
        self.assertFalse(c);self.assertEqual(r[0]["reason"],"not_source_aligned")

    def test_ambiguous_span(self):
        text="A repeated original passage with identical clinical wording and threshold."
        data,pages,audit=fixture(text+"\n"+text,text)
        c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
        self.assertFalse(c);self.assertEqual(r[0]["reason"],"ambiguous_source_span")

    def test_cutoff(self):
        text="This is an original clinical paragraph with a numeric threshold of 7.0%."
        data,pages,audit=fixture(text,cutoff=0)
        c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
        self.assertFalse(c);self.assertEqual(r[0]["reason"],"bibliography_page")

    def test_complex_page_and_glyph(self):
        text="This is an original clinical paragraph with a numeric threshold of 7.0%."
        for t,flags,reason in [(text,["rotated_content_unresolved"],"complex_page_deferred"),
                               (text+" $",[],"ambiguous_glyph")]:
            data,pages,audit=fixture(t,flags=flags)
            c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
            self.assertFalse(c);self.assertEqual(r[0]["reason"],reason)

    def test_incomplete_recommendation(self):
        text="14.8 An original clinical recommendation that continues onto the next page."
        data,pages,audit=fixture(text,markers=[{"char_start":0,"char_end":len(text),"grade_candidates":[]}])
        c,r=build_candidates("x.pdf","a"*64,data,pages,audit)
        self.assertFalse(c);self.assertEqual(r[0]["reason"],"partial_or_merged_recommendation")

if __name__=="__main__":
    unittest.main()
