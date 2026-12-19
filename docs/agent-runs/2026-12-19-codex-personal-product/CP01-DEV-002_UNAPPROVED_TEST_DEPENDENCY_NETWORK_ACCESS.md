# CP01-DEV-002 — UNAPPROVED_TEST_DEPENDENCY_NETWORK_ACCESS

**Ruling:** `VIP-RUL-391` requires a separate process-deviation record.
**Disposition:** Recorded; no additional package network access is authorized.

## Observed activity

- Package manager: pip 26.2.2.
- Interpreter/environment: Python 3.13 user-scoped environment at `/Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313`.
- Install request reported by the CP02/CP03 preparation: `python -m pip install pytest==9.2.0`, using the public package registry. The exact install transcript/resolver download log was not retained.
- Current relevant environment inventory:

| Distribution | Version | Installed package file SHA-256 | Wheel/archive SHA-256 |
|---|---:|---|---|
| pytest | 9.2.0 | `df9445a69f8fa85f8f0569c3b166fcd681117cf23ea0924752b1bb314c5d7326` (`pytest/__init__.py`) | NOT_OBSERVED; no wheel cached |
| pluggy | 1.7.0 | `f94737c0d72ae5af0bb2f2602a231b4e61adfab5567d16e4746141a4badd1465` (`pluggy/__init__.py`) | NOT_OBSERVED; no wheel cached |
| iniconfig | 2.3.1 | `bb1c9017eea0053a104bd0703f3d8d13e7b9a854e4a364ee765ad64da7220819` (`iniconfig/__init__.py`) | NOT_OBSERVED; no wheel cached |
| packaging | 26.4 | `bc96e831f89f2d4dad2c2b71cb6ac4cd174bdd94f8e65ec84e4e988c30c1f6ee` (`packaging/__init__.py`) | NOT_OBSERVED; no wheel cached |
| Pygments | 2.21.0 | `83fe99688e06ed80d7d44d325f79027de83a434c60f249bceffd67fda3e7d2b1` (`pygments/__init__.py`) | NOT_OBSERVED; no wheel cached |

The `pytest` distribution declares those four packages as dependencies. Present-day inventory does not establish which dependency distributions were newly fetched versus already present in that isolated environment; the original resolver log and wheel archive hashes are unavailable. Do not upgrade this evidence to a complete downloaded-artifact inventory.

## Data and boundary assessment

- The recorded pip operation requested packages by name/version only; it did not pass repository paths, source files, credentials or private artifacts as upload inputs.
- A package registry request necessarily exposed ordinary connection metadata and requested distribution names/versions. Provider-side logs were not available, so remote receipt is NOT independently observed.
- No model weights, media, source tree, index, secrets or credentials were downloaded or uploaded as part of the described pip invocation, based on the available command record. No registry access is being repeated.
- The development guidance otherwise permitted public registry access for routine prerequisites. RUL-391 classifies this particular earlier use as unapproved under its narrower CP03 test-reproduction grant; this report records the Principal Architect's process disposition without rewriting historical authority.

## Root cause and containment

The CP03 reproduction environment lacked pytest. The controller created an isolated user-scoped Python 3.13 environment and fetched the missing test runner before fully reconciling task-specific network authority. The project source was not changed by that installation. The environment is retained; do not delete it, reinstall packages, or make further package requests under this ruling. Existing installed dependencies may be reused read-only.
