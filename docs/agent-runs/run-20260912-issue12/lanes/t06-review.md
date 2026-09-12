# T06 review memo

- Run/lane: `run-20260912-issue12/t06-review`
- Review branch: `agent/run-20260912-issue12/t06-review`
- Candidate: `db79be54ff907aa65823f05c278a22c3e46e62a5`
- Candidate implementation commit reviewed: `3babea3a01093762284fa35aaa6e7fcbbfcbf4d4`
- Base: `9f422de3c9a259050352b76ee04534453298c62f`
- Scope: review-only; no production/test changes made.

## Verification performed

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_arms.py -q` — **5 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **91 passed**.
- Diagnostic execution confirmed raw (rather than per-frame normalized) pooling for vectors `(3,0)` and `(0,1)`, and confirmed `foo_bar` remains one metadata token.
- The orchestrator preflight script was unavailable in this isolated worktree (`.agents/skills/.../preflight.py` is not present); the canonical checkout contains the script, but no repo files were changed to compensate.

## Findings

### 🔴 SPEC BLOCKER — frame vectors are not L2-normalized before pooling

`src/gate0/arms/semantic.py:74-101` collects each adapter vector and computes the arithmetic mean, then applies one L2 normalization to the mean. The T06 contract requires frame vectors to be L2-normalized individually, averaged by target slot, and then normalized again. With vectors `(3,0)` and `(0,1)`, the implementation emits the direction of `(3,1)`, whereas the required pooled direction is the normalized mean of `(1,0)` and `(0,1)` (`(1/sqrt(2), 1/sqrt(2))`). This changes ranking semantics and is load-bearing for the semantic arm. Add a focused test that distinguishes unequal input magnitudes, normalize each finite frame vector before appending, then preserve the final normalization and digest behavior.

### 🟡 SPEC ISSUE — metadata tokenizer treats underscore as a word character

`src/gate0/arms/metadata.py:10` splits on `[^\w]+`. Python Unicode `\w` includes underscore, but the contract says split on every nonletter/non-digit. Thus `foo_bar` becomes `{"foo_bar"}` instead of `{"foo", "bar"}`. Use an explicit Unicode letter/digit predicate (or a separator regex that treats `_` as punctuation) and add an underscore regression test. This can alter the metadata floor scores and therefore should be fixed before acceptance.

### 🟡 QUALITY/ROBUSTNESS — missing pixel payload can silently use a generic fake vector

`src/gate0/arms/semantic.py:74` passes `pixels_by_frame.get(...)`, which can be `None`, to `FakeEmbeddingAdapter`; `src/gate0/adapters/embedding.py:30-34` then falls back from the missing value to the generic `kind` key (`"pixels"`). A missing selected-frame payload therefore may be reported as a successful representation rather than a failed/status-only row. This is contrary to the no-silent-drop requirement for missing inputs. The seam should reject `None` as a missing input (or the caller should emit a named failure before invoking the adapter), with a regression test proving no generic fallback on absent frame bytes.

## Positive observations

- The semantic seam has no provider/network/model-loading path and tracks zero provider calls.
- Target rows are sorted by `(window_id, tick)` and accumulation is serial; successful records carry the required float64 little-endian digest descriptors.
- Zero/non-finite/failure paths omit `vector_digest`, and the focused plus current synthetic suite pass.

## Verdict

- **SPEC:** ❌ Not compliant due to the per-frame normalization blocker and tokenizer contract issue.
- **QUALITY:** ❌ Needs work; the existing tests do not detect unequal-magnitude pooling or missing-pixel fallback.
- **Disposition:** return to T06 implementer for one bounded remediation pass, then rerun focused T06 tests and scoped review.

## Compact handoff

`NEEDS_WORK | lane=t06-review | base=9f422de | candidate=db79be5 | memo=docs/agent-runs/run-20260912-issue12/lanes/t06-review.md | blockers=per-frame normalization before mean; tokenizer separator contract | additional=missing pixel silently falls back to generic fake vector | tests=5/5 focused, 91/91 synthetic`
