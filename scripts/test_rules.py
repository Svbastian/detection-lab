"""Test the converted rules against sample events in a real Elasticsearch.

Every sample file is tested on its own:
  1. load its events into an empty index
  2. run the converted ES|QL query
  3. compare the result with the file name:
       match-*.json      the rule must find something
       no-match-*.json   the rule must stay quiet

A sample file holds one event, or a list of events for rules that count.

Where the samples of a rule are:
  tests/<name of the rule file>/   if a folder has several rules
  tests/                           if it has only one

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
# The time must be a real date, because counting rules group events by time.
MAPPING = {"mappings": {
    "properties": {"@timestamp": {"type": "date"}},
    "dynamic_templates": [
        {"text": {"match_mapping_type": "string", "mapping": {"type": "keyword"}}}
    ],
}}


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


def find_samples(rule_file):
    """Return the sample files that belong to this rule."""
    tests = rule_file.parent / "tests"
    own = tests / rule_file.stem
    if own.is_dir():
        return sorted(own.glob("*.json"))
    if len(list(rule_file.parent.glob("*.yml"))) > 1:
        return []  # several rules: do not guess which samples belong to this one
    return sorted(tests.glob("*.json"))


def rule_finds(query, sample):
    """Load one sample file into an empty index. True if the query returns anything."""
    events = json.loads(sample.read_text(encoding="utf-8"))
    if isinstance(events, dict):
        events = [events]
    if not events:
        sys.exit(f"{sample}: contains no events")
    call("DELETE", f"/{INDEX}?ignore_unavailable=true")
    call("PUT", f"/{INDEX}", MAPPING)
    for event in events:
        call("POST", f"/{INDEX}/_doc", event)
    call("POST", f"/{INDEX}/_refresh")
    return bool(call("POST", "/_query", {"query": query})["values"])


def main():
    lines = Path("build/rules.ndjson").read_text(encoding="utf-8").splitlines()
    queries = {rule["rule_id"]: rule["query"] for rule in map(json.loads, filter(None, lines))}
    wait_for_elasticsearch()
    tested = failed = 0

    for rule_file in sorted(Path("detections").rglob("*.yml")):
        samples = find_samples(rule_file)
        print(f"\n{rule_file.name}")
        if not samples:
            print("  WARNING  no test samples")
            continue

        rule = yaml.safe_load(rule_file.read_text(encoding="utf-8"))
        if rule["id"] not in queries:
            sys.exit(f"{rule_file.name}: missing in rules.ndjson. "
                     "If a counting rule uses it, that rule needs 'generate: true'.")
        for sample in samples:
            if not sample.name.startswith(("match-", "no-match-")):
                sys.exit(f"{sample}: name must start with match- or no-match-")
            expected = sample.name.startswith("match-")
            found = rule_finds(queries[rule["id"]], sample)
            tested += 1
            failed += found != expected
            print(f"  {'ok  ' if found == expected else 'FAIL'}  {sample.name}: "
                  f"{'found' if found else 'not found'}")

    print(f"\n{tested} samples tested, {failed} failed")
    sys.exit(1 if failed or not tested else 0)


if __name__ == "__main__":
    main()
