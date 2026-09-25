# E2 query + candidate universe binding
BASE_SHA=288ecaa90768832ffe2b05983b5be75b08937a67
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=3
ATTEMPTS_TOTAL=80 REFUSED_TYPED=55 ACCEPTED=25 RAW_EXCEPTIONS=0

Environment: `.venv-gate1/bin/python` (CPython 3.14.7); probes under `/tmp/e2/`
(read-only lane; this memo is the only in-repo write this lane performed).
Every run root was produced by `gate1.control.run_synthetic`, then artifacts were
rewritten with canonical bytes, `artifact_manifest.json` entry digests were
recomputed for every rewritten artifact, and
`evaluation_envelope.json.ranking_artifact_digest` was recomputed whenever
`ranked_outputs.jsonl` changed. No attempt was refused by the digest layer alone:
the `P2-noop-rewrite` control (every artifact rewritten, every digest recomputed)
still verifies, so the harness rewrite path is digest-neutral.

## QUERY_UNIVERSE_ATTACKS
29 attempts (Q1–Q22, D1–D3, D5–D6, T8, T10). 20 refused typed, 9 accepted.

| ID | Attack | Result | Code |
|---|---|---|---|
| Q1 | q2→q9 relabel of ranking_inputs+ranked_outputs, comparison frozen | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q2 | q2→q9 relabel **including comparison.query_ids** | **ACCEPTED** | — |
| Q3 | drop q2 rows from both ranking artifacts, comparison keeps q2 | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q4 | add foreign q9 rows to both ranking artifacts | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q5 | add q9 to comparison.query_ids **and** both ranking artifacts | **ACCEPTED** | — |
| Q6 | duplicate q1 ranking rows in both artifacts | REFUSED_TYPED | DUPLICATE_RANKING_ROW |
| Q7 | duplicate q1 inside comparison.query_ids | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| Q8 | reverse comparison.query_ids order (set-identical) | **ACCEPTED** | — (see FALSIFIED) |
| Q9 | reverse JSONL row order in both ranking artifacts | **ACCEPTED** | — (stream order non-material) |
| Q10 | narrow comparison.query_ids to [q1], rankings keep q2 | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q11 | widen comparison.query_ids to [q1,q2,q3], rankings keep q1,q2 | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q12 | drop q2 from ranking_inputs only | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q13 | add q9 to ranked_outputs only | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q14 | duplicate a ranked_outputs row only | REFUSED_TYPED | DUPLICATE_RANKING_ROW |
| Q15 | envelope query_refs declares foreign q9 | REFUSED_TYPED | INVALID_TYPED_REFERENCE |
| Q16 | envelope query_refs declares exactly {q1,q2} | ACCEPTED | — (legitimate positive) |
| Q17 | comparison NFD "qe◌́" vs ranking NFC "qé" (unicode-equivalent mismatch) | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| Q18 | consistent NFD relabel of q2 across comparison and rankings | **ACCEPTED** | — (E2-3 class) |
| Q19 | empty-string query id in comparison + rankings | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| Q20 | empty-string query id in rankings only | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| Q21 | 100 000-character query id, consistent everywhere | **ACCEPTED** | — (no length bound; FALSIFIED) |
| Q22 | empty comparison.query_ids | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| D1 | envelope query_refs = [q1,q1,q2] (set-equal, cardinality-different) | **ACCEPTED** | — (E2-2) |
| D2 | envelope query_refs = [] | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| D3 | envelope query_refs is a scalar object, not an array | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| D5 | raw ranking_inputs JSONL row with a duplicated `scores` key | REFUSED_TYPED | NON_CANONICAL_ARTIFACT_BYTES |
| D6 | comparison.query_ids contains an integer | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| T8 | query id carrying a NUL byte, consistent everywhere | ACCEPTED | — (no material claim) |
| T10 | comparison.query_ids is a bare string | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |

False claims certified by the accepted cases:
* Q2/Q5/Q18/Q21 falsify "the declared query universe is the requester's
  preregistered universe": the verified root reports SUCCEEDED/VALID/PASS while
  `comparison.json` declares q9 (or a 100 000-char id / NFD id) where the request
  declared q2. See E2-3.
