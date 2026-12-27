# T1135 Network Share Discovery: SMB share enumeration

## Why it matters
Attackers list file shares early, while they are still gathering information. The list shows them where to look next, for example for documents, scripts or passwords. Spotting this step gives defenders time to respond before the attacker moves on to the real target.

## Attack
    smbclient -L //<target> -U <user>
    rpcclient -U <user> <target> -c 'netshareenumall 1'

## Telemetry
Windows Security event **5145**. It is off by default and needs:

    auditpol /set /subcategory:"Detailed File Share" /success:enable /failure:enable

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
Listing shares is not dangerous by itself. Normal users and admins do it too, and the rule cannot tell them apart from an attacker. How serious it is depends on what the shares contain and how well they are hardened. This makes it a signal to combine with other detections, not a high-priority alert on its own.
