"""Test the converted rules against sample events in a real Elasticsearch.

For every rule folder that has a "tests" folder:
  1. load the sample events into an empty index
  2. run the converted ES|QL query
  3. compare the hits with the file names:
       match-*.json      the rule must find this event
       no-match-*.json   the rule must stay quiet

Exit code 0 = everything as expected, 1 = something is wrong.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ES = os.environ.get("ES_URL", "http://localhost:9200")
INDEX = "logs-sigmatest"

# Store text exactly as it is (keyword), like Elastic does for Windows events.
MAPPING = {"mappings": {"dynamic_templates": [
    {"text": {"match_mapping_type": "string", "mapping": {"type": "keyword"}}}
]}}


def call(method, path, body=None):
    """Send one request to Elasticsearch and return the answer."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        ES + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"{method} {path}: {error.read().decode()[:500]}") from error


def wait_for_elasticsearch(seconds=90):
    for _ in range(seconds):
        try:
            return call("GET", "/")
        except (OSError, RuntimeError):
            time.sleep(1)
    sys.exit(f"Elasticsearch did not answer at {ES}")


def find_hits(query, samples):
    """Load the samples into an empty index and return the names that were found."""
    call("DELETE", f"/{INDEX}?ignore_unavailable=true")
    call("PUT", f"/{INDEX}", MAPPING)
    for sample in samples:
        event = json.loads(sample.read_text(encoding="utf-8"))
        call("PUT", f"/{INDEX}/_doc/{sample.stem}?refresh=true", event)
    result = call("POST", "/_query", {"query": query})
    id_column = [column["name"] for column in result["columns"]].index("_id")
    return {row[id_column] for row in result["values"]}


def main():
    lines = Path("build/rules.ndjson").read_text(encoding="utf-8").splitlines()
    queries = {rule["rule_id"]: rule["query"] for rule in map(json.loads, filter(None, lines))}
    wait_for_elasticsearch()
    tested = failed = 0

    for rule_file in sorted(Path("detections").rglob("*.yml")):
        samples = sorted((rule_file.parent / "tests").glob("*.json"))
        print(f"\n{rule_file.name}")
        if not samples:
            print("  WARNING  no test samples")
            continue

        rule = yaml.safe_load(rule_file.read_text(encoding="utf-8"))
        hits = find_hits(queries[rule["id"]], samples)
        for sample in samples:
            if not sample.name.startswith(("match-", "no-match-")):
                sys.exit(f"{sample}: name must start with match- or no-match-")
            expected = sample.name.startswith("match-")
            found = sample.stem in hits
            tested += 1
            failed += found != expected
            print(f"  {'ok  ' if found == expected else 'FAIL'}  {sample.name}: "
                  f"{'found' if found else 'not found'}")

    print(f"\n{tested} samples tested, {failed} failed")
    sys.exit(1 if failed or not tested else 0)


if __name__ == "__main__":
    main()
