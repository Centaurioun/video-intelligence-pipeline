# P2 — Functional-Handoff Factual-Correction Audit (READ-ONLY lane)

| Field | Value |
| --- | --- |
| Lane | P2 (functional-handoff factual-correction audit) |
| Mode | READ-ONLY. No file in the three target repos was created, modified, or deleted except this memo. No git writes. No subagents. |
| Target | `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` in `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` |
| Accepted evidence head | `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (worktree HEAD; only untracked `docs/gate3/` differs from the commit) |
| Accepted functional code SHA | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| Base code SHA | `d36765212ecb34e0aa7565998b47969a2253d67e` |
| Line numbers | Refer to the file **at `dadbcfc`** (byte-identical to the on-disk tracked file, `git status` clean apart from `?? docs/gate3/`) |
| Method | `git show` of the target and its history, `git show --stat`, `git grep -c "def test_"`, direct `shasum -a 256` of the untracked artifacts, reads of `src/gate3/runmanifest.py`, `src/gate3/receipt.py`, `src/gate3/lease.py`, `scripts/run-gate3-suite.sh`, `scripts/make-gate3-receipt.py`, `scripts/verify-gate3.py`, and the `.gate3-artifacts` chain summaries |

## Verdict summary

| Item | Claim under test | Verdict | Needs doc edit? |
| --- | --- | --- | --- |
| F-6a | §6 `verification-report.json 3716a3e3…` is a misattributed/duplicated digest | **REFUTED** — `3716a3e3…` *is* the handoff-run `verification-report.json` digest; the ledger's explanation is wrong | No value change; provenance note only (folded into P2-C2) |
| F-6b | §3 R1 says `dde6045` introduced "6 controls" | **NOT PRESENT IN THE ACCEPTED HANDOFF** — dadbcfc says 7 (correct for `1eddef9`); "6 controls" lives only in the `dde6045` commit message and the superseded `f8b031d` handoff revision | No |
| F-6c | §6 step 5 is reproducible as written | **CONFIRMED DEFECT** — HEAD-bound; not reproducible at the docs-only evidence head | Yes → **P2-C1** |
| F-6d | §6 does not qualify digest stability | **CONFIRMED DEFECT** — 1 of 8 deterministic, 7 attempt/HEAD-dependent | Yes → **P2-C2** |
| Item 5 | Full-file scan | **ONE additional defect** — plan citation range off by one | Yes → **P2-C3** |

---

## P2-C1 (F-6c) — §6 step-5/step-2 command is HEAD-bound and not reproducible at the evidence head

**Current lines 207–209** (exact):

```
| 5 | `python3 scripts/make-gate3-receipt.py --candidate-sha 1eddef9… --passed 97` | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` |

Skip-count note: the pre-existing conditional control
```

**Replacement (exact):**

```
| 5 | `python3 scripts/make-gate3-receipt.py --candidate-sha 1eddef9… --passed 97` | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` |

**Reproducibility precondition (rows 2 and 5).** `scripts/run-gate3-suite.sh:61-62` records
`candidate_revision = git rev-parse HEAD` in the run manifest, and `make-gate3-receipt.py` binds
`--candidate-sha` against that persisted value. Rows 2 and 5 are therefore reproducible only with the
worktree HEAD at `FINAL_FUNCTIONAL_CODE_SHA` `1eddef9…` (e.g. a detached `1eddef9` worktree). At the
docs-only evidence head `dadbcfc`, the same step-5 command returns `m3_would_be_claimable: false`,
`m3_blocked_by: CANDIDATE_IDENTITY_UNBOUND`,
`evidence_errors: ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]`. The `true`/`null`/`[]` result reported above
is unchanged; it is the result obtained at `1eddef9`.

