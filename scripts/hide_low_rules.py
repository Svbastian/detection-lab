"""Hide the alerts of low rules from the alert list in Kibana.

A low rule is only a signal. One attack can match it 100 times, and the
important alert gets lost between them.

Kibana has "building block" rules for this: their alerts are saved and can be
searched, but the alert list does not show them by default. The Sigma converter
cannot set this, so this script adds it to the converted rules.

Runs after the conversion and before the tests.
"""
import json
from pathlib import Path

FILE = Path("build/rules.ndjson")  # one rule per line


def main():
    lines = FILE.read_text(encoding="utf-8").splitlines()
    rules = [json.loads(line) for line in lines if line]

    for rule in rules:
        if rule["severity"] == "low":
            rule["building_block_type"] = "default"  # the only value Kibana accepts
            print(f"hidden  {rule['name']}")
        else:
            print(f"shown   {rule['name']}")

    FILE.write_text("".join(json.dumps(rule) + "\n" for rule in rules), encoding="utf-8")


if __name__ == "__main__":
    main()