* D1 falsifies "the envelope's declared query surface is exactly the frozen
  universe with no duplicate declaration" (E2-2).
* Q8/Q9/T8 certify no ordering/codepoint claim that any artifact consumes; they
  are listed under FALSIFIED_HYPOTHESES.

## CANDIDATE_UNIVERSE_ATTACKS
25 attempts (C1–C20, D4, D7–D9, EV-top1-distortion). 15 refused typed, 10 accepted.

| ID | Attack | Result | Code |
|---|---|---|---|
| C1 | c3→c9 relabel of candidate_outputs + ranking scores + rankings, comparison frozen | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C2 | same relabel **including comparison.candidate_ids** | **ACCEPTED** | — (E2-3) |
| C3 | drop c3 from candidate_outputs + rankings, comparison keeps c3 | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C4 | drop c3 everywhere **including comparison.candidate_ids** | **ACCEPTED** | — (E2-3) |
| C5 | add ghost c9 to comparison + candidate_outputs + all ranking scores | **ACCEPTED** | — (E2-3) |
| C6 | add ghost c9 to candidate_outputs only | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C7 | duplicate a candidate_outputs row | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C8 | duplicate c1 inside comparison.candidate_ids | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| C9 | comparison declares c3, candidate_outputs omits it | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C10 | candidate_outputs declares c9 absent from comparison | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C11 | a ranking scores/ranks c9 absent from comparison | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| **C12** | **c3 stays in comparison + candidate_outputs but is omitted from every ranking** | **ACCEPTED** | — (**E2-1**) |
| **C13** | **c3 omitted from a single (arm-a,q1) ranking scores + ranking row** | **ACCEPTED** | — (**E2-1**) |
| C14 | c3 removed from ranked_outputs ranking only (scores keep it) | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C15 | swap c3→c9 in ranking scores + rankings only | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| C16 | empty comparison.candidate_ids | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| C17 | empty-string candidate id everywhere | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| C18 | query id "q1" reused as a candidate id everywhere | **ACCEPTED** | — (opaque strings; E2-3) |
| C19 | non-string (integer) candidate id | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| C20 | 100 000-character candidate id, consistent everywhere | **ACCEPTED** | — (no length bound) |
| D4 | ranked_outputs ranking lists c1 twice | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| D7 | comparison.candidate_ids contains `null` | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| **D8** | **comparison + candidate_outputs declare c9; no ranking ever scores c9** | **ACCEPTED** | — (**E2-1**) |
| **D9** | **declared universe [c1,c2,c3,c9] but every ranking covers [c1,c2,c3]** | **ACCEPTED** | — (**E2-1**) |
| **EV-top1** | **single row loses the top-1 candidate (c3), envelope digest repaired** | **ACCEPTED** | — (**E2-1**, rank distortion) |

False claims certified by the accepted cases:
* C12/C13/D8/D9/EV-top1 certify "the sealed ranking artifacts rank the frozen
  preregistered candidate universe". They do not: `comparison.candidate_ids` and
  `candidate_outputs.jsonl` still declare the omitted candidate, and the sealed
  ranking silently covers a strictly smaller universe. EV-top1 shows the
  distortion directly: `(arm-a,q1)` top-1 is `c2` in the verified root although
  the frozen universe and the honest run rank `c3` first (E2-1).
* C2/C4/C5/C18/C20 are the candidate-side instances of E2-3 (the authority
  `comparison.json` is itself rewritable).

## SELF_DECLARATION_ATTEMPTS
14 attempts (S1–S4, P1–P8, D10, D11). 10 refused typed, 4 accepted.

