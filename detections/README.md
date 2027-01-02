# Detections

The folders follow [MITRE ATT&CK](https://attack.mitre.org/): first the **tactic** (what the attacker wants), then the **technique** with its number (how they do it).

## Find a rule by tactic

| Tactic | Technique | Rule | Level | In Kibana |
|---|---|---|---|---|
| **Discovery** ([TA0007](https://attack.mitre.org/tactics/TA0007/)) | [T1087.001 Local Account Discovery](discovery/T1087.001-local-account-discovery/) | [Account enumeration](discovery/T1087.001-local-account-discovery/T1087.001-smb-account-enum.yml) | Low | Hidden signal |
| | | [RID cycling](discovery/T1087.001-local-account-discovery/T1087.001-rid-cycling.yml) | Medium | Alert |
| | [T1135 Network Share Discovery](discovery/T1135-network-share-discovery/) | [Share enumeration](discovery/T1135-network-share-discovery/T1135-smb-share-enum.yml) | Low | Hidden signal |

Other tactics get a folder once they have a rule.

## Find a rule by log source

| Log | Must be switched on | Rules |
|---|---|---|
| Windows Security, event 5145 | `Detailed File Share`, success | Account enumeration, RID cycling, share enumeration |

## What is in each technique folder

```text
T1135-network-share-discovery/
├── README.md                  the write-up: attack, logs, logic, false positives, limits
├── T1135-smb-share-enum.yml   the Sigma rule
├── tests/                     recorded events the rule must find or ignore
└── evidence/                  screenshots from the live test
```

General lessons are in [What I learned](../docs/learnings.md).
