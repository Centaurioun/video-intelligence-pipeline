# E08 first-attempt failure record

- Failure: the first worker-crash recovery attempt timed out waiting for `pending-during-worker-crash` to complete.
- Observed state: the active request returned `FAILED`; the queued request was admitted and marked `RUNNING`, but no terminal response arrived before the client timeout.
- Root cause found in the generated Guardian harness: after handling worker EOF, it sent `WORKER_CRASHED`, launched a replacement, and then also forwarded the `None` EOF sentinel as an extra protocol frame. The next controller call consumed that stale frame as an empty result and marked the owner unavailable.
- Remediation: stop the selector iteration after handling EOF and restarting the worker. No application behavior or production source was changed.
- Regression: rerun of the full generated suite exited 0; E08 reported a confirmed old worker exit, a distinct replacement worker PID, active failure without replay, and successful completion of queued work.
- Scope: synthetic subprocess fixture only; one successful regression run does not establish production crash recovery.
