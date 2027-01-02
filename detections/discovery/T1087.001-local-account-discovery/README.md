# T1087.001 Local Account Discovery: account enumeration over SMB

## Why it matters
Before attackers guess passwords, they need valid user names. Windows offers two ways to ask for them over SMB. An attacker with one stolen account can use them to look for more.

## Attack
    # Ask for the list of accounts
    rpcclient -U <user> <target> -c 'enumdomusers'

    # Turn an account number (RID) into a name
    rpcclient -U <user> <target> -c 'lookupsids <computer SID>-1000'

    # RID cycling: try many numbers, one connection each
    for i in $(seq 1000 1099); do rpcclient -U '<user>%<password>' <target> -c "queryuser $i"; done

| Pipe | What it is for | Result with a normal user on Windows 11 |
|---|---|---|
| `samr` | Lists accounts and their details | Refused |
| `lsarpc` | Translates account numbers into names | Worked, names returned |

## Telemetry
Windows Security event **5145**, from the audit setting `Detailed File Share`. It must record **successful** access. It is off by default and creates many events on busy servers. The [T1135 write-up](../T1135-network-share-discovery/README.md#is-the-logging-worth-it) explains the advantages, disadvantages and where I would switch it on.

**Why "success", although Windows refused?** Every attempt has three steps:

| Step | Result | In the log |
|---|---|---|
| Log in with a valid account | Success | 4624 |
| Open the pipe | Success | 5145 |
| Ask about an account | Refused for `samr` | Not in these events |

A rule that looks for failures would miss this attack.

## Detection logic
Two rules work together:

| Rule | Fires when | Level |
|---|---|---|
| [Account enumeration](T1087.001-smb-account-enum.yml) | Someone opens `samr` or `lsarpc` through `IPC$` | Low |
| [RID cycling](T1087.001-rid-cycling.yml) | The first rule matches 20 times or more from one source IP in 5 minutes | Medium |

**Why 20?** 100 guesses took about 4 seconds and left 100 events. In a small sample of normal use, the highest count in 5 minutes was 7. The threshold sits between the two. Other networks may need a different number.

## Tests
| Rule | Activity | Match |
|---|---|---|
| Account enumeration | `samr` opened by the attacker | Yes |
| | `lsarpc` opened by the attacker | Yes |
| | Normal user browsing a shared folder | Yes (false positive) |
| | Attacker listing shares (`srvsvc`) | No |
| RID cycling | 20 guesses | Yes |
| | 19 guesses | No |
| | Normal user browsing a shared folder | No |

The events are stored in [`tests/`](tests/), and the pipeline checks the rules against them on every change.

**Why do the guesses look almost the same?** They are real recorded events, and only the time differs. Windows does not log which number was guessed. The repetition is the attack: one event is harmless, 20 in a short time are not. The pair of 19 and 20 checks the exact threshold.

## Evidence
One attack with 100 guesses, seen in Kibana:

![Kibana alert summary: 100 low alerts from the account enumeration rule, 1 medium alert from the RID cycling rule](evidence/alerts-kibana.png)

## What I learned: a weak rule can flood the alert queue
Both rules worked, but the result was **101 alerts for one attack**:

| Rule | Alerts | Useful for an analyst? |
|---|---|---|
| Account enumeration (low) | 100 | No, the same message 100 times |
| RID cycling (medium) | 1 | Yes, it describes the whole attack |

- **The one useful alert was buried.** It was on the last page of the list, behind 100 low ones. In a real SOC, it could easily be missed.
- **A low level does not make a rule quiet.** It only changes the label. Every match still creates an alert.
- **100 was also the limit.** The rule creates at most 100 alerts per run, so a longer attack would not even show its real size.
- **A passing test does not show this.** The pipeline checks whether a rule finds the attack, not how many alerts it creates.

**The fix:** the pipeline now marks every low rule as a "building block". Kibana still saves its alerts, but hides them from the alert list. I ran the same attack again:

| | Before | After |
|---|---|---|
| Low alerts in the list | 100 | 0 |
| Low alerts saved | 100 | 100 |
| Medium alerts in the list | 1 | 2 |

**Then a second problem: one attack, two medium alerts.** The rule runs every 5 minutes but looks back 6, so that late events are not missed. This attack fell into the minute that two runs share, and both counted it:

```text
Run 1:  22:10:37 ------------------- 22:16:37
Run 2:                        22:15:37 ------------------- 22:21:37
Attack:                          ^ 22:15:53 to 22:15:57
```

Kibana recognises a single event it has already seen, but not a count. I compared three settings by replaying the recorded attack at many different start times:

| Setting | Double alerts |
|---|---|
| Look back 6 minutes (before) | 18 % |
| Look back exactly 5 minutes | 98 %, because Kibana reads the previous 5 minutes again if a run starts a moment late |
| Search by **arrival time**, look back 5 minutes and 10 seconds | 3 % |

I chose the last one. Every event arrives only once, however late, so a small overlap is enough. **The price:** slow guessing that barely passes the threshold is missed a little more often (11 % instead of 8 % for 30 guesses in one minute). These numbers are calculated.

**Live test:** I started the attack again on purpose 45 seconds before a run, where the old setting would count it twice. After both runs there was **one alert for one attack**. With the hidden alerts included, Kibana shows that the 100 signals are still saved:

![Kibana alert summary with hidden alerts included: 100 low alerts from the account enumeration rule, 1 medium alert from the RID cycling rule](evidence/alerts-kibana-hidden-included.png)

## False positives
- Users browsing a shared folder (`lsarpc`). In a small test this happened 9 times, `samr` never.
- Administrators or servers looking up accounts on another computer
- Inventory, security or vulnerability scanning tools

The first one comes from my tests. The others are likely cases that I have not tested.

Before excluding anything, confirm with the system owner that the activity is expected. Keep exceptions narrow: a specific source on a specific computer.

## Limits
- **Many guesses in one connection:** looking up 12 numbers at once created a single event. The RID cycling rule misses this.
- **Slow guessing:** fewer than 20 connections in 5 minutes stay below the threshold.
- **Fixed time blocks:** the 5 minutes do not slide. Guesses split across two blocks can stay below the threshold in both.
- **Anonymous attempts:** Windows 11 refused them before a pipe was opened, so there was only a login event (4624) and no event 5145.
- **No details:** the event shows the pipe, but not which function was called or whether names were returned.
- Tested in a lab only. Needs a baseline before production use.

## Why these levels
Opening one of these pipes is normal and happens during everyday work, so the first rule is only a signal to combine with others. Opening them 20 times within minutes did not happen in my sample of normal use, so the second rule is worth a look by an analyst. It is not high, because scanners and management tools could do the same.
