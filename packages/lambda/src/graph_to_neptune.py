#!/usr/bin/env python3
"""Generate a reviewable, creation-only Gremlin script from a legacy flat graph.

This is not a CSV bulk-load file or a schema-v2 adapter. It does not connect
to Neptune. Historical edges are preserved, not clinically validated.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def load_graph_data(input_file):
    with open(input_file, encoding="utf-8") as f:
        return json.load(f)


def literal(value):
    """Encode scalar values for a single-line Gremlin string literal."""
    if isinstance(value, str):
        # JSON escaping handles backslashes, controls and Unicode; use single
        # quotes to avoid Groovy dollar interpolation.
        return "'" + json.dumps(value, ensure_ascii=True)[1:-1].replace("'", "\\'") + "'"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        if not -(2**63) <= value < 2**63:
            raise ValueError("Integer property exceeds signed 64-bit range")
        return str(value) + ("L" if not -(2**31) <= value < 2**31 else "")
    if type(value) is float and math.isfinite(value):
        return repr(value)
    raise ValueError("Unsupported or nonfinite Gremlin property")


def property_pairs(record, excluded):
    for key, value in sorted(record.items()):
        if key in excluded:
            continue
        if not nonempty(key):
            raise ValueError("Invalid property name")
        # Preserve the existing legacy convention: structured properties are
        # JSON strings, and absent/null values are not written as properties.
        if value is None:
            continue
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True,
                               allow_nan=False, separators=(",", ":"))
        yield literal(key), literal(value)


def edge_identity(edge):
    payload = {k: v for k, v in edge.items() if k != "id" and v is not None}
    return "legacy-export-edge-" + hashlib.sha256(json.dumps(
        payload, sort_keys=True, ensure_ascii=False, allow_nan=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()


def build_queries(graph_data):
    if not isinstance(graph_data, dict):
        raise ValueError("Expected graph object")
    version = graph_data.get("schema_version", 1)
    if type(version) is not int or version != 1:
        raise ValueError("Schema v2 or unknown Neptune export is not supported; use local JSON")
    nodes, edges = graph_data.get("nodes"), graph_data.get("edges")
    if not isinstance(nodes, list) or not nodes or not isinstance(edges, list):
        raise ValueError("Expected nonempty nodes and an edges list")
    node_ids, edge_ids, queries = set(), set(), []
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("Invalid node")
        nid, kind = node.get("id"), node.get("type")
        if not nonempty(nid) or not nonempty(kind) or nid in node_ids:
            raise ValueError("Invalid or duplicate node ID/type")
        node_ids.add(nid)
        query = f"g.addV({literal(kind)}).property(T.id,{literal(nid)})"
        for key, value in property_pairs(node, {"id", "type"}):
            query += f".property(single,{key},{value})"
        queries.append(query + ".iterate()")

    for edge in edges:
        if not isinstance(edge, dict):
            raise ValueError("Invalid edge")
        source, target, kind = (edge.get(k) for k in ("source", "target", "type"))
        if (not all(nonempty(v) for v in (source, target, kind))
                or source not in node_ids or target not in node_ids):
            raise ValueError("Invalid edge or missing endpoint")
        eid = edge["id"] if "id" in edge else edge_identity(edge)
        if not nonempty(eid) or eid in edge_ids:
            raise ValueError("Invalid or duplicate edge ID")
        edge_ids.add(eid)
        query = (f"g.V({literal(source)}).addE({literal(kind)})"
                 f".to(__.V({literal(target)})).property(T.id,{literal(eid)})")
        for key, value in property_pairs(edge, {"id", "source", "target", "type"}):
            query += f".property({key},{value})"
        queries.append(query + ".iterate()")
    return queries


def generate_gremlin_queries(graph_data, output_file):
    """Preflight the whole input; do not overwrite a historical artifact."""
    queries = build_queries(graph_data)
    with open(output_file, "x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(queries) + "\n")
    return len(queries)


def main():
    default_input = Path(__file__).resolve().parent.parent / "examples" / "unified_diabetes_graph.json"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(default_input))
    parser.add_argument("--output", required=True, help="New Gremlin text file; must not exist")
    args = parser.parse_args()
    try:
        count = generate_gremlin_queries(load_graph_data(args.input), args.output)
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        parser.exit(1, f"Export failed: {type(exc).__name__}\n")
    print(f"Generated {count} creation-only queries in {args.output}")
    print("Review offline. Not a bulk-loader CSV; do not replay against an existing graph.")


if __name__ == "__main__":
    main()
