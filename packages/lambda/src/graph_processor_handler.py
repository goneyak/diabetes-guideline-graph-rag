"""Legacy S3-to-Neptune loader. Schema v2 remains deliberately blocked.

Validate a complete input before starting writes. Stable element IDs make
sequential retries of the same legacy input repeatable, not transactional.
"""
import csv
import hashlib
import io
import json
import logging
import math
import os
from urllib.parse import unquote_plus

import boto3
from gremlin_python.driver.driver_remote_connection import DriverRemoteConnection
from gremlin_python.process.anonymous_traversal import traversal
from gremlin_python.process.graph_traversal import __
from gremlin_python.process.traversal import T, Cardinality

logger = logging.getLogger()
logger.setLevel(logging.INFO)
s3_client = None


def get_s3_client():
    global s3_client
    if s3_client is None:
        s3_client = boto3.client("s3")
    return s3_client


def handler(event, context):
    """Raise on failure so asynchronous S3-triggered Lambda retry can occur."""
    records = event.get("Records")
    if not isinstance(records, list) or not records:
        raise ValueError("No Records found in event")
    processed = 0
    for record in records:
        if record.get("eventSource") != "aws:s3":
            continue
        bucket = record["s3"]["bucket"]["name"]
        obj = record["s3"]["object"]
        key = unquote_plus(obj["key"])
        request = {"Bucket": bucket, "Key": key}
        if obj.get("versionId"):
            request["VersionId"] = obj["versionId"]
        response = get_s3_client().get_object(**request)
        content = response["Body"].read().decode("utf-8")
        nodes, edges = parse_graph_data(content, key)
        insert_into_neptune(nodes, edges)
        processed += 1
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"message": f"Successfully processed {processed} records",
                                "requestId": getattr(context, "aws_request_id", None)})}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def properties(value):
    if not isinstance(value, dict):
        raise ValueError("Properties must be an object")
    for key, val in value.items():
        if not nonempty(key) or key in {"id", "label"}:
            raise ValueError("Invalid or reserved property name")
        if type(val) not in {str, bool, int, float} or (type(val) is float and not math.isfinite(val)):
            raise ValueError("Legacy loader supports finite scalar properties only")
        if type(val) is int and not -(2**63) <= val < 2**63:
            raise ValueError("Integer property exceeds signed 64-bit range")
    return dict(value)


