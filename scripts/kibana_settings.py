"""Add Kibana settings that the Sigma converter cannot set.

Low rules: hide their alerts
    A low rule is only a signal. One attack can match it 100 times, and the
    important alert gets lost between them. As a "building block" rule, its
    alerts are saved and can be searched, but the alert list does not show them.

Counting rules: do not count the same attack twice
    Rules run every 5 minutes and look back 6, so that late events are not
    missed. Two runs share one minute, and an attack in that minute is counted
    by both. Searching by arrival time solves this: every event arrives only
    once, however late it is, so a small overlap of 10 seconds is enough.
    No overlap at all is worse: if a run starts a moment late, Kibana reads
    the previous 5 minutes again.

Runs after the conversion and before the tests.
"""
import json
from pathlib import Path

FILE = Path("build/rules.ndjson")  # one rule per line


def main():
    lines = FILE.read_text(encoding="utf-8").splitlines()
    rules = [json.loads(line) for line in lines if line]

    for rule in rules:
        print(rule["name"])

        if rule["severity"] == "low":
            rule["building_block_type"] = "default"  # the only value Kibana accepts
            print("  hidden from the alert list")

        if "| stats " in rule["query"]:  # only counting rules have this
            rule["timestamp_override"] = "event.ingested"  # when the event arrived
            rule["from"] = "now-310s"  # 5 minutes and 10 seconds
            print("  searches by arrival time")

    FILE.write_text("".join(json.dumps(rule) + "\n" for rule in rules), encoding="utf-8")


if __name__ == "__main__":
    main()
