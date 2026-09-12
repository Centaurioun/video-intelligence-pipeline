# Gate-0 Test Environment Bootstrap Authorization

Date: 2026-09-12

The user explicitly authorizes one-time controlled network access solely to bootstrap the Gate-0 local/synthetic development and test environment.

## Authorized

- Obtain exactly Python `3.11.9` from an official Python distribution source.
- Obtain only the exact packages and versions pinned by `requirements/gate0.lock`, including `pytest==8.3.3`, from official package distribution sources.
- Create/use a repository-local isolated development/test environment for Gate-0.
- Record downloaded artifact provenance, checksums where available, interpreter version, resolved package versions, and the commands used to establish the environment.
- After the exact environment is established and verified, disable network access again before Gate-0 tests/implementation execution resumes.

## Not authorized

- Any model download.
- Provider or cloud API calls.
- User real-archive or real-media access.
- Google Drive/archive-scale materialization.
- Gate-0 runtime egress beyond this bootstrap window.
- Gate 1–3 work.
- Silent substitution of Python, pytest, or any other locked dependency version.
- Broad package upgrades or unrelated tool installation.

## Fail-closed rule

If exact Python `3.11.9` or any exact dependency required by `requirements/gate0.lock` cannot be obtained and verified, stop. Do not silently use Python 3.11.15, pytest 9.1.1, or another replacement. Report an explicit environment-bootstrap blocker.

## Continuation boundary

Once the exact environment is verified, Issue #10 may resume T00/T01 recovery and certification under the already-approved Gate-0 T00–T11 local/synthetic implementation scope. T02 remains blocked until T01 passes its required certification.
