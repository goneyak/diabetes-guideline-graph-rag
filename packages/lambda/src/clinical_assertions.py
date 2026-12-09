"""Clinical assertion candidate schema v2, separate from v1 NER and graph.

A validated record is structurally grounded, not clinically approved.
All concept links and interpretations are review-required.
"""
import hashlib
import json
from clinical_mentions import TYPES as V1_TYPES

VERSION = "clinical-assertion-v2"
TYPES = (*V1_TYPES, "ExaminationAttribute")
MODALITIES = {"RECOMMENDED","REASONABLE","MAY_CONSIDER","DISCOURAGED",
              "CONTRAINDICATED","DESCRIPTIVE"}
PREDICATES = {"DIAGNOSE_WITH","SCREEN_FOR","MONITOR_WITH","TREAT_WITH",
              "ASSESS_WITH","ADD_TREATMENT","USE_TREATMENT","EXAM_ATTRIBUTE"}
CONDITION_ROLES = {"population","setting","prior_treatment","eligibility",
                   "absence","goal","timing","alternative_required","emphasis",
                   "other"}
LINK_KINDS = {"literal","abbreviation","shared_modifier"}
# No automatic equivalence, terminology mapping, logical inference or KG promotion.


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def span(text, phrase, occurrence=None):
    if not phrase:
        raise ValueError("Empty span")
    positions=[]
    start=0
    while (i:=text.find(phrase,start))>=0:
        positions.append(i);start=i+1
    if occurrence is None:
        if len(positions)!=1:
            raise ValueError("Span must be unique: "+repr(phrase))
        occurrence=0
    if type(occurrence) is not int or not 0<=occurrence<len(positions):
        raise ValueError("Missing span: "+repr(phrase))
    i=positions[occurrence]
    return {"start":i,"end":i+len(phrase),"surface":phrase}


def check_span(text,s,outer=None):
    if not isinstance(s,dict) or set(s)!={"start","end","surface"}:
        raise ValueError("Invalid span")
    a,b=s["start"],s["end"]
    if type(a) is not int or type(b) is not int or not 0<=a<b<=len(text) or text[a:b]!=s["surface"] or not s["surface"].strip():
        raise ValueError("Ungrounded span")
    if outer and not outer["start"]<=a<b<=outer["end"]:
        raise ValueError("Span outside assertion evidence")


def nonblank(s):
    return isinstance(s,str) and bool(s.strip())


