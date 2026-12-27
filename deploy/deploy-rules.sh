#!/bin/bash
# Fetch the latest tested rules from GitHub and import them into Kibana.
# Only imports when the rules have changed. Started by deploy-rules.timer.
set -euo pipefail

RELEASE_URL="${RELEASE_URL:-https://github.com/Svbastian/detection-lab/releases/latest/download/rules.ndjson}"
KIBANA_URL="${KIBANA_URL:-https://localhost:5601}"
LOGIN_FILE="${LOGIN_FILE:-/etc/rule-deployer/login}"
STATE_DIR="${STATE_DIRECTORY:-/var/lib/rule-deployer}"

new="$STATE_DIR/new.ndjson"
current="$STATE_DIR/current.ndjson"

# 1. Download the newest release (public, no login needed)
curl -fsSL --max-time 60 -o "$new" "$RELEASE_URL"

# 2. Nothing changed? Then stop here.
if cmp -s "$new" "$current"; then
    echo "No new rules."
    exit 0
fi

# 3. Import. Existing rules are recognised by their ID and updated.
#    -k: Kibana uses a self-signed certificate, and we only talk to this machine.
answer=$(curl -sSk --max-time 120 --netrc-file "$LOGIN_FILE" \
    -X POST -H "kbn-xsrf: true" -F "file=@$new" \
    "$KIBANA_URL/api/detection_engine/rules/_import?overwrite=true")

# 4. Remember this version only if Kibana accepted it. Otherwise try again next time.
if ! grep -q '"success":true' <<<"$answer"; then
    echo "Import failed: ${answer:0:500}" >&2
    exit 1
fi
mv "$new" "$current"
echo "Imported $(grep -c . "$current") rule(s)."
