import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from clinical_recommendations import recommendation_rects,collect_region_lines,extract_candidates,split_with_boundaries,drawing_diagnostics,PINNED_REGIONS
from clinical_glyphs import SOURCE_SHA256


def regions(text, needles):
    lines=[]
    pos=0
    for line in text.splitlines(keepends=True):
        if any(line.startswith(n) for n in needles):
            lines.append({"start":pos,"end":pos+len(line),"bbox":[1,2,3,4],
                          "regions":[0],"red_terminal_grade":line.strip()[-1] if line.strip()[-1] in "ABCE" else None})
        pos+=len(line)
    return {"rectangles":[[0,0,100,100]],"lines":lines,"alignment_failures":0}


class RecommendationTests(unittest.TestCase):
    def test_visual_fill_rect(self):
        self.assertEqual(recommendation_rects([{"fill":(.9,.78,.78),"fill_opacity":1,
             "items":[("re",[0,0,100,20],1)]}]),[[0,0,100,20]])
        self.assertEqual(recommendation_rects([{"fill":(.8,.8,.8),"fill_opacity":1,
             "items":[("re",[0,0,100,20],1)]}]),[])

    def test_missing_third_column_regions_are_source_pinned(self):
        self.assertEqual(recommendation_rects([],SOURCE_SHA256,4),
                         [list(r) for r in PINNED_REGIONS[4]])
        self.assertEqual(recommendation_rects([],"0"*64,4),[])
        self.assertEqual(recommendation_rects([],SOURCE_SHA256,5),[])

    def test_diagnostics_preserve_unhandled_path(self):
        d={"fill":(.9,.78,.78),"fill_opacity":1,"rect":[0,0,100,20],
           "items":[("l",(0,0),(100,0))]}
        self.assertEqual(recommendation_rects([d]),[])
        self.assertEqual(drawing_diagnostics([d])[0]["path_types"],["l"])

    def test_excludes_foreign_chapter_and_narrative(self):
        text="7.0 (5.5–8.5)\n6.2 Reference outside box.\n6.3 Consider therapy. A\nNarrative.\n"
        accepted,rejected=extract_candidates(text,6,regions(text,["7.0","6.3"]))
        self.assertEqual([m["number"] for m in accepted],["6.3"])
        self.assertEqual(accepted[0]["grade_candidates"],["A"])
        self.assertEqual(text[accepted[0]["char_start"]:accepted[0]["char_end"]],"6.3 Consider therapy. A")
        self.assertEqual([r["reason"] for r in rejected],["foreign_chapter","outside_shaded_region"])

    def test_adjacent_box_continuation_but_not_narrative(self):
        text="14.1 First condition\n\ncontinued. B\nNarrative outside.\n14.2 Second condition\n"
        accepted,_=extract_candidates(text,14,regions(text,["14.1","continued","14.2"]))
        self.assertEqual([m["number"] for m in accepted],["14.1","14.2"])
        self.assertEqual(accepted[0]["grade_candidates"],["B"])
        self.assertNotIn("Narrative",text[accepted[0]["char_start"]:accepted[0]["char_end"]])
        self.assertTrue(accepted[1]["continuation_review"])

    def test_rotated_page_no_recommendations(self):
        text="14.29 Reference A\n"
        accepted,rejected=extract_candidates(text,14,regions(text,["14.29"]),True)
        self.assertEqual(accepted,[])
        self.assertEqual(rejected[0]["reason"],"rotated_content")

    def test_exact_line_alignment_and_table_exclusion(self):
        text="14.1 Example. A\n"
        bbox=[10,10,50,20]
        chars=[{"c":c} for c in text[:-1]]
        rawdict={"blocks":[{"number":1,"lines":[{"bbox":bbox,"dir":(1,0),
                    "spans":[{"chars":chars[:-1],"color":0},{"chars":chars[-1:],"color":0x990000}]}]}]}
        blocks=[{"block_number":1,"char_start":0,"char_end":len(text)}]
        rect=[[0,0,100,100]]
        result=collect_region_lines(text,blocks,rawdict,rect)
        self.assertEqual(result["lines"][0]["red_terminal_grade"],"A")
        self.assertEqual(collect_region_lines(text,blocks,rawdict,rect,rect)["lines"],[])
        self.assertEqual(collect_region_lines("!"+text,blocks,rawdict,rect)["alignment_failures"],1)

    def test_chunk_boundaries_and_no_text_loss(self):
        text="Intro.\n\n14.1 First condition\n\ncontinued. B\nNarrative outside."
        markers,_=extract_candidates(text,14,regions(text,["14.1","continued"]))
        spans=split_with_boundaries(text,markers,10)
        m=markers[0]
        self.assertIn((m["char_start"],m["char_end"]),spans)
        cursor=0
        for a,b in spans:
            self.assertFalse(text[cursor:a].strip())
            cursor=b
        self.assertFalse(text[cursor:].strip())


if __name__=="__main__":
    unittest.main()