def validate_record(chunk,record):
    text=chunk["text"]
    if (record["version"]!=VERSION or record["chunk_id"]!=chunk["chunk_id"]
        or record["chunk_sha256"]!=digest(chunk) or record["source"]!=chunk["source"]
        or record["provenance"]!=chunk["provenance"]):
        raise ValueError("Source identity mismatch")
    for k in ("clinical_approval","gold_dataset","graph_promotion_permitted"):
        if record.get(k) is not False:
            raise ValueError("Candidate cannot be promoted")
    if record.get("status")!="SILVER_CANDIDATE":
        raise ValueError("Unexpected review status")
    mentions={}
    mention_keys=set()
    for m in record["mentions"]:
        if m["id"] in mentions or not nonblank(m["id"]) or m["type"] not in TYPES:
            raise ValueError("Invalid mention identity/type")
        check_span(text,m["span"])
        key=(m["type"],m["span"]["start"],m["span"]["end"])
        if key in mention_keys:
            raise ValueError("Duplicate typed span")
        mention_keys.add(key);mentions[m["id"]]=m
        if m.get("review_required") is not True:
            raise ValueError("Mention must remain review-required")
        links=m["concept_links"]
        if not isinstance(links,list):
            raise ValueError("Invalid concept links")
        linked=set()
        for l in links:
            if (l["kind"] not in LINK_KINDS or not nonblank(l["label"])
                or l.get("review_required") is not True or l["label"] in linked):
                raise ValueError("Invalid concept link")
            linked.add(l["label"])
        if len(links)>1 and any(l["kind"]!="shared_modifier" for l in links):
            raise ValueError("Multiple links require explicit shared expression")
    def ref(mid,evidence):
        if mid not in mentions:
            raise ValueError("Unknown mention reference")
        check_span(text,mentions[mid]["span"],evidence)
    def condition(node,evidence):
        if node is None:
            return
        if node["op"]=="LEAF":
            if set(node)!={"op","role","evidence","polarity"} or node["role"] not in CONDITION_ROLES or node["polarity"] not in {"PRESENT","ABSENT","UNSPECIFIED"}:
                raise ValueError("Invalid condition leaf")
            check_span(text,node["evidence"],evidence)
        elif node["op"] in {"AND","OR"}:
            if set(node)!={"op","children","evidence"} or len(node["children"])<2:
                raise ValueError("Invalid condition group")
            check_span(text,node["evidence"],evidence)
            for child in node["children"]:
                if child is None:
                    raise ValueError("Null condition child")
                condition(child,node["evidence"])
        else:
            raise ValueError("Unknown condition operator")
    ids=set(); assertions={}
    rec_numbers={m["number"] for m in chunk["structure"]["recommendation_candidates"]}
    for claim in record["assertions"]:
        aid=claim["id"]
        if not nonblank(aid) or aid in ids or claim["recommendation_id"] not in rec_numbers:
            raise ValueError("Invalid assertion identity")
        ids.add(aid);assertions[aid]=claim
        if claim["predicate"] not in PREDICATES or claim["modality"] not in MODALITIES:
            raise ValueError("Invalid assertion type")
        if claim.get("review_required") is not True:
            raise ValueError("Assertion must remain review-required")
        e=claim["evidence"];check_span(text,e)
        if not claim["objects"] or len(set(claim["objects"]))!=len(claim["objects"]):
            raise ValueError("Missing or duplicate assertion objects")
        for mid in claim["subjects"]+claim["objects"]:
            ref(mid,e)
        condition(claim["condition"],e)
        g=claim["grade"]
        if g is not None:
            if g["value"] not in {"A","B","C","E"} or g["evidence"]["surface"]!=g["value"] or g.get("review_required") is not True:
                raise ValueError("Invalid assertion grade")
            # Grade is a separate source span, possibly terminal/shared.
            # Semantic assignment still requires review, not regex validation.
            check_span(text,g["evidence"])
        if claim.get("subject_operator") not in {"AND","OR","UNSPECIFIED"} or claim.get("object_operator") not in {"AND","OR","AND_OR","UNSPECIFIED"}:
            raise ValueError("Invalid argument operator")
    for edge in record["sequence"]:
        if edge["before"] not in assertions or edge["after"] not in assertions or edge["before"]==edge["after"] or edge["kind"]!="ADD_IF_NEEDED" or edge.get("review_required") is not True:
            raise ValueError("Invalid treatment sequence")
        check_span(text,edge["evidence"])
        if assertions[edge["after"]]["condition"] is None:
            raise ValueError("Conditional addition missing condition")
    for g in record["assertion_groups"]:
        if g["op"] not in {"AND","OR","AND_OR"} or len(set(g["members"]))<2 or len(set(g["members"]))!=len(g["members"]) or not set(g["members"])<=ids or g.get("review_required") is not True:
            raise ValueError("Invalid assertion group")
        check_span(text,g["evidence"])
    # A graph of ordering edges cannot contain cycles.
    successors={i:set() for i in ids}
    for edge in record["sequence"]:
        successors[edge["before"]].add(edge["after"])
    def visit(i,active,done):
        if i in active:
            raise ValueError("Cyclic treatment sequence")
        if i not in done:
            active.add(i)
            for j in successors[i]:
                visit(j,active,done)
            active.remove(i);done.add(i)
    done=set()
    for i in ids:
        visit(i,set(),done)
    return record


def make_record(chunk):
    return {"version":VERSION,"chunk_id":chunk["chunk_id"],"chunk_sha256":digest(chunk),
            "source":chunk["source"],"provenance":chunk["provenance"],
            "status":"SILVER_CANDIDATE","clinical_approval":False,"gold_dataset":False,
            "graph_promotion_permitted":False,"mentions":[],"assertions":[],"sequence":[],"assertion_groups":[]}
