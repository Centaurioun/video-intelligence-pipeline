# Harness iteration disposition (provenance note)

The following failures occurred during disposable harness development and were observed in the live terminal. The original traceback for the final G07 parser failure and the first repeated-run KeyError was not saved to a separate file before the successful rerun overwrote/closed the temporary output. This file is a provenance note reconstructed from the command output, not a raw stderr artifact.

- G01 initial attempt: Controller's pre-start mode busy-looped without monitoring Guardian EOF. The runner had no per-event deadline and hung; both generated processes were terminated. No worker had started. The empty initial result/stderr are preserved.
- G02 stage assertion: runner waited for `NATIVE`, while the worker published `NATIVE-STARTUP`; timeout caused the generated worker to be explicitly killed by verified PID after its command line was inspected.
- G05a probe: `/bin/ps -p` received an integer where subprocess expected a string path argument; no architectural assertion was made by the failed attempt.
- G09 first timing probe: it sampled after Guardian cleanup, so `lock_held_before_cleanup` was false; this was inconclusive and motivated a SIGTERM-ignoring generated idle worker and a bounded live-process/lock observation.
- G07 handshake revision: runner expected an additional Guardian stop output after the Guardian had instead emitted the identity-rejection response and exited. The parser was corrected to use that response and durable audit.
- First repetition-driver attempt: read the wrong key (`worker_pid` instead of `pid`) in its returned smoke event; the G03 scenario itself had reached its termination observation, but that attempt is not counted in the 20-run set.

No failed run is counted as a pass. The corrected final smoke output and all 60 repeated cases are in the adjacent JSON artifacts.
