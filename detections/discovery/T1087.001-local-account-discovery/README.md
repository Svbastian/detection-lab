# T1087.001 Local Account Discovery: account listing over SMB

*Work in progress. The rule is not live yet.*

## Telemetry
Windows Security event **5145**, from the audit setting `Detailed File Share`. It must record **successful** access. It is off by default and creates many events on busy servers. The [T1135 write-up](../T1135-network-share-discovery/README.md#is-the-logging-worth-it) explains the advantages, disadvantages and where I would switch it on.

## What I learned
- **A refused attack still counts as a success in the log.** Windows 11 refused to list the accounts, but event 5145 still says success, because opening the pipe worked. Logging failures only would miss it.
- **The pipe is visible, the question is not.** The event shows that `samr` or `lsarpc` was opened, but not which function was called.
- **Guessing in a loop stands out.** 100 guesses, each with its own connection, took about 4 seconds and left 100 logins (4624) and 100 pipe accesses (5145). Windows refused every guess, but the log shows only successes. In a small sample of normal use, the highest count in 5 minutes was 7.
- **Many guesses can look like one.** Looking up 12 account numbers in one connection created a single event.
- **The two pipes are not equally suspicious.** In a small test, normal browsing of a shared folder opened `lsarpc` 9 times and `samr` never.
- **An anonymous login leaves a different trace.** It was refused before any pipe was opened, so there was no event 5145, only a login event (4624).