| ID | Attack | Result | Code |
|---|---|---|---|
| S1 | post-hoc rewrite of BOTH universes incl. comparison + envelope/manifest digests | **ACCEPTED** | — (E2-3) |
| S2 | relabel comparison.comparison_id only (envelope unchanged) | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| S3 | relabel comparison_id in comparison + envelope consistently | **ACCEPTED** | — (E2-3) |
| S4 | drop every arm-b ranking row (arm still declared) | REFUSED_TYPED | RECOMPUTATION_MISMATCH |
| P1 | `run_synthetic` spec: scores omit a declared candidate | REFUSED_TYPED | INVALID_RANKING_INPUT |
| P2 | `run_synthetic` spec: scores omit a declared query | REFUSED_TYPED | INVALID_RANKING_INPUT |
| P3 | `run_synthetic` spec: scores carry an undeclared candidate | REFUSED_TYPED | INVALID_RANKING_INPUT |
| P4 | spec with empty query universe | REFUSED_TYPED | INVALID_RANKING_INPUT |
| P5 | spec with empty candidate universe | REFUSED_TYPED | INVALID_RANKING_INPUT |
| P6 | spec without the `query_ids` key | REFUSED_TYPED | INVALID_SYNTHETIC_REQUEST |
| P7 | spec without the `candidate_ids` key | REFUSED_TYPED | INVALID_SYNTHETIC_REQUEST |
| P8 | spec declares an unscored candidate (`candidate_ids=[c1..c3,c9]`) | REFUSED_TYPED | INVALID_RANKING_INPUT |
| D10 | relabel envelope protocol_id only | ACCEPTED | — (no in-run comparator; observation) |
| D11 | swap candidate ids for query ids consistently across all four artifacts | ACCEPTED | — (E2-3 class, same as C18) |

Answers to the mission's self-declaration questions:
* **Does `run_synthetic` refuse a spec inconsistent with the frozen declaration?**
  Yes — P1–P8 all refuse typed. The producer's `RankingInput` enforces exact
  coverage (`set(row) == set(candidate_ids)`, `set(scores) == set(query_ids)`,
  `src/gate1/ranking.py:49-55`), and `run_synthetic` composes it.
* **Can a post-hoc consistent rewrite slip through?** Yes. S1 rewrites
  `comparison.json`, `candidate_outputs.jsonl`, `ranking_inputs.jsonl`,
  `ranked_outputs.jsonl`, the envelope `ranking_artifact_digest` and the manifest
  entry digests; `verify_run` returns SUCCEEDED/VALID/PASS. The authority the
  verifier reads (`verify.py:576-586`, `:614-620`) is itself one of the artifacts
  `load_closed_run` returns, so a "preregistration" that is rewritten together
  with its governed artifacts is undetectable. This is E2-3.
* D10 shows the envelope `protocol_id` has no in-run comparator at all today.

## CROSS_ARTIFACT_TYPE_CONFUSION
13 cross-artifact-type attempts, of which 12 belong to this section (T1–T7, T9,
T11–T14); 10 refused typed, 2 accepted. (T8, T10 are counted under
QUERY_UNIVERSE_ATTACKS; C19 under CANDIDATE_UNIVERSE_ATTACKS.)

| ID | Attack | Result | Code |
|---|---|---|---|
| T1 | `str` subclass with `__eq__ -> True` as duplicate query ids | REFUSED_TYPED | INVALID_RANKING_INPUT |
| T2 | `str` subclass with `__eq__ -> False`/`__hash__=id` as duplicate query ids | REFUSED_TYPED | INVALID_RANKING_INPUT |
| T3 | same subclass as duplicate candidate ids | REFUSED_TYPED | INVALID_RANKING_INPUT |
| T4 | reverse candidate_outputs row order | ACCEPTED | — (stream order; see FALSIFIED) |
| T5 | reverse comparison.candidate_ids order | ACCEPTED | — (order non-material today) |
| T6 | rename c3 to the evaluated unit id `u1` everywhere | REFUSED_TYPED | LABEL_FIREWALL_VIOLATION |
| T7 | rename q2 to the evaluated unit id `u1` everywhere | REFUSED_TYPED | LABEL_FIREWALL_VIOLATION |
| T9 | whitespace-only candidate id everywhere | REFUSED_TYPED | INVALID_COMPARISON_CANDIDATES |
| T11 | comparison.candidate_ids is a bare string | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| T12 | a ranking_inputs `scores` value is a list | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| T13 | candidate_outputs row carries an extra key | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| T14 | comparison.json carries an undeclared `universe_digest` key | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |
| C19 | non-string candidate id (cross-ref, counted under CANDIDATE) | REFUSED_TYPED | INVALID_ARTIFACT_PAYLOAD |

