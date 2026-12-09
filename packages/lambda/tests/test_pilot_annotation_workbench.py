import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pilot_annotation_workbench import build_html
from pilot_review_gate import IMMUTABLE_FIELDS, EDITABLE_FIELDS

class WorkbenchTests(unittest.TestCase):
    def test_safe_exact_payload(self):
        r={k:"" for k in IMMUTABLE_FIELDS}
        r.update(chunk_id="a",source="test.pdf",page="1",text="≥ 7.0% </script> 😀")
        d={k:"PENDING" for k in EDITABLE_FIELDS}
        html=build_html("__PAYLOAD__",{"entries":[]},{"a":r},{"a":d},{"test.pdf:1":"data:image/jpeg;base64,AA"})
        self.assertNotIn("</script>",html)
        p=json.loads(html)
        self.assertEqual(p["rows"][0]["text"],r["text"])
        self.assertEqual(p["csvFields"],list(IMMUTABLE_FIELDS+EDITABLE_FIELDS))

    def test_missing_image_and_carriage_return(self):
        r={"source":"test.pdf","page":"1","text":"ok"}
        with self.assertRaisesRegex(ValueError,"page image"):
            build_html("__PAYLOAD__",{},{"a":r},{"a":{}},{})
        r["text"]="bad\r\nline"
        with self.assertRaisesRegex(ValueError,"line-ending"):
            build_html("__PAYLOAD__",{},{"a":r},{"a":{}},{"test.pdf:1":"x"})

if __name__=="__main__":
    unittest.main()
