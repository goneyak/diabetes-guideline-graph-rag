#!/usr/bin/env python3
"""Direct execution of explicitly reviewed, creation-only Gremlin scripts.

Not a validator, bulk loader, or retry-safe migration. A failed submission
may already have committed; stop immediately and reconcile before continuing.
No network or credential lookup on import.
"""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from gremlin_python.driver import client


def load_queries(file_path):
    with open(file_path, encoding="utf-8") as f:
        queries = [line.strip() for line in f if line.strip()]
    if not queries:
        raise ValueError("Empty query file")
    return queries


def connect_to_neptune(endpoint):
    parsed = urlsplit(endpoint)
    if (parsed.scheme != "wss" or not parsed.hostname
            or parsed.username or parsed.password or parsed.query
            or parsed.fragment or parsed.path != "/gremlin"):
        raise ValueError("Expected a wss Neptune endpoint ending in /gremlin")
    session = boto3.Session()
    credentials = session.get_credentials()
    if credentials is None or not session.region_name:
        raise ValueError("AWS credentials and region are required")
    request = AWSRequest(method="GET", url=endpoint, data=None)
    SigV4Auth(credentials.get_frozen_credentials(), "neptune-db",
              session.region_name).add_auth(request)
    return client.Client(endpoint, "g", headers=dict(request.headers.items()))


def execute_queries(neptune_client, queries):
    """Submit each statement once; return confirmed successes and failures."""
    if not queries:
        raise ValueError("No queries to execute")
    successful = 0
    for query in queries:
        try:
            neptune_client.submit(query).all().result()
        except Exception as exc:
            # An error does not prove the server rolled back the request.
            # Never log source text, credentials, or raw remote errors.
            print(f"Statement {successful + 1} failed or has unknown commit status: "
                  f"{type(exc).__name__}; stopped without retry")
            return successful, 1
        successful += 1
    return successful, 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--execute-reviewed-script", action="store_true",
                        help="Confirm offline review and a fresh, isolated target")
    args = parser.parse_args(argv)
    if not args.execute_reviewed_script:
        parser.error("Execution requires --execute-reviewed-script; inspect the script first")
    connection = None
    try:
        queries = load_queries(args.input)
        connection = connect_to_neptune(args.endpoint)
        successful, failed = execute_queries(connection, queries)
        skipped = len(queries) - successful - failed
        print(f"Confirmed: {successful}; failed/unknown: {failed}; not submitted: {skipped}")
        if failed or skipped:
            print("Reconcile target state before further submissions; do not replay blindly.")
            return 1
        return 0
    except (Exception, KeyboardInterrupt) as exc:
        print(f"Execution stopped: {type(exc).__name__}; reconcile before retrying")
        return 1
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