Skip-count note: the pre-existing conditional control
```

**Evidence.**
* `scripts/run-gate3-suite.sh:61-62`: `_revision=subprocess.run(['git','rev-parse','HEAD'],…)` → `candidate_revision=…`; `:90` writes it into `tool_runtime_observations.candidate_revision` and `input_revision_refs=[candidate_revision]`.
* `scripts/make-gate3-receipt.py:~42`: `manifest_identity_errors(doc, candidate_sha=args.candidate_sha, expected_verifier_attempt_id=None)` refuses a candidate not present in the manifest.
* On-disk `docs/gate3/run-manifest.json` today (HEAD `dadbcfc`): `input_revision_refs ['dadbcfc4be1f397e5966fd8e8d68a079d93c67b1']`, `tool_runtime_observations.candidate_revision dadbcfc…`.
* On-disk `docs/gate3/evidence/receipt.json` today: `candidate_sha 1eddef9…`, `m3_would_be_claimable false`, `m3_blocked_by "CANDIDATE_IDENTITY_UNBOUND"`, `evidence_errors ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]`.
* Independent confirmation: reconciliation ledger finding 1 and lane G §11 (root reproduced `true`/`null`/`[]` only in a detached `1eddef9` worktree).
* This changes no reported result; it only makes step 5 (and §8.2, which reports the same artifact) executable by a re-runner.

## P2-C2 (F-6a + F-6d) — §6 digest list is an unqualified handoff-run snapshot

**Current lines 215–223** (exact):

```
Authoritative durable evidence (local-only by frozen convention; digests recorded here):
`docs/gate3/run-manifest.json` `4efcc576…`;
`docs/gate3/evidence/receipt.json` `14331157…`;
`docs/gate3/evidence/module-execution-records.json` `2a468e30…`;
`docs/gate3/evidence/lease-evidence.json` `8a8b8b69…`;
`docs/gate3/evidence/verification-report.json` `3716a3e3…`;
`docs/gate3/evidence/container-measurement.json` `86dd06c5…`;
`docs/gate3/evidence/discriminating-vfr-report.json` `5b644810…`;
`docs/gate3/implementation-receipt.md` `221389e2…`.
```

**Replacement (exact; digest values unchanged):**

```
Authoritative durable evidence (local-only by frozen convention; the digests below are the
handoff-run (`1eddef9`) snapshot sha256 values of the untracked `docs/gate3/**` files):
`docs/gate3/run-manifest.json` `4efcc576…`;
`docs/gate3/evidence/receipt.json` `14331157…`;
`docs/gate3/evidence/module-execution-records.json` `2a468e30…`;
`docs/gate3/evidence/lease-evidence.json` `8a8b8b69…`;
`docs/gate3/evidence/verification-report.json` `3716a3e3…`;
`docs/gate3/evidence/container-measurement.json` `86dd06c5…`;
`docs/gate3/evidence/discriminating-vfr-report.json` `5b644810…`;
`docs/gate3/implementation-receipt.md` `221389e2…`.

