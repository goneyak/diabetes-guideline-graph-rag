"""Seven source-bound ontology design cases, NOT automatic relation extraction.

The user's seven decisions approve modeling principles, not these labels.
All exact anchors are verified against the immutable pilot. Incomplete
coverage is deliberate: examples exercise design requirements only.
"""
import argparse
import json
from pathlib import Path
from clinical_assertions import span,make_record,validate_record
from pilot_review_gate import read,verify_packet

CASES=("2.1a","12.13","16.10","4.19","6.1","12.8","15.15")


def build(chunk,number):
    text=chunk["text"];r=make_record(chunk)
    def s(phrase,occ=None):
        return span(text,phrase,occ)
    def m(id,kind,phrase,links=(),occ=None):
        r["mentions"].append({"id":id,"type":kind,"span":s(phrase,occ),
            "concept_links":[{"label":label,"kind":how,"review_required":True} for label,how in links],
            "review_required":True})
        return id
    def leaf(role,phrase,polarity="UNSPECIFIED"):
        return {"op":"LEAF","role":role,"evidence":s(phrase),"polarity":polarity}
    def group(op,phrase,*children):
        return {"op":op,"evidence":s(phrase),"children":list(children)}
    def grade(value,occ=None):
        return {"value":value,"evidence":s(value,occ),"review_required":True}
    def claim(id,predicate,modality,subjects,objects,evidence,g,condition=None,so="UNSPECIFIED",oo="UNSPECIFIED"):
        r["assertions"].append({"id":id,"recommendation_id":number,"predicate":predicate,
            "modality":modality,"subjects":subjects,"objects":objects,"subject_operator":so,
            "object_operator":oo,"evidence":evidence,"condition":condition,"grade":g,
            "review_required":True})
    # Keep grades anchored to an actual standalone source letter, not arbitrary
    # occurrences inside a word. The helper resolves the absolute source index.
    def grade_at(value,anchor,offset):
        a=s(anchor)
        start=a["start"]+offset
        if text[start:start+1]!=value or (start and not text[start-1].isspace()) or (start+1<len(text) and not text[start+1].isspace()):
            raise ValueError("Expected standalone evidence grade")
        return {"value":value,"evidence":{"start":start,"end":start+1,"surface":value},"review_required":True}
    terminal=grade_at(text[-1],text[-3:],2)
    whole=s(text)
    if number=="2.1a":
        m("ogtt","ExaminationMethod","oral glucose tolerance test (OGTT)")
        m("load","ExaminationAttribute","75-g")
        m("pg","ExaminationIndicator","2-h plasma glucose (2-h PG)")
        m("time","TimeAttribute","2-h",occ=0)
        claim("test_load","EXAM_ATTRIBUTE","DESCRIPTIVE",["ogtt"],["load"],whole,terminal)
    elif number=="12.13":
        m("edema","Disease","diabetic macu-\nlar edema")
        m("laser","Procedure","Macular focal/grid photocoagu-\nlation")
        m("steroid","Treatment","intravitreal injections of cor-\nticosteroid")
        m("anti_vegf","Treatment","anti-VEGF\ntherapy")
        conditions=group("OR","persistent diabetic macu-\nlar edema despite previous anti-VEGF\ntherapy or eyes that are not candi-\ndates for this ﬁrst-line approach",
            leaf("prior_treatment","persistent diabetic macu-\nlar edema despite previous anti-VEGF\ntherapy","PRESENT"),
            leaf("eligibility","not candi-\ndates for this ﬁrst-line approach","ABSENT"))
        claim("treat","TREAT_WITH","REASONABLE",["edema"],["laser","steroid"],whole,terminal,conditions,oo="UNSPECIFIED")
    elif number=="16.10":
        m("insulin","Treatment","correction or supplemental in-\nsulin")
        m("basal","Medication","basal insulin")
        conditions=group("AND","For most individuals, sole use\nof a correction or supplemental in-\nsulin without basal insulin (formerly\nreferred to as a sliding scale) in the\ninpatient setting",
            leaf("population","For most individuals"),leaf("absence","without basal insulin","ABSENT"),
            leaf("setting","inpatient setting"))
        claim("discouraged","USE_TREATMENT","DISCOURAGED",[],["insulin"],whole,terminal,conditions)
    elif number=="4.19":
        m("ed","Disease","ED",[("erectile dysfunction","abbreviation")])
        m("neuropathy","Disease","peripheral or\nautonomic neuropathy",
            [("peripheral neuropathy","shared_modifier"),("autonomic neuropathy","shared_modifier")])
        m("population","PatientPopulation","men with diabetes or predia-\nbetes")
        claim("screen","SCREEN_FOR","RECOMMENDED",["population"],["ed"],whole,terminal,
              leaf("emphasis","particularly in\nthose with high cardiovascular risk,\nretinopathy, cardiovascular disease,\nchronic kidney disease, peripheral or\nautonomic neuropathy, longer dura-\ntion of diabetes, depression, and hy-\npogonadism, and in those who are\nnot meeting glycemic goals"))
    elif number=="6.1":
        m("a1c","ExaminationIndicator","A1C",occ=0)
        m("cgm","ExaminationMethod","continuous glucose monitoring\n(CGM)")
        m("fructosamine","ExaminationIndicator","Fructosamine")
        m("cgm_alt","ExaminationMethod","CGM",occ=1)
        a=grade_at("A","A1C A and/or",4)
        b=grade_at("B","\nB Fructosamine",1)
        claim("a1c","ASSESS_WITH","RECOMMENDED",[],["a1c"],s("Assess glycemic status by A1C A"),a)
        claim("cgm","ASSESS_WITH","RECOMMENDED",[],["cgm"],s("and/or continuous glucose monitoring\n(CGM) metrics such as time in range, time above range, and time below range.\nB"),b)
        claim("alternative","MONITOR_WITH","MAY_CONSIDER",[],["fructosamine","cgm_alt"],s("Fructosamine or CGM can be used for glycemic monitoring when an alterna-\ntive to A1C is required. B"),terminal,
              leaf("alternative_required","when an alterna-\ntive to A1C is required"),oo="OR")
        # Preserve relationship between separate graded clauses, not a
        # claim that both A1C and CGM are mandatory.
        r["assertion_groups"].append({"op":"AND_OR","members":["a1c","cgm"],"evidence":s("and/or"),"review_required":True})
    elif number=="12.8":
        m("disease","Disease","type 1\nor type 2 diabetes",
            [("type 1 diabetes","shared_modifier"),("type 2 diabetes","shared_modifier")])
        m("exam","ExaminationMethod","eye exam")
        claim("exam","MONITOR_WITH","RECOMMENDED",["disease"],["exam"],whole,terminal,
              group("AND","before pregnancy as well as\n\nin the ﬁrst trimester",
                    leaf("timing","before pregnancy"),leaf("timing","in the ﬁrst trimester")))
    elif number=="15.15":
        m("gdm","Disease","GDM",[("gestational diabetes mellitus","abbreviation")])
        m("lifestyle","Treatment","Lifestyle behavior change")
        m("insulin","Medication","In-\nsulin")
        claim("lifestyle","USE_TREATMENT","RECOMMENDED",["gdm"],["lifestyle"],whole,terminal)
        claim("insulin","ADD_TREATMENT","RECOMMENDED",["gdm"],["insulin"],whole,terminal,
              leaf("goal","if needed to\nachieve glycemic goals"))
        r["sequence"].append({"before":"lifestyle","after":"insulin","kind":"ADD_IF_NEEDED",
                              "evidence":s("In-\nsulin should be added if needed to\nachieve glycemic goals"),
                              "review_required":True})
    else:
        raise ValueError("Unknown case")
    return validate_record(chunk,r)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    packet=read(a.packet)
    verify_packet(packet,read(a.baseline/"manifest.json"),a.baseline,a.input)
    selected={}
    for entry in packet["entries"]:
        c=entry["chunk"]
        for rec in c["structure"]["recommendation_candidates"]:
            n=rec["number"]
            if n in CASES:
                if n in selected:
                    raise ValueError("Duplicate focused case")
                selected[n]=c
    if set(selected)!=set(CASES):
        raise ValueError("Missing focused cases")
    records=[build(selected[n],n) for n in CASES]
    result={"version":"seven-ontology-design-cases-v1","clinical_approval":False,
            "gold_dataset":False,"graph_promotion_permitted":False,"records":records}
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print("ONTOLOGY_CASES",json.dumps({"cases":len(records),
        "mentions":sum(len(r["mentions"]) for r in records),
        "assertions":sum(len(r["assertions"]) for r in records),
        "sequence_edges":sum(len(r["sequence"]) for r in records),
        "approved":0,"grade_6_1":[x["grade"]["value"] for x in records[4]["assertions"]]}))

if __name__=="__main__":
    main()
