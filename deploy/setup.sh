#!/bin/bash
# One-time setup on the Elastic server. Run with: sudo bash setup.sh
# Creates a Kibana role and user that can only manage rules, then installs the timer.
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "Please run with sudo."; exit 1; }
cd "$(dirname "$0")"

read -rsp "Password of the Kibana user 'elastic': " admin; echo
admin=${admin//\\/\\\\}; admin=${admin//\"/\\\"}
as_admin() { curl -fsSk --max-time 60 -K <(printf 'user = "elastic:%s"\n' "$admin") "$@"; }

as_admin -o /dev/null https://localhost:9200/_security/_authenticate
echo "1/4 Login works"

as_admin -X PUT -H "kbn-xsrf: true" -H "Content-Type: application/json" \
    --data-binary @role.json https://localhost:5601/api/security/role/rule-deployer
echo "2/4 Role created"

# Random password: nobody has to know it. It goes to Elasticsearch and into one file.
password=$(openssl rand -hex 24)
printf '{"password":"%s","roles":["rule-deployer"],"full_name":"Imports rules from GitHub"}' "$password" |
    as_admin -o /dev/null -X PUT -H "Content-Type: application/json" \
    --data-binary @- https://localhost:9200/_security/user/rule-deployer
unset admin
echo "3/4 Kibana user created"

id rule-deployer >/dev/null 2>&1 ||
    useradd --system --no-create-home --shell /usr/sbin/nologin rule-deployer
install -d -m 750 -o root -g rule-deployer /etc/rule-deployer
install -m 640 -o root -g rule-deployer /dev/null /etc/rule-deployer/login
printf 'machine localhost login rule-deployer password %s\n' "$password" > /etc/rule-deployer/login
unset password
install -m 755 deploy-rules.sh /usr/local/bin/deploy-rules.sh
install -m 644 deploy-rules.service deploy-rules.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now deploy-rules.timer
echo "4/4 Timer installed. First run:"

systemctl start deploy-rules.service || true
journalctl -u deploy-rules.service -n 5 --no-pager -o cat