def edge_identity(edge):
    # A deterministic identity only for legacy records lacking a supplied ID.
    payload = {k: edge[k] for k in ("source", "target", "label", "properties")}
    return "legacy-edge-" + hashlib.sha256(json.dumps(
        payload, sort_keys=True, ensure_ascii=False, allow_nan=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()


def validate_graph(nodes, edges):
    if not isinstance(nodes, list) or not isinstance(edges, list) or not nodes:
        raise ValueError("Expected nonempty nodes and an edges list")
    node_ids = set()
    checked_nodes = []
    checked_edges = []
    edge_ids = set()
    for node in nodes:
        if not isinstance(node, dict) or not set(node) <= {"id", "label", "properties"}:
            raise ValueError("Expected legacy label/properties node")
        nid, label = node.get("id"), node.get("label")
        if not nonempty(nid) or not nonempty(label) or nid in node_ids:
            raise ValueError("Invalid or duplicate node ID/label")
        node_ids.add(nid)
        checked_nodes.append({"id": nid, "label": label,
                              "properties": properties(node.get("properties", {}))})
    for edge in edges:
        if not isinstance(edge, dict) or not set(edge) <= {"id", "source", "target", "label", "properties"}:
            raise ValueError("Expected legacy label/properties edge")
        source, target, label = edge.get("source"), edge.get("target"), edge.get("label")
        if not all(nonempty(v) for v in (source, target, label)) or source not in node_ids or target not in node_ids:
            raise ValueError("Invalid edge or missing endpoint")
        record = {"source": source, "target": target, "label": label,
                  "properties": properties(edge.get("properties", {}))}
        eid = edge.get("id") if "id" in edge else edge_identity(record)
        if not nonempty(eid) or eid in edge_ids:
            raise ValueError("Invalid or duplicate edge ID")
        edge_ids.add(eid)
        checked_edges.append({"id": eid, **record})
    return checked_nodes, checked_edges


def parse_graph_data(file_content, file_name):
    suffix = os.path.splitext(file_name)[1].lower()
    if suffix == ".csv":
        return parse_csv_graph(file_content)
    if suffix == ".json":
        return parse_json_graph(file_content)
    raise ValueError("Unsupported graph file extension")


def parse_csv_graph(file_content):
    """Parse the existing two-section CSV format; blank rows are separators."""
    rows = list(csv.reader(io.StringIO(file_content), strict=True))
    nodes, edges = [], []
    header = None
    edge_section = False
    for row in rows:
        if not row or all(not field.strip() for field in row):
            # Only a subsequent explicit edge header starts the edge section.
            continue
        if header is None:
            if row[:2] != ["id", "label"]:
                raise ValueError("Invalid node CSV header")
            header = row
            if len(set(header)) != len(header):
                raise ValueError("Duplicate CSV header")
            continue
        if row[:3] == ["source", "target", "label"] and not edge_section:
            header = row
            edge_section = True
            if len(set(header)) != len(header):
                raise ValueError("Duplicate CSV header")
            continue
        if len(row) != len(header):
            raise ValueError("Malformed CSV row")
        fields = dict(zip(header, row))
        if edge_section:
            record = {k: fields.pop(k) for k in ("source", "target", "label")}
            if "id" in fields:
                record["id"] = fields.pop("id")
            record["properties"] = {k: v for k, v in fields.items() if v != ""}
            edges.append(record)
        else:
            record = {k: fields.pop(k) for k in ("id", "label")}
            record["properties"] = {k: v for k, v in fields.items() if v != ""}
            nodes.append(record)
    return validate_graph(nodes, edges)


def parse_json_graph(file_content):
    data = json.loads(file_content)
    if not isinstance(data, dict):
        raise ValueError("Expected graph object")
    if data.get("schema_version", 1) != 1:
        raise ValueError("Schema v2 Neptune loading is not supported; use local JSON")
    return validate_graph(data.get("nodes"), data.get("edges"))


def write_graph(g, nodes, edges):
    """Write legacy elements using native T.id; existing IDs cannot change type/endpoints."""
    for node in nodes:
        nid = node["id"]
        if g.V(nid).hasNext():
            if g.V(nid).label().next() != node["label"]:
                raise ValueError("Existing vertex label conflicts with input")
            vertex = g.V(nid)
        else:
            vertex = g.addV(node["label"]).property(T.id, nid)
        for key, value in node["properties"].items():
            vertex = vertex.property(Cardinality.single, key, value)
        vertex.iterate()

    for edge in edges:
        eid = edge["id"]
        if g.E(eid).hasNext():
            if (g.E(eid).label().next() != edge["label"]
                    or g.E(eid).outV().id().next() != edge["source"]
                    or g.E(eid).inV().id().next() != edge["target"]):
                raise ValueError("Existing edge identity conflicts with input")
            element = g.E(eid)
        else:
            element = (g.V(edge["source"]).addE(edge["label"])
                       .to(__.V(edge["target"])).property(T.id, eid))
        for key, value in edge["properties"].items():
            element = element.property(key, value)
        element.iterate()


def insert_into_neptune(nodes, edges):
    nodes, edges = validate_graph(nodes, edges)
    endpoint = os.environ.get("NEPTUNE_ENDPOINT")
    port = os.environ.get("NEPTUNE_PORT", "8182")
    if not endpoint:
        raise ValueError("NEPTUNE_ENDPOINT is not configured")
    connection = DriverRemoteConnection(f"wss://{endpoint}:{port}/gremlin", "g")
    try:
        write_graph(traversal().withRemote(connection), nodes, edges)
        logger.info("Processed %d nodes and %d edges", len(nodes), len(edges))
    finally:
        connection.close()