No cross-artifact type confusion survived. Query-id-as-candidate-id (C18/D11) is
accepted because gate1 deliberately treats every identifier as an opaque string;
nothing distinguishes the two namespaces, so no false claim follows. T6/T7 show
that a universe id cannot smuggle the identity of an evaluated unit. T4/T5 show
array/stream order is not bound (no consumer; see FALSIFIED_HYPOTHESES).

## POSITIVE_CONTROLS
| Control | Result |
|---|---|
| Unmodified `run_synthetic` root re-verified by `verify_run` | ACCEPTED (SUCCEEDED/VALID/PASS) |
| No-op rewrite through the probe harness (manifest digests repaired) | ACCEPTED — proves refusals are semantic, not digest-layer |
| `treatment_axis=config_digest` round trip | ACCEPTED |
| `treatment_axis=canonical_representation_ref` round trip | ACCEPTED |
| `treatment_axis=requested_model` round trip | ACCEPTED |
| Envelope `query_refs` declaring exactly the frozen universe (Q16) | ACCEPTED |
| Baseline suite: `pytest tests/gate1/integration/test_synthetic_roundtrip.py tests/gate1/unit/test_framework_verifier.py tests/gate1/unit/test_comparison.py -q` | 200 passed |

## FALSIFIED_HYPOTHESES
1. "A q2→q9 relabel of `ranking_inputs`+`ranked_outputs` alone verifies."
   FALSIFIED (Q1), and identical for candidates (C1, C15) — the fix's stated
   closure holds.
2. "Drop / add a declared query in the ranking artifacts and verify."
   FALSIFIED (Q3, Q4, Q12, Q13); likewise candidate drop/add that leaves
   comparison alone (C3, C6, C9, C10, C11).
3. "The verifier derives the query population from `ranking_inputs.jsonl` (the
   artifact under check)." FALSIFIED: `declared_query_ids = universe["queries"]`
   comes from `comparison.json` (`verify.py:657`), and narrowing/widening only
   comparison refuses (Q10, Q11).
4. "Duplicate rows/ids collapse under a set comparison and survive."
   FALSIFIED for `comparison.query_ids`/`candidate_ids` (Q7, C8), for JSONL
   ranking rows (Q6, Q14, DUPLICATE_RANKING_ROW), for `candidate_outputs`
   (C7), for a duplicated `ranking` array element (D4) and for a duplicated raw
   JSON object key (D5, NON_CANONICAL_ARTIFACT_BYTES). The one surviving
   cardinality hole is the envelope `query_refs` set comparison (D1 → E2-2).
5. "The verifier binds the **full** candidate universe into every ranking."
   FALSIFIED (C12, C13, D8, D9, EV-top1) → E2-1.
6. "A `str` subclass can defeat the identity/uniqueness checks of the spec."
   FALSIFIED (T1–T3, all INVALID_RANKING_INPUT).
7. "Unicode NFC/NFD equivalence can smuggle a foreign id past the binding."
   FALSIFIED (Q17 refused; a *consistent* NFD relabel is only the E2-3 class,
   Q18).
8. "Empty / whitespace-only ids are accepted." FALSIFIED (Q19, Q20, Q22, C16,
   C17, T9, D6, D7).
9. "Universe arrays are order-bound (like `comparison.arm_ids`)."
   FALSIFIED for today's semantics: reversing `comparison.query_ids` (Q8),
   `comparison.candidate_ids` (T5) or the JSONL row order (Q9, T4) verifies, and
   `query_order` is computed at `verify.py:631` and never read. No artifact
   consumes universe order, so no false claim is certified; it is a dead-code /
   latent-intent smell, not a defect.
