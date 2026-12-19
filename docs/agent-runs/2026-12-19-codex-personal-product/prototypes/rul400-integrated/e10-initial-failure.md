# E10 first-attempt failure record

- Failure: the RSS probe reached `owner.close()` after the generated worker completed, then blocked in `asyncio.Server.wait_closed()`.
- Cause: the harness still held an accepted AF_UNIX client connection while waiting for the server shutdown barrier. Earlier E12 work had already shown that this listener lifecycle must close clients first.
- Remediation: close the synthetic client connection before awaiting owner/server shutdown.
- The interrupted test was synthetic; no application, media or model processes were used. The next full-run disposition is recorded in `result.stdout.txt`.
- A later run timed out because the E10 client requested 30 seconds while the worker intentionally keeps its generated RSS payload until the requested duration elapses. The probe now requests 0.2 seconds, samples RSS independently, and then performs idle teardown.
