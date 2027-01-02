# What I learned

Lessons that apply to more than one rule. Findings about a single technique are in its own write-up.

| # | Lesson | In short |
|---|---|---|
| 1 | [More logging is not always better](#1-more-logging-is-not-always-better) | Detailed logs cost storage, so switch them on where they pay off |
| 2 | [Know what is normal first](#2-know-what-is-normal-first) | Without a baseline, a threshold is only a guess |
| 3 | [Logs show traces, not commands](#3-logs-show-traces-not-commands) | Ask what the attack leaves on the target |
| 4 | [A refused attack can look like a success](#4-a-refused-attack-can-look-like-a-success) | Do not only look for failures |
| 5 | [A weak rule can flood the alert queue](#5-a-weak-rule-can-flood-the-alert-queue) | Save weak signals, alert on the pattern |
| 6 | [A passing test is not proof](#6-a-passing-test-is-not-proof) | Test the rule, break it on purpose, then try it live |
| 7 | [Time windows have edges](#7-time-windows-have-edges) | The same attack can be counted twice, or split and missed |

## 1. More logging is not always better

**What I saw:** my SMB rules need `Detailed File Share` auditing. It is off by default, and without it the rules see nothing.

**Why it matters:** the easy answer is "switch it on everywhere". In a company, that can create a huge number of events, because every file or folder access on a share is logged. Microsoft rates the volume as high on file servers and domain controllers. More logs mean more storage, higher costs and more noise. That is why many real environments leave it off.

**What I do now:** before I ask for a new log, I answer three questions:

- What can I detect with it that I cannot see today?
- Which computers need it? Maybe workstations are enough.
- Is there a cheaper log that shows the same? For SMB pipes, I checked the simpler setting, and it does not show the pipe name.

More in the [T1135 write-up](../detections/discovery/T1135-network-share-discovery/README.md#is-the-logging-worth-it). I have not measured the volume in my lab yet.

## 2. Know what is normal first

**What I saw:** a user who simply opened a shared folder triggered the same rule as my attack. In my small sample, normal use reached 7 events in 5 minutes, and 100 guesses made 100. Only with both numbers could I choose a threshold of 20.

**Why it matters:** an attack rarely looks strange by itself. It looks strange compared to a normal day, and every company has a different normal day. My 20 could be far too low in another network.

**What I would do in a company:**

1. **Look at the past.** Run the query on old logs before it becomes a rule: who matches, how often, and at what time?
2. **Ask the system administrators.** They know things that no log explains:

   | Question | Why it helps |
   |---|---|
   | Which scripts and scheduled jobs run, and when? | They often repeat the same action many times, like an attacker |
   | Which scanners, backup and inventory tools are used? | They contact many computers in a short time |
   | Which accounts and computers do admin work? | The same action can be normal there and suspicious elsewhere |

3. **Write it down and keep exceptions narrow.** One known source on one known computer, not a whole network.
4. **Repeat it.** New tools and servers change what is normal.

**What my lab cannot show:** it has no real users and no administrators to ask. So each write-up lists activity that could trigger the rule, and says what I have tested and what I have not.

## 3. Logs show traces, not commands

**What I saw:** I ran `rpcclient` on the attacker machine and searched for the command in the SIEM. There was nothing. The attacker machine is not monitored, and the target only records what reaches it: a login and an opened pipe.

**Why it matters:** in a real attack, I will not see the attacker's commands either. A rule that looks for a tool name would miss the same attack from another tool.

**What I do now:** before each rule, I ask which trace the attack leaves **on the target**, and whether that log is switched on.

## 4. A refused attack can look like a success

**What I saw:** Windows 11 refused to list the accounts, but the log said "success". The login worked and opening the pipe worked. Only the question after that was refused, and these events do not show it.

**Why it matters:** "log failures only" sounds like a good way to save storage. Here, it would hide the attack completely.

**What I do now:** I check what exactly succeeded or failed in an event, before I filter on it.

## 5. A weak rule can flood the alert queue

**What I saw:** one attack with 100 guesses raised **101 alerts**: 100 low ones and 1 medium. The useful one was on the last page.

**Why it matters:** too many alerts hide the important one, and analysts stop looking closely. A low level does not help by itself, because it is only a label.

**What I do now:** each rule has one of two jobs.

```mermaid
flowchart LR
    E["Suspicious event"] --> L["Low rule:<br/>saves a signal"]
    E --> M["Counting rule:<br/>20 or more in 5 minutes"]
    L --> H["Hidden, but searchable"]
    M --> A["One alert for the analyst"]
```

The pipeline hides the alerts of all low rules. The same attack now shows 1 alert instead of 101, and the 100 signals are still saved. The price: a single weak signal is no longer seen right away. Later, a score should add these signals up.

More in the [T1087.001 write-up](../detections/discovery/T1087.001-local-account-discovery/README.md#what-i-learned-a-weak-rule-can-flood-the-alert-queue).

## 6. A passing test is not proof

**What I saw:** the low rule passed every check, and still flooded the queue when it went live. Before that, a rule with two swapped values passed the syntax check, although it could never find the attack.

**Why it matters:** each check answers only one question.

| Check | Question it answers |
|---|---|
| Syntax check | Is the rule written correctly? |
| Test with recorded events | Does it find the attack, and stay quiet when it should? |
| Live attack in the lab | Does the alert arrive, and how many? |
| Baseline in the real network | Can people work with it every day? |

**What I do now:** I break a rule on purpose to see the test fail, and I run the attack again after each change. The last check is only possible in a real network.

## 7. Time windows have edges

**What I saw:** one attack raised the same alert twice, because two runs of the rule looked at the same minute.

**Why it matters:** a rule does not watch all the time. It runs on a schedule and looks back at a piece of the past. The obvious fix, removing the overlap, would have made it worse. And an attack on the edge between two windows can be split, so that neither part reaches the threshold.

**What I do now:** for every counting rule, I check how often it runs, how far it looks back and how late events can arrive. In my recordings, the time of the event and the time of arrival were up to 46 seconds apart. Part of that can be a difference between the two clocks. In a live test, I also wait for the **next** run before I count the alerts. After the first run, the broken and the fixed rule look the same.

## My checklist for a new rule

- [ ] Which trace does the attack leave on the target?
- [ ] Is that log switched on, and what does it cost?
- [ ] What does normal activity look like in the same log?
- [ ] Should it raise an alert, or only save a signal?
- [ ] Does the test fail when I break the rule?
- [ ] Does the alert arrive in a live test, and how many are there?
- [ ] For a counting rule: what happens at the edge of its time window?
- [ ] What can the rule not see?
