import csv
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pilot_review_gate import approved_ids,read_decisions,release,IMMUTABLE_FIELDS,EDITABLE_FIELDS

# Synthetic fixtures only: never modify the actual review packet or create fake approvals.
def decision(status="ACCEPT",quality="PASS"):
    return {"text_integrity":quality,"semantic_completeness":quality,
            "clinical_fidelity":quality,"decision":status,
            "reviewer":"synthetic-test","notes":"synthetic fixture"}

class PilotReviewTests(unittest.TestCase):
    def test_pending_blocked(self):
        with self.assertRaisesRegex(ValueError,"Pending decision"):
            approved_ids({"a":decision("PENDING","PENDING")})

    def test_failed_accept_blocked(self):
        with self.assertRaisesRegex(ValueError,"Cannot accept"):
            approved_ids({"a":decision("ACCEPT","UNCERTAIN")})

    def test_missing_reviewer_blocked(self):
        d=decision();d["reviewer"]=""
        with self.assertRaisesRegex(ValueError,"Reviewer"):
            approved_ids({"a":d})

    def test_rejected_not_released(self):
        packet={"entries":[{"chunk":{"chunk_id":"a"}},{"chunk":{"chunk_id":"b"}}]}
        r=release(packet,{"a":decision(),"b":decision("REJECT","FAIL")},"test-hash")
        self.assertEqual(r["chunks"],[{"chunk_id":"a"}])
        self.assertFalse(r["clinical_approval"])
        self.assertFalse(r["production_use_permitted"])

    def test_all_rejected_blocked(self):
        with self.assertRaisesRegex(ValueError,"No accepted"):
            approved_ids({"a":decision("REJECT","FAIL")})

    def test_csv_integrity_and_completeness(self):
        a={k:k for k in IMMUTABLE_FIELDS};a["chunk_id"]="a"
        b={**a,"chunk_id":"b"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"review.csv"
            def write(rows):
                with p.open("w",encoding="utf-8-sig",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=IMMUTABLE_FIELDS+EDITABLE_FIELDS)
                    w.writeheader();w.writerows([{**r,**decision()} for r in rows])
            write([a,b]);self.assertEqual(set(read_decisions(p,{"a":a,"b":b})),{"a","b"})
            write([a]);self.assertRaisesRegex(ValueError,"Missing review rows",read_decisions,p,{"a":a,"b":b})
            write([a,a]);self.assertRaisesRegex(ValueError,"duplicate",read_decisions,p,{"a":a})
            write([{**a,"text":"modified"}]);self.assertRaisesRegex(ValueError,"evidence changed",read_decisions,p,{"a":a})

if __name__=="__main__":
    unittest.main()
