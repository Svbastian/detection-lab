# T1135 Network Share Discovery: SMB share enumeration

## Why it matters
Attackers list file shares early, while they are still gathering information. The list shows them where to look next, for example for documents, scripts or passwords. Spotting this step gives defenders time to respond before the attacker moves on to the real target.

## Attack
    smbclient -L //<target> -U <user>
    rpcclient -U <user> <target> -c 'netshareenumall 1'

## Telemetry
Windows Security event **5145**. It is off by default and needs:

    auditpol /set /subcategory:"Detailed File Share" /success:enable /failure:enable

## Is the logging worth it?
This rule only works if `Detailed File Share` auditing records **successful** access. Many real environments do not do that, mainly because of the log volume.

| For | Against |
|---|---|
| Shows the pipe name, so share listing becomes visible | Off by default |
| Shows the source IP and the user | One event for every file or folder access |
| Works without extra network monitoring | Cannot be limited to single shares |

**Where the volume hurts:** Microsoft rates it as high on file servers and domain controllers, and low on workstations and other servers. I have not measured the volume in my lab yet.

**Failures only is not enough.** Microsoft and the CIS benchmark for Windows 11 recommend logging failures. But every event this rule is tested with was logged as a success. With failures only, the rule would stay silent.

**The simpler setting does not replace it.** `File Share` auditing (event 5140) is less detailed: it shows `IPC$`, but not which pipe was opened.

**What I would suggest in a company:**
1. Switch it on for workstations first, where the volume is low.
2. Measure before adding file servers or domain controllers.
3. Consider forwarding only the `IPC$` events to the SIEM to save storage. I have not tested this yet.

Sources: Microsoft on [Detailed File Share](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/audit-detailed-file-share) and [event 5140](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-5140), [CIS 17.6.1](https://www.tenable.com/audits/items/CIS_Microsoft_Windows_11_Enterprise_v5.0.1_L1.audit:e2798aa73e472b8e92307f97cf7f5e45)

## Detection logic
Listing shares opens the `srvsvc` pipe through the `IPC$` share. The rule
matches both, whatever tool is used.

## Tests
| Activity | Match |
|---|---|
| `smbclient -L` from the attacker | Yes |
| `rpcclient`, detailed list denied | Yes |
| `rpcclient`, simple list | Yes |
| `net view` by a normal user | Yes (false positive) |
| Opening a file on a share | No |

The two `smbclient` and `net view` events and one opened file are stored in [`tests/`](tests/). The pipeline checks the rule against them on every change.

## Evidence
![Alert in Kibana](evidence/alert-kibana.png)

## False positives
- System administrators doing checks or maintenance, e.g. with `net view`
- Users browsing a server in File Explorer (opening a file directly does not match)

Before excluding anything, confirm with the system owner that the activity is expected. Keep exceptions narrow: a specific user on a specific computer.

## Limits
- Shows that `srvsvc` was contacted, not that the list was returned.
- Misses an attacker who already knows the share name.
- Tested in a lab only. Needs a baseline before production use.

## Why the level is low
Listing shares is not dangerous by itself. Normal users and admins do it too, and the rule cannot tell them apart from an attacker. How serious it is depends on what the shares contain and how well they are hardened. This makes it a signal to combine with other detections, not a high-priority alert on its own. Its alerts are saved, but hidden from the alert list. The screenshot above is from before that change.
