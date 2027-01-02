# Detection Lab

[![Check detections](https://github.com/Svbastian/detection-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Svbastian/detection-lab/actions/workflows/ci.yml)
![Sigma](https://img.shields.io/badge/rules-Sigma-2b6cb0)
![Elastic](https://img.shields.io/badge/SIEM-Elastic-00a69b)
![MITRE ATT&CK](https://img.shields.io/badge/mapped_to-MITRE_ATT%26CK-c53030)

**I attack my own lab, write a detection for what I see, and let a pipeline test and deploy it.**

Every rule in this repository started with a real attack in an isolated home lab. Rules are managed like software: each change goes through a pull request and is tested automatically before it goes live.

## From idea to alert

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <img src="docs/images/pipeline-light.svg" alt="Three steps. Research: attack, observe, write a rule, open a pull request. Pipeline: check, convert, test, release. Live: fetch, import, watch, alert." width="100%">
</picture>
</p>

- **Nothing skips the checks.** `main` is protected, so every change needs a pull request and a passing pipeline.
- **The lab stays closed.** It fetches new rules itself. GitHub has no access to it.

## Detections

| Technique | Tactic | Data source | Level | Status |
|---|---|---|---|---|
| [T1135 Network Share Discovery](detections/discovery/T1135-network-share-discovery/) | Discovery | Windows Security, event 5145 | Low | ✅ Live in the lab |
| [T1087.001 Local Account Discovery](detections/discovery/T1087.001-local-account-discovery/) | Discovery | Windows Security, event 5145 | Low (single access), Medium (RID cycling) | ✅ Live in the lab |

Each folder explains the attack, the detection logic, known false positives and what the rule **cannot** see. General lessons that apply to every rule are in [What I learned](docs/learnings.md).

**The result:** an alert from my first rule, about one minute after I ran the attack.

<img src="detections/discovery/T1135-network-share-discovery/evidence/alert-kibana.png" alt="Alert in Kibana, created by the T1135 rule from this repository" width="620">

## How a rule is tested

A rule can be written correctly and still never find anything. So the pipeline starts a temporary Elasticsearch and runs each rule against events recorded in the lab, with private details replaced:

| Sample | The rule must |
|---|---|
| `match-*.json` | find it |
| `no-match-*.json` | stay quiet |

I checked this by swapping two values in a rule on purpose. The syntax check passed, but the test failed because the attack was no longer found.

## Which rules raise an alert

One attack can match a low rule 100 times, and the important alert gets lost between them. So the level decides what an analyst sees:

| Level | In Kibana |
|---|---|
| Low | Saved as a signal, hidden from the alert list (a "building block" rule) |
| Medium and higher | Shown as an alert |

## The lab

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lab-dark.svg">
  <img src="docs/images/lab-light.svg" alt="Kali Linux attacks Windows 11, which sends its logs to the Elastic Stack." width="100%">
</picture>
</p>

The machines run in an isolated network. The attacker and the target have no internet access.

## What is where

| Folder | Content |
|---|---|
| [`detections/`](detections/) | Sigma rules by MITRE ATT&CK tactic and technique, with an overview to find them |
| [`docs/learnings.md`](docs/learnings.md) | General lessons, and my checklist for a new rule |
| [`.github/workflows/`](.github/workflows/ci.yml) | The pipeline |
| [`scripts/`](scripts/) | Adds Kibana settings to the converted rules, and runs the rules against the test events |
| [`pipelines/`](pipelines/elastic-index.yml) | Settings for the conversion to Elastic |
| [`deploy/`](deploy/) | Fetches new rules and imports them into Kibana |

## Next steps

- More detections, following the topics of my CPTS studies
- A rule that counts how many computers one source lists shares on
- Risk scoring, so that several weak signals together raise one strong alert

## About me

I work as a SOC analyst and build this lab to go deeper into detection engineering. The topics follow my studies for the HTB Certified Penetration Testing Specialist (CPTS): I learn how an attack works, then I work out how to detect it.

The helper scripts were written with AI assistance. The attacks, rules and design decisions are my own.

---

*The rules are tested in a lab. Compare them with normal activity in your own environment before you use them.*
