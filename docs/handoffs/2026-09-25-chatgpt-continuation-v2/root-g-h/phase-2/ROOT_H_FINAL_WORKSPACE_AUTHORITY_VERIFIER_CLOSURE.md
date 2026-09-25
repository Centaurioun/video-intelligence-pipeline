# Root H Final Workspace-Authority-Verifier Closure

**Date:** 2026-09-25  
**Closed Root-H head:** `3af399056cf8015da70f69d850ac0688c2a85bb2`

```
STATUS=ROOT_H_WORKSPACE_AUTHORITY_VERIFIER_CLOSED
ROOT_H_WORKSPACE_AUTHORITY_VERIFIER_STATUS=INTEGRATION_READY

ROOT_H_TECHNICAL_BLOCKERS_REMAINING=NONE
ROOT_H_GOVERNANCE_BLOCKERS_REMAINING=NONE

MERGE_AUTHORIZED=false
GATE_PROMOTION=NONE
PROTECTED_MEDIA_EXECUTION_AUTHORIZED=false
PRODUCTION_EXECUTION_AUTHORIZED=false
```

## 1. Fresh coordinator verification

Independently verified against GitHub:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H remote `=3af399056cf8015da70f69d850ac0688c2a85bb2`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- implementation start `=bb7a408fee14793f75e838283b15a3d4bdcc89be`;
- implementation span is six ordinary single-parent commits;
- implementation delta from the authorized start contains exactly:
  - `scripts/verify-workspace.sh`;
  - `tests/scripts/test_verify_workspace_source_authorization.py`;
- no third implementation path exists;
- final script blob `=6d4206b36956a0e83ee67da50ad2e4b03f125450`;
- final test blob `=b2b56969051efbdc56f28a9ce50454564686d982`;
- approved spec remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- approved plan remains `daa6ae659f7ed13c5af598e02474221a131cc65e`;
- canonical main and admin are unchanged.

The complete `scripts/verify-workspace.sh` diff from the authorized start replaces only the former hard-coded source-boundary block. Independent verifier checks before and after that block are unchanged by the Root-H implementation span.

GitHub exposes no CI/check-run attestation for the final Root-H head.

## 2. Source-authority implementation disposition

Repository inspection confirms the implemented resolver:

- resolves the fixed canonical local admin ref;
- validates the base authority record and declared blob identity;
- validates amendment blob identity, schema, record type, status, record ID, ordinal ordering and base links;
- validates the frozen source subtree, path count and both listing digests;
- consumes post-baseline write-domain citations by exact blob identity;
- preserves source-local observed-path/domain pairing;
- enumerates tracked plus non-ignored untracked `src` paths with NUL-safe Git plumbing;
- gives non-ignored untracked paths absolute `UNAUTHORIZED` precedence;
- derives current root identity from the checked-out branch only;
- validates same-root/same-branch task packets;
- supports only the two real positive current-authority witness shapes frozen by the approved design;
- respects explicit hard denial;
- reports `remote-freshness=NOT_OBSERVED`;
- returns failure for unauthorized paths or authority denials.

No caller-selectable authority-ref/root/manifest/freshness seam is introduced.

## 3. Adversarial-review remediation

The final Root-H remediation remains within the exact two authorized paths.

The repository diff confirms the substantive review closures described by the Root-H session, including:

- mandatory frozen-baseline listing digests;
- manifest/base-record schema/type/status cross-checks;
- branch-exact root-slot lookup;
- missing/empty cited-domain values denial;
- non-`True` explicit current authorization treated as denial;
- fail-closed handling around source enumeration/classification;
- strengthened hostile-filename and unrelated-check guards.

No authority broadening was identified in the final coordinator review.

## 4. Test evidence classification

The Root-H implementation session reported fresh final execution evidence:

- direct stdlib test module: `67/67 passed`;
- `bash -n scripts/verify-workspace.sh`: clean;
- embedded Python compile: clean;
- real workspace verifier: exit 1 with 51 PASS and three unrelated pre-existing failures;
- source boundary on the real Root-H worktree: 88 frozen-baseline paths, 39 post-baseline paths, unauthorized count 0.

This remains **Root-H-session execution evidence**.

The coordinator independently verified repository state, diffs, product logic, authority inputs and scope. The coordinator did not rerun the local 67-test suite itself. GitHub exposes no CI/check-run attestation.

## 5. Accepted residual — ignored untracked src files

Frozen spec §10 requires enumeration of:

- all tracked source paths;
- all **non-ignored** untracked source paths.

The implementation uses:

`git ls-files -z --cached --others --exclude-standard -- src`

and therefore intentionally does not enumerate gitignored untracked source files.

Disposition:

```
IGNORED_UNTRACKED_SRC_VISIBILITY=ACCEPTED_SPEC_RESIDUAL
ROOT_H_BLOCKER=NO
```

This does not contradict the approved design. A future decision to inspect ignored source files would be a design expansion, not a repair required for this implementation.

## 6. Accepted residual — malformed root_slots clean-DENY reporting edge

The final implementation wraps authority loading and path classification in explicit fail-closed handlers.

One narrow malformed-admin edge remains: `current_root(manifest)` executes outside those handlers. A malformed `root_slots` element could therefore raise a Python exception after initial source-authority metadata lines instead of emitting the normal machine-readable `SOURCE-AUTH DENY reason=...` line.

This is not an authorization bypass:

- Python exits nonzero;
- the shell increments the verifier failure count;
- no `AUTHORIZED_CURRENT` or `AUTHORIZED_HISTORICAL` grant is manufactured by the exception;
- the canonical trusted admin record is currently well-formed.

Disposition:

```
MALFORMED_ROOT_SLOTS_CLEAN_DENY=ACCEPTED_DIAGNOSTIC_ROBUSTNESS_RESIDUAL
FAIL_OPEN=false
ROOT_H_BLOCKER=NO
```

The earlier review claim that all malformed authority shapes necessarily produce a clean DENY should therefore not be read universally. This residual may be addressed in a later bounded verifier-hardening turn if stable denial telemetry for corrupted admin manifests becomes a requirement.

## 7. Unrelated real-workspace failures

The Root-H session reports that the former stale source-boundary failure is removed and three unrelated pre-existing verifier failures remain.

Root H is not authorized to repair those independent failures under this closure.

## 8. Final closure

```
ROOT_H_WORKSPACE_AUTHORITY_VERIFIER_STATUS=INTEGRATION_READY

ROOT_H_TECHNICAL_BLOCKERS_REMAINING=NONE
ROOT_H_GOVERNANCE_BLOCKERS_REMAINING=NONE

NEXT_ACTION_REQUIRES_SEPARATE_OWNER_AUTHORIZATION=true
```

This closure authorizes none of:

- merge to canonical main;
- Gate promotion;
- provider/model activity;
- protected-media execution;
- production execution/export.

Any integration/merge decision remains a separate owner action.