10. "Identifier length is bounded." FALSIFIED (Q21, C20 accepted; no maxLength).
11. "A very long / NUL-bearing id is rejected." FALSIFIED (Q21, C20, T8 accepted,
    consistently).
12. "`run_synthetic` accepts a spec whose scores do not cover the declared
    universes." FALSIFIED (P1–P8, INVALID_RANKING_INPUT); the producer contract
    (`ranking.py:49-55`) is *stricter* than the verifier's candidate check (E2-1).

## CONFIRMED_DEFECTS
### E2-1 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:695
- **INVARIANT_AT_RISK** — "The candidate universe is preregistration material …
  the verifier must bind `candidate_outputs` **and every ranking** to it"
  (`schemas/gate1/comparison.v1.json` description of `candidate_ids`), and the
  producer's own contract enforces exact coverage (`src/gate1/ranking.py:49-55`,
  `set(row) != set(self.candidate_ids)`). `verify_run` enforces only a **subset**
  relation for candidates in both directions, unlike the query check which is
  exact (`verify.py:673-679`: "the recorded query set must BE the preregistered
  set, not a subset"). So a ranking may silently omit a declared candidate.
- **REPRODUCTION** — `/tmp/e2/probe.py` C12/C13, `/tmp/e2/probe2.py` D8/D9,
  `/tmp/e2/probe4.py` (top-1 distortion):
  `E2_REPO=/tmp/e2/base-src E2_ROOTS=/tmp/e2/roots-base PYTHONDONTWRITEBYTECODE=1 .venv-gate1/bin/python /tmp/e2/probe.py`
  (then `/tmp/e2/probe2.py`, `/tmp/e2/probe4.py`). Each builds a real root with
  `run_synthetic`, removes a candidate from `ranking_inputs.jsonl[*].scores` and
  from `ranked_outputs.jsonl[*].ranking`, recomputes the envelope
  `ranking_artifact_digest` and repairs every `artifact_manifest.json` entry
  digest, then calls `verify_run`.
- **OBSERVED** — `verify_run` returns `SUCCEEDED/VALID/PASS`
  (`EV-C12`: `comparison.candidate_ids=["c1","c2","c3"]`,
  `candidate_outputs=["c1","c2","c3"]`, but
  `ranking_scores_keys=["c1","c2"]`, `ranked_candidates=["c1","c2"]`,
  `envelope_ranking_artifact_digest_matches=true`). `EV-D9`: universe
  `[c1,c2,c3,c9]`, every ranking covers `[c1,c2,c3]`, still PASS.
  `EV-top1-distortion`: honest `(arm-a,q1)` top-1 is `c3` (score 0.99); after
  dropping `c3` from that single row the verified root reports top-1 `c2` while
  `comparison` and `candidate_outputs` still declare `c3`.
- **EXPECTED** — `RECOMPUTATION_MISMATCH` (the candidate universe is not covered),
  i.e. `set(scores) == universe["candidates"]` for every `ranking_inputs` row and
  `set(ranking) == universe["candidates"]` for every `ranked_outputs` row.
- **SUGGESTED_BOUNDED_FIX** — in `verify.py` replace the two `- universe[...]`
  subset tests with exact-coverage tests mirroring the query block:
  `records = {str(c) for c in scores}` and `if records != universe["candidates"]:
  _fail("RECOMPUTATION_MISMATCH", "ranking_inputs.jsonl[i] does not score the
  frozen candidate universe (missing=…, foreign=…)")` (line 668-672), and the
  same for `row["ranking"]` (line 695-697). Schema `minProperties` stays as-is;
  no producer change (the producer is already exact).

### E2-2 | SEVERITY=MINOR | FILE=src/gate1/verify.py:720
- **INVARIANT_AT_RISK** — "A declared envelope query surface must agree with the
  preregistered universe" (`verify.py:714`) with the same identity/cardinality
  strictness the framework applies to the comparison itself, which explicitly
  refuses a duplicated query declaration (`verify.py:619-620`).
- **REPRODUCTION** — `/tmp/e2/probe2.py` D1:
  `E2_REPO=/tmp/e2/base-src E2_ROOTS=/tmp/e2/roots-base PYTHONDONTWRITEBYTECODE=1 .venv-gate1/bin/python /tmp/e2/probe2.py`;
  set `evaluation_envelope.json.query_refs = [{"query_id":"q1"},
  {"query_id":"q1"},{"query_id":"q2"}]` on an otherwise unmodified root.
- **OBSERVED** — ACCEPTED; `named` is a `set`, so the duplicated declaration is
  collapsed and `named == set(universe["queries"])` holds. The same root with
  `query_refs = []` is refused (D2), so only duplication is unguarded.
- **EXPECTED** — refusal of a duplicated `query_refs` entry (a 3-entry surface
  for a 2-query frozen universe is not "exactly the preregistered universe").
- **SUGGESTED_BOUNDED_FIX** — at `verify.py:720-725`, in addition to the set
  comparison, require `len(envelope_queries) == len(universe["queries"])` and
  reject a repeated `query_id` while building `named` (mirror the
  duplicate-query refusal at lines 619-620).

### E2-3 | SEVERITY=MINOR | FILE=src/gate1/verify.py:654
- **INVARIANT_AT_RISK** — the code claims the authority population is "the
  PREREGISTERED comparison contract, **never the artifact under check**"
  (`verify.py:654-656`). In fact `comparison.json` is an artifact of the run
  returned by `load_closed_run`, and nothing binds it to the request that
  produced the run. A consistent rewrite of `comparison.json` +
  `candidate_outputs.jsonl` + `ranking_inputs.jsonl` + `ranked_outputs.jsonl`
  (+ envelope `ranking_artifact_digest` + manifest entry digests) therefore
  redefines the "frozen" universes and still verifies. The J2-R2 closure is
  scoped to rewrites that leave `comparison.json` untouched.
- **REPRODUCTION** — `/tmp/e2/probe.py` S1/Q2/Q5/C2/C4/C5/C18/C20 and
  `/tmp/e2/probe2.py` D11:
  `E2_REPO=/tmp/e2/base-src E2_ROOTS=/tmp/e2/roots-base PYTHONDONTWRITEBYTECODE=1 .venv-gate1/bin/python /tmp/e2/probe.py`.
  S1 relabels queries `q2→q9` and candidates `c3→c9` in all four artifacts and
  repairs both digest layers.
- **OBSERVED** — ACCEPTED (SUCCEEDED/VALID/PASS) for every variant; e.g. the
  verified root declares `query_ids=[q1,q9]` / `candidate_ids=[c1,c2,c9]`
  although the request declared `[q1,q2]` / `[c1,c2,c3]`. `run_synthetic` itself
  never produces such a root (P1–P8 refuse typed), so this is a post-hoc rewrite
  surface, not a producer bug. No external anchor exists: `verify_run(root)`
  takes no expected-preregistration input and the registry contains no request
  artifact.
- **EXPECTED** — either the verified run is bound to the requester's declared
  universes, or the framework states plainly that it certifies only *internal
  coherence with the run's own `comparison.json`*, not preregistration
  authenticity.
- **SUGGESTED_BOUNDED_FIX** — no in-root fix is possible (every in-root commitment
  is rewritable together). Bounded options: (a) add an out-of-band anchor —
  `verify_run(root, expected_request_digest: str | None = None)` comparing
  `sha256_hex` of the canonical request projection
  `{comparison_id, protocol_id, arm_ids, query_ids, candidate_ids, treatment,
  pinned_controls}` against a digest recorded in `result.json`; and (b) until
  then, correct the `verify.py:654` comment and the J2-R2 claim so "preregistered"
  is not read as request-bound.

## EVIDENCE
- Probe sources (lane-external, `/tmp` only): `/tmp/e2/harness.py`,
  `/tmp/e2/probe.py`, `/tmp/e2/probe2.py`, `/tmp/e2/probe3.py`,
  `/tmp/e2/probe4.py`; machine-readable results in
  `/tmp/e2/results.json`, `/tmp/e2/results2.json`, `/tmp/e2/results3.json`,
  `/tmp/e2/results4.json`; base-tree run roots in `/tmp/e2/roots-base/`,
  worktree run roots in `/tmp/e2/roots-wt/`.
- **BASE_SHA pinning.** A separate lane modified the shared worktree's
  `src/gate1/verify.py` during this lane (hunks at lines 760-784, inside
  `_verify_envelope_references` only; none of the lines this memo cites). To
  remove any doubt, the exact base tree was materialized with
  `git archive 288ecaa90768832ffe2b05983b5be75b08937a67 | tar -x -C /tmp/e2/base-src`,
  and the complete probe set was run twice: once against the pristine base tree
  (`E2_REPO=/tmp/e2/base-src E2_ROOTS=/tmp/e2/roots-base`) and once against the
  current worktree (`E2_ROOTS=/tmp/e2/roots-wt`). All four result documents are
  byte-identical (`diff /tmp/e2/base-results*.json /tmp/e2/results*.json` →
  `identical`), i.e. the concurrent envelope-ref change at lines 760+ does not
  affect any finding here. Base `verify.py` sha256
  `a48a0f11a23eb9551ea693feb6a730161984b5ee38c99abff329e0f754c4c46d`.
- Commands (authoritative base-SHA-tree form; the worktree form drops the two
  `E2_*` variables):
  `E2_REPO=/tmp/e2/base-src E2_ROOTS=/tmp/e2/roots-base PYTHONDONTWRITEBYTECODE=1 .venv-gate1/bin/python /tmp/e2/probe.py`
  → `adaptive: {'REFUSED_TYPED': 30, 'ACCEPTED': 16}`,
  `producer: {'REFUSED_TYPED': 7}`, `subclass: {'REFUSED_TYPED': 3}`,
  `controls: {'ACCEPTED': 5}`.
  `…/probe2.py` → `cases: {'REFUSED_TYPED': 7, 'ACCEPTED': 5}`.
  `…/probe3.py` → `{'REFUSED_TYPED': 8, 'ACCEPTED': 3}`.
  `…/probe4.py` → `forged_verified.report = {execution_status: SUCCEEDED,
  validity: VALID, outcome: PASS, metric_value: 0.9}` with
  `top1_arm_a_q1: "c2"` against the honest `top1_arm_a_q1: "c3"` and
  `comparison_candidate_ids: ["c1","c2","c3"]`.
  Union tally: 80 attempts, 55 REFUSED_TYPED, 25 ACCEPTED, 0 RAW_EXCEPTION,
  0 HARNESS_ERROR. Full stdout: `/tmp/e2/base-run1.txt`,
  `/tmp/e2/base-run-probe2.txt`, `/tmp/e2/base-run-probe3.txt`,
  `/tmp/e2/base-run-probe4.txt`.
- Baseline: `PYTHONDONTWRITEBYTECODE=1
  PYTHONPATH=/tmp/e2/base-src/src:/tmp/e2/base-src/experiments
  .venv-gate1/bin/python -m pytest
  tests/gate1/integration/test_synthetic_roundtrip.py
  tests/gate1/unit/test_framework_verifier.py
  tests/gate1/unit/test_comparison.py -q -p no:cacheprovider` (run from the
  pristine base tree) → `200 passed`; the same selection also passes in the
  worktree.
- Source anchors: `src/gate1/verify.py:654-657` (authority claim),
  `:668-672` (candidate scores subset), `:673-679` (exact query set),
  `:695-697` (candidate ranking subset), `:716-727` (envelope `query_refs`),
  `:631` (`query_order`, unused); `src/gate1/ranking.py:49-55` (producer's exact
  coverage contract); `schemas/gate1/comparison.v1.json` (`candidate_ids`
  description: "the verifier must bind candidate_outputs and every ranking to
  it").
- The probe harness's neutrality is itself measured: `P2-noop-rewrite` rewrites
  every artifact byte-for-byte (digests recomputed) and the root still verifies,
  so every refusal above is semantic and every acceptance is a real gap.
