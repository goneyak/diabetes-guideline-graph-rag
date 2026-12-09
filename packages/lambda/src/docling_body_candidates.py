"""Docling prose-only candidate dataset, grounded to native source offsets.

Experimental output, not approved clinical evidence. V8 layout is retained
as a conservative reference boundary and source verification baseline.
"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

VERSION="docling-prose-v1"

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def compact_with_offsets(text):
    chars=[]; offsets=[]
    for i,c in enumerate(text):
        if not c.isspace():
            chars.append(c); offsets.append(i)
    return "".join(chars),offsets

def match_exact(needle,haystack,offsets):
    key,_=compact_with_offsets(needle)
    if not key:
        return None,"empty"
    pos=haystack.find(key)
    if pos<0:
        return None,"not_source_aligned"
    if haystack.find(key,pos+1)>=0:
        return None,"ambiguous_source_span"
    return (offsets[pos],offsets[pos+len(key)-1]+1),None

def reading_refs(data):
    """Traverse the actual Docling body tree, avoiding duplicate references."""
    seen=set()
    def visit(ref):
        if ref in seen:
            raise ValueError("Duplicate or cyclic Docling item: "+ref)
        seen.add(ref)
        if ref=="#/body":
            item=data["body"]
        else:
            _,collection,index=ref.split("/")
            item=data[collection][int(index)]
            if item["self_ref"]!=ref:
                raise ValueError("Mismatched Docling reference")
        if ref.startswith("#/texts/"):
            yield item
        for child in item.get("children",[]):
            yield from visit(child["$ref"])
    yield from visit("#/body")

def build_candidates(source,document_hash,data,pages,audit):
    accepted=[]; rejected=[]; occupied={}
    source_pages={i+1:(p,a) for i,(p,a) in enumerate(zip(pages,audit))}
    indexes={n:compact_with_offsets(p["text"][:a["body_characters"]])
             for n,(p,a) in source_pages.items()}
    for item in reading_refs(data):
        ref=item["self_ref"]; label=item["label"]; prov=item.get("prov",[])
        page_numbers={p["page_no"] for p in prov}
        reason=None; n=next(iter(page_numbers)) if len(page_numbers)==1 else None
        if label not in ("text","paragraph","list_item"):
            reason="non_prose_label"
        elif item.get("content_layer")!="body":
            reason="non_body_layer"
        elif n not in source_pages:
            reason="unknown_or_multiple_pages"
        elif not source_pages[n][1]["body_characters"]:
            reason="bibliography_page"
        else:
            page,pa=source_pages[n]
            flags=page.get("review_flags",[])
            if page.get("tables") or any("table_" in f or f=="rotated_content_unresolved" for f in flags):
                reason="complex_page_deferred"
            elif "$" in item.get("orig",item.get("text","")):
                reason="ambiguous_glyph"
            else:
                # orig preserves enumerated list markers removed from text.
                needle=item.get("orig") or item.get("text","")
                span,reason=match_exact(needle,*indexes[n])
                if not reason:
                    start,end=span
                    raw=page["text"][start:end]
                    if len(raw.strip())<50:
                        reason="short_fragment"
                    elif "$" in raw:
                        reason="ambiguous_glyph"
                    else:
                        markers=[m for m in pa["recommendation_candidates"]
                                 if m["char_start"]<end and m["char_end"]>start]
                        if markers and (len(markers)!=1 or
                                markers[0]["char_start"]<start or markers[0]["char_end"]>end
                                or not markers[0].get("grade_candidates")):
                            reason="partial_or_merged_recommendation"
                        elif any(start<b and end>a for a,b in occupied.get(n,[])):
                            reason="overlapping_source_span"
                        else:
                            occupied.setdefault(n,[]).append(span)
                            ident=sha(json.dumps([VERSION,source,document_hash,n,start,end,sha(raw)]))
                            accepted.append({"chunk_id":"docling_"+ident,
                                "source":source,"text":raw,
                                "provenance":{"document_sha256":document_hash,"page":n,
                                    "char_start":start,"char_end":end,"offset_basis":"extracted_page_text",
                                    "extractor":"docling_native_exact_whitespace_match",
                                    "pipeline_version":VERSION,"oversized":len(raw)>5000,
                                    "docling_ref":ref,"docling_prov":prov},
                                "structure":{"docling_label":label,
                                    "recommendation_candidates":markers,
                                    "review_flags":["experimental_prose_candidate_review"],
                                    "review_required":True}})
        if reason:
            rejected.append({"ref":ref,"page":n,"label":label,"reason":reason,
                             "characters":len(item.get("orig") or item.get("text",""))})
    return accepted,rejected

def verify_candidates(chunks,source,document_hash,pages,audit):
    used=set(); spans={}
    for c in chunks:
        p=c["provenance"]; n=p["page"]; a,b=p["char_start"],p["char_end"]
        if c["source"]!=source or p["document_sha256"]!=document_hash or not 1<=n<=len(pages):
            raise ValueError("Source mismatch")
        if not 0<=a<b<=audit[n-1]["body_characters"] or pages[n-1]["text"][a:b]!=c["text"]:
            raise ValueError("Invalid candidate source span")
        if c["chunk_id"] in used or any(a<d and b>e for e,d in spans.get(n,[])):
            raise ValueError("Duplicate candidate")
        if "$" in c["text"] or c["structure"]["review_required"] is not True:
            raise ValueError("Unsafe candidate")
        used.add(c["chunk_id"]); spans.setdefault(n,[]).append((a,b))
    return sum(len(c["text"]) for c in chunks)
