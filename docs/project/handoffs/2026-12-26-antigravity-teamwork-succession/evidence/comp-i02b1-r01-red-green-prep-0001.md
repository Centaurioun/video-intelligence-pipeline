# COMP-I02B1-R01 regression and bounded execution preparation

**Authority:** VIP-COMPLETION-RUL-015  
**Parent candidate:** `e1f41b043b684b537605b9bd81bc954fb0f5770e`  
**Candidate branch:** `codex/comp-i02b1-r01`  
**Worktree:** `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b1-r01`

## Candidate and exact paths

The clean I02A parent was checked out into an isolated new worktree. The two RUL-014 source blobs were transferred from RC03 as the starting point:

- `src/vip_fvs/personal_library_inventory.py`: original blob `c089edb19ecfac76fee9d1351b2fcd38340fa29f`.
- `tests/vip_fvs/unit/test_personal_library_inventory.py`: original blob `1334948d3eea03aac2ff8d6ab587d923163d9d3a`; prepared test blob `920e41e02c5900a285127fad7bfd2404b435094d`.

Only these two authorized paths are present as untracked files; source remains the exact uncorrected RC03 transfer. No test or import was executed. No candidate commit has been made.

## Regression design

The new test creates two separate generated video files, writes identical bytes, and explicitly assigns the same nanosecond modification time to both. It checks equal size, mtime, SHA-256 and content ID; distinct occurrence and source-revision IDs; stable occurrence/content/revision IDs after a repeated scan with the prior snapshot; acceptance of the correct revision; and refusal when the first entry is rebound to the second occurrence. The existing source deterministically gives both entries the same revision ID and currently accepts the cross-occurrence rebind. The regression is source-level established; no runtime RED is claimed.

Independent read-only test-design review by `i02b1_packet_readonly_review` returned `ACCEPT`: the fixture and assertions are deterministic and cover each required invariant. Its earlier review asked for occurrence/content repeat-stability assertions; those assertions were added and the updated test was re-reviewed and accepted. It did not run tests or mutate files.

## Proposed narrow correction after authorized RED

The revision derivation will include the library namespace, the source occurrence ID, the existing digest, byte size and modification-time evidence, encoded unambiguously in the existing opaque `rev_` UUID5 domain without a new dependency. The occurrence ID must be computed before revision ID derivation. Both fresh reads and `verify_source_revision` must use the same occurrence-bound derivation. An unchanged-file cache hit must recompute the revision from its applicable occurrence identity rather than blindly reusing an ID produced under the legacy formula. Content ID derivation and advisory relocation behavior remain unchanged. A misleading rename test name may be corrected if needed while preserving its assertions.

No existing RC03 library state will be rewritten, reindexed, migrated, translated or treated as equivalent. A read-only compatibility dependency map remains to be completed before any persistent generation integration. Population of existing legacy IDs is `NOT_OBSERVED`.

## Proposed one-shot command envelopes (not run)

Both steps use the existing Python 3.13.18 and pytest 8.3.3 environment, candidate-only source roots, `env -i`, `PYTHONNOUSERSITE=1`, bytecode disabled, pytest plugin autoload disabled, cache disabled, CPU 60 seconds per process, GNU timeout 115 seconds and 5 second termination escalation, and separate absent campaign-owned basetemp paths.

RED, before source correction:

```sh
WT=/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b1-r01
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
SCRATCH=/Users/yusuf/.codex/vip-autonomous-product-completion-01/i02b1-r01-red-0001
cd "$WT" || exit 1
/bin/zsh -c 'ulimit -t 60 || exit 1; exec /opt/homebrew/bin/timeout --signal=TERM --kill-after=5s 115s /usr/bin/env -i PATH=/opt/homebrew/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONNOUSERSITE=1 PYTHONPATH="$1/src:$1/experiments" "$2" -m pytest -q -p no:cacheprovider --basetemp="$3" "$1/tests/vip_fvs/unit/test_personal_library_inventory.py::test_duplicate_occurrences_have_distinct_stable_source_revisions"' i02b1-r01-red "$WT" "$PY" "$SCRATCH"
```

Expected RED is the targeted `source_revision_id !=` assertion, not collection or dependency failure. If it is not the intended behavioral failure, stop and preserve evidence; no automatic retry.

GREEN, after observing the intended RED and applying only the authorized correction:

```sh
WT=/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b1-r01
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
SCRATCH=/Users/yusuf/.codex/vip-autonomous-product-completion-01/i02b1-r01-green-0001
cd "$WT" || exit 1
/bin/zsh -c 'ulimit -t 60 || exit 1; exec /opt/homebrew/bin/timeout --signal=TERM --kill-after=5s 115s /usr/bin/env -i PATH=/opt/homebrew/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONNOUSERSITE=1 PYTHONPATH="$1/src:$1/experiments" "$2" -m pytest -q -p no:cacheprovider --basetemp="$3" "$1/tests/vip_fvs/unit/test_personal_library_inventory.py"' i02b1-r01-green "$WT" "$PY" "$SCRATCH"
```

Each attempt will use separate command/stdout/stderr files and record candidate identities before and after. Both test executions remain held pending explicit focused execution release. No test command above has been run.

## Read-only compatibility boundary observed

A targeted source search found that the RC03 `video_persistence.py` contains durable fields `occurrence_id` and `source_revision_id`, validates those binding fields and compares a saved binding revision to inventory entry `source_revision_id`. Main's existing FVS CLI/manifest code also consumes revision identifiers from separate existing domains. This establishes that identity derivation is a downstream compatibility concern, but does not establish active-state usage or affected population. A focused consumer map for persistence, manifests, indexes and saved references remains necessary before I02B2 integration. No compatibility mechanism is selected here.

## Release requested

Please authorize exactly one focused RED attempt with the command above against the uncorrected source, followed only after the intended RED by the narrow source correction and one bounded GREEN attempt using the exact inventory test selector above. No broader suite, media decoding, operational library access, network, model/provider operation, installation, migration, or external activation is requested.