Digest stability (recorded; not a replay guarantee). Only `container-measurement.json` `86dd06c5…` is
deterministic: it is the pure `cfr_4s_shape` structural measurement (`receipt.measurement_record`)
with no attempt identity, and a later suite run reproduced the same `86dd06c5…` byte-for-byte. The
other seven are attempt- or HEAD-dependent and are overwritten in place by every later
suite/receipt/verifier run, so they are not reproducible from the current untracked directory:
`run-manifest.json` (generated `attempt_id` plus `git rev-parse HEAD`), `module-execution-records.json`
(attempt-bound `record_digest`s plus per-module stdout hashes), `lease-evidence.json` (wall-clock/disk
observations), `verification-report.json` (verifier attempt identity; also rewritten by
`scripts/verify-gate3.py` and by `make-gate3-receipt.py`), `receipt.json` (bound attempt/attestation
digests), `discriminating-vfr-report.json` (`verifier_attempt_id`), and `implementation-receipt.md`
(renders the receipt outcome). `verification-report.json` `3716a3e3…` is the handoff-run digest bound
as `verifier_report_digest` in the handoff-run receipt `14331157…`; it is a distinct value from
`container-measurement.json` `86dd06c5…`.
```

### F-6a evidence — the ledger's provenance-error finding is REFUTED (do not "fix" the digest)

1. `3716a3e3c8bdb31f89d0e9e789e611bcd32ce508d50df8604c4dbc5426824389` **is bound to `verification-report.json`** by the *pre-run* authoritative receipt `docs/gate3/evidence/receipt.json` sha256 `1433115767974dbf3a7307ac6aaf812f2c498db19da4e9db633fb790463fbd27` (the receipt digest the handoff itself cites). Lane F (`F-receipt-terminal-artifact.md:169`) records reading that then-on-disk receipt: `verifier_report_ref docs/gate3/evidence/verification-report.json` → `3716a3e3c8bdb31f89d0e9e789e611bcd32ce508d50df8604c4dbc5426824389`, with `container_measurement_ref` on the next row → `86dd06c502017d826a05ab566bf12f925a1d8b70892d202e29932d5de07fe246`. Two distinct fields, two distinct digests.
2. Mechanism in code (`scripts/make-gate3-receipt.py`, final `with scratch_dir('receipt-media')` block): the CLI calls `run_verification(evidence_dir=str(e), …)`, which **writes** `docs/gate3/evidence/verification-report.json`, then calls `build_receipt(…, verifier_report_path=str(e/'verification-report.json'), …)`, which digests that just-written file (`receipt.py` `dig()` at `:339-341`). So the handoff-run receipt's `verifier_report_digest` *is* the handoff-run `verification-report.json` digest. `container-measurement.json` is written separately from `measurement_record(m)` of the `cfr_4s_shape` fixture.
3. Therefore the reconciliation ledger's finding 7 wording — "`3716a3e3…` is the `container-measurement.json` value already listed in the same sentence, which is listed twice under two names" — is **factually wrong**: `container-measurement.json` is `86dd06c5…`, not `3716a3e3…`.
4. Why it cannot be recomputed now: `docs/gate3/**` is untracked (no git blob), and `verification-report.json` is rewritten by every `verify-gate3.py` / `make-gate3-receipt.py` / suite run. Current on-disk value is `72ac6fcedcb18507fc4a056570d23d44df1bcf00f11bb7647acace5a9bb3fe36`; lane A saw `e8629ccd…`, lane G `2072f828…`, lane H `df5d1427…`/`72ac6fce…`. No file on disk or in `.gate3-artifacts/` carries prefix `3716a3e3` (`find … -exec shasum` sweep). Classification: **CORROBORATED by a durable observation, not independently recomputable.** Recommendation: keep `3716a3e3…`; do **not** invent a replacement and do **not** demote it to `NOT_OBSERVED` (it was observed, and the receipt binding is durable evidence).
5. `container-measurement.json` `86dd06c5…` **is** independently verified: `shasum -a 256 docs/gate3/evidence/container-measurement.json` → `86dd06c502017d826a05ab566bf12f925a1d8b70892d202e29932d5de07fe246`. Its content is purely structural (`media_timescale 25`, `pts_ticks [0,13,25,38,50,63,75,88]`, `source_bytes_sha256 56ab06f3…`, no attempt/timestamp), and `receipt.measurement_record` (`src/gate3/receipt.py:24`) emits only those eight fields — deterministic by construction.

### F-6d evidence — deterministic vs attempt-dependent (1 vs 7)

| # | Recorded digest | Determinism | Cause |
| --- | --- | --- | --- |
| 1 | `run-manifest.json` `4efcc576…` | attempt/HEAD-dependent | `runmanifest.generate_attempt_id` (`:56-58`: `strftime`+`pid`+`secrets.token_hex`), `input_revision_refs`/`candidate_revision` from `git rev-parse HEAD` (`run-gate3-suite.sh:61-62,90`) |
| 2 | `receipt.json` `14331157…` | attempt-dependent | binds `module_execution_digest`, `resource_evidence_digest`, `verifier_report_digest`, `verifier_attestation_id`, attempt identity |
| 3 | `module-execution-records.json` `2a468e30…` | attempt-dependent | `record_digest` binds `attempt_id` (`runmanifest.py:171-176,193`); records carry per-module `stdout_sha256`/`stderr_sha256` of unittest output (elapsed-time text) |
| 4 | `lease-evidence.json` `8a8b8b69…` | attempt-dependent | `Lease.evidence` (`lease.py:168-177`): `observed_wall_clock_seconds`, `observed_peak_disk_mib`, `owner_pid`, `phase_windows` durations |
| 5 | `verification-report.json` `3716a3e3…` | attempt-dependent | `attestation.verifier_attempt_id` / `attestation_id` per run (observed values differ across runs: `vatt_267a6e35d8e00e0e`, `att-root-recon-F1`); file also rewritten by the verifier and the receipt CLI |
| 6 | `container-measurement.json` `86dd06c5…` | **DETERMINISTIC** | `receipt.measurement_record` over a fixed `cfr_4s_shape` fixture; no attempt/timestamp fields; unchanged across the handoff run and later runs |
| 7 | `discriminating-vfr-report.json` `5b644810…` | attempt-dependent | top-level `verifier_attempt_id` (currently `attempt-20260915T155321Z-72496-aee02b1ed6a4ab72`) |
| 8 | `implementation-receipt.md` `221389e2…` | attempt-dependent | rendered from the receipt outcome (`m3_would_be_claimable` / `blocked_by`), which is itself attempt/HEAD-bound |

Observed drift (lane G §12 before→after, plus my own reads): `run-manifest 4efcc576…→7131edbf…`, `module-execution-records 2a468e30…→e286227d…`, `lease-evidence 8a8b8b69…→ce6177e8…`, `receipt 14331157…→c82aa7da…`, `discriminating-vfr-report 5b644810…→00b6eded…`, `implementation-receipt 221389e2…→dbb527f9…`, `container-measurement 86dd06c5…→86dd06c5…` (**unchanged**). At the time of this audit only `container-measurement.json` of the eight still matches its recorded value.

## P2-C3 (item 5) — §3 R1 plan citation range excludes the cited predicate

**Current line 81** (exact; inside the R1 "Corroborating authority" bullet):

```
  `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:6484-6486` itself specifies
```

**Replacement (exact):**

```
  `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:6484-6487` itself specifies
```

**Evidence.** At both `d367652` and `1eddef9` (`git show <sha>:docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`):

```
6484:     def resolve_output_frame(self, out: dict, output_tick: int) -> dict:
6485:         for s in out["segments"]:
6486:             lo, hi = s["rendered"]
6487:             if lo <= output_tick < hi:
```

The predicate `if lo <= output_tick < hi:` is line **6487**, outside the cited `6484-6486`. Minimal fix is the range only; the claim itself is true.

---

## Item 5 — other statements checked (no correction required)

Verified true at `dadbcfc` / `1eddef9`, with evidence:

* §1 all SHAs resolve (`96b1ba41…`, `b9745821…`, `c9261951…`, `d3676521…`, `edd47326…`); branch point is the merge-base; the planning commits are **not** ancestors of `d367652` (`git merge-base --is-ancestor` → 1); candidate is **75** commits after the branch point (`git rev-list --count`); `edd4732` is the tip of `experiment/gate3-authority-protocol-v1`; `git diff --name-status d367652 edd4732` = docs only.
* §1 `ROOT_ADJUDICATION.md` is absent at `1eddef9` and present at `edd4732` (exactly as stated).
* §2 `.gate3-artifacts/` is git-ignored (`.gitignore:48`); `docs/gate3/` is untracked, not ignored — matching the "deliberately kept untracked" wording.
* §3 R1 `placement.py:12` does raise on any `endpoint_semantics != "half_open"`; `placement.py:33-45` documents `[0,100)/[100,200)` adjacency; `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:21` = `- T1 half-open interval/tail rule;`; `plan.py:38-45` warns an id-only internal representation makes FR-13 vacuous. The "7 controls", "RED … 4 failures", "4/7 boundary controls fail" claims are arithmetically correct: at `1eddef9` the file has 7 `def test_`, and under inclusive `lo <= frame <= hi` exactly 4 fail (`interior_coordinates` frame 100, `shared_boundary_tick`, `final_exclusive_end`, `single_placement`).
* §3 R2a: `run-gate3-suite.sh:52` `ev=lease.evidence()` is dedented outside the `with lease:` block.
* §4: `base_code_sha` is a real harness field (`functional_prototype.py:104,318,530`), and all four chain summaries bind `base_code_sha = 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` with the stated attempt ids (`att-F1-real`, `att-F2-vfr`, `att-F2-multi`, `att-F3-rerun`). F1: 26/26 observed checks true, 23 required, refined `(1024,16384)` = 1.0 s, reverse tick 0 → `[1024,16384]`/`p1`, envelope `755ada52…`, verifier `AGREE/PASS`, plan `export_eligible=false`. F2b: refined `(1024,10240)`/`(15360,24576)`, placements `[0,9216)`/`[9216,18432)`, reverse `p1→[1024,10240]`, `p2→[15360,24576]`, probe `1.200000` s. F2a: PTS `(0,40,80,160,280)` at `1/1000`, refined `(0,160)`, `vfr="true"`, `discriminating_vfr_verified=true`. F3: source/rendered bytes identical to F1, fresh attempt id.
* §5/§6 counts: `d367652` = 95 modules / 870 tests; `1eddef9` = 97 modules / 888 tests (11 runner + 7 boundary = 18 new); 5 changed paths `d367652..dadbcfc`; contract blob `c0b665d7…` unchanged (lane A independently confirms).
* §6 row 5's *reported values* are correct for the `1eddef9` run (root reproduced them there); only the precondition is missing (P2-C1).
* §7 media digests: independently recomputed — F1-real source `a9fc788b…`, rendered `8343db06…`; F2-multi source `a9fc788b…`, rendered `3bc2862d…`; F2-vfr container `56bbe0b4…`; F3-rerun identical to F1. All four match the table.
* §9 `production_renderer_selected` = `false` (8 occurrences in `.gate3-artifacts`).

Recorded observations that are **not** defects and get **no** edit:

* **OBS-1 (F-6b context).** The string "6 controls" does not occur in the accepted handoff. At `dadbcfc`, §3 R1 (lines 91, 192) says **7**, which is correct for `1eddef9`. The boundary file has **6** `def test_` at `dde6045` and **7** at `1eddef9`/`dadbcfc` — the 7th, `test_any_non_half_open_endpoint_semantics_is_refused`, was added by `1eddef9`. "6 controls" survives only in the `dde6045` commit message and in the superseded `f8b031d` handoff revision. A docs-only commit cannot rewrite a commit message; no handoff change is warranted.
* **OBS-2.** §3 R3 "five non-blocking corrections" names 3 integrated + 1 declined; the 5th is the `1eddef9` commit message's "Test quality" group, unnamed in the handoff. This is a summarization gap corroborated by durable commit metadata, not a false statement; no edit proposed.
* **OBS-3.** §3 R1 "59 focused adjacent tests" is not reproducible as a defined set (the author's scope for "adjacent" is unstated). Not flagged as wrong.
* **OBS-4.** §6 row 2 wall/disk values (`12.16` s, `2.70` MiB) are run-scoped and were not recomputable (the handoff-run `lease-evidence.json` is overwritten). Recorded, not corrected.

## Constraint compliance

* No code, test, schema, or contract change proposed; no change to `GATE3_FUNCTIONAL_PROTOTYPE_PASS`, the disposition, or any historical conclusion.
* No wholesale rewrite: three surgical edits (P2-C1, P2-C2, P2-C3), one of which (P2-C2) preserves all eight digest values verbatim.
* Accepted-evidence-head semantics preserved: these corrections belong in a **new docs-only commit on top of `dadbcfc`**; the original acceptance remains recorded at `dadbcfc`. No digest or result is invented.

## Corrections (one line each)

* P2-C1 (§6, after line 207): add the HEAD==`1eddef9` reproducibility precondition for rows 2 and 5; reported `true`/`null`/`[]` unchanged.
* P2-C2 (§6, line 215 lead-in + note after line 223): state that the eight digests are handoff-run snapshot values of untracked files; only `container-measurement.json` `86dd06c5…` is deterministic, the other seven are attempt/HEAD-dependent and non-replay-stable; `verification-report.json` `3716a3e3…` is the handoff-run verifier-report digest, not a container-measurement duplicate.
* P2-C3 (§3 R1, line 81): plan citation `…:6484-6486` → `…:6484-6487` (the predicate is line 6487).

LANE_P2_RESULT: 3
