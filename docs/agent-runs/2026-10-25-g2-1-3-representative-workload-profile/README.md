# G2.1.3 — Representative Workload Profile: measurement-readiness packet

**Run ID:** `2026-10-25-g2-1-3-representative-workload-profile`
**Instance:** `VIP-WBS-G2-1-3-REPRESENTATIVE-WORKLOAD-PROFILE-20261025`
**Goal:** `VIP-WBS-G2-1-3-REPRESENTATIVE-WORKLOAD-PROFILE-20261025`
**Baseline:** `eaa90f3b984bae84f97f0cb229521378b24b7717` (branch `docs/g2-1-3-representative-workload-profile-20261025`)
**WBS target:** `G2.1.3 — Representative workload profile [P]` (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:178-181`)
**Write class:** documentation-only. No source, schema, test, WBS, frozen-contract, canonical-main, or Owner-backup change.
**Status:** `SPECIFIED_NOT_OBSERVED_FOR_REAL_SCOPE` — synthetic-scope contract is frozen and digest-bound; every real-archive value remains `NOT_OBSERVED`.
**Not a promotion:** nothing here promotes `BR-1`, Gate-2, production readiness, or a cache/queue/ANN mechanism. `BR-1` remains valid only for the frozen synthetic run (WBS:23).

---

## 1. What this packet is

A compact, executable workload specification and measurement-readiness packet for Gate-2 `G2.1.3`, built **only** from existing committed evidence: the PR #161 synthetic reliability run, the Gate-2 source/measurement contract, the Gate-2 readiness/errata artifacts, resource-policy-v5, and the WBS. It does not enumerate, probe, read, or infer real archive contents, and it invents no archive statistic.

It answers four questions:

1. What can Gate-2 legitimately claim today? (synthetic apparatus + frozen workload identity; `BR-1`; nothing about real media)
2. What would a *representative* workload require, field by field? (W0–W10 profile catalogue, metric/unit/acceptance contract)
3. What exactly is missing, and who must supply it? (gap register G-01…G-16, input template)
4. What should the WBS say after this? (keep `G2.1.3` `[ ]` with a PARTIAL annotation; `G2.2.2` stays NOT_READY)

## 2. Deliverables (this directory)

| File | Lines | Purpose |
| --- | --- | --- |
| [`G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md`](G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md) | 294 | **Main specification:** evidence matrix (VERIFIED / MEASURED-SYNTHETIC / OWNER-REPORTED / ASSUMED / NOT_OBSERVED), W0–W10 profile catalogue, metric/unit/acceptance table, failure classification, reproducibility requirements R1–R12, readiness gates M1–M5, subitem verdicts, prohibited architecture, verification record |
| [`G2_1_3_GAP_REGISTER.md`](G2_1_3_GAP_REGISTER.md) | 40 | 17 gaps with severity, blocked subitem/profile, required input, owner of that input, and closure evidence; dependency order |
| [`G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md`](G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md) | 55 | Verbatim recommended WBS replacement block (keep `G2.1.3` `[ ]`), adjacent-row guidance, explicitly-not-recommended list. **Recommendation only — the WBS is not modified by this PR.** |
| [`OBSERVATION_INPUT_TEMPLATE.md`](OBSERVATION_INPUT_TEMPLATE.md) | 178 | Owner-fillable recording form (blocks A–L) for the missing real-workload inputs, with fill rules (blank ≠ zero, units mandatory, cold/warm separated, quantile convention, operator-vs-agent-quota) |
| [`observation-input-template.yaml`](observation-input-template.yaml) | 140 | Machine-readable mirror of the same 117 field ids (12 top-level groups); every leaf `null` with a `# NOT_OBSERVED: reason`; parses cleanly (Ruby Psych 3.1.0); **proposed, not adopted** |
| [`SIX_CYCLE_REFINEMENT.md`](SIX_CYCLE_REFINEMENT.md) | 57 | Six-cycle refinement record: what each cycle fixed (including three rejected drafts: pilot-as-baseline, scale-up-as-representative, p95-as-acceptance) |
| [`lanes/source-implementation-audit.md`](lanes/source-implementation-audit.md) | 413 | Lane: `src/gate2` contract audit — frozen literals, digest feed, measurement wiring gap, fault/journal/recovery semantics, 18 explicit non-capabilities, test coverage map |
| [`lanes/evidence-inventory.md`](lanes/evidence-inventory.md) | 446 | Lane: evidence inventory — PR #161 bundles and carriers, historical `.orchestration/` bundles, n=1 pre-Astra pilot, benchmark corpus status, real-archive claims audit, prohibited-architecture audit |
| [`lanes/gate2-requirements-map.md`](lanes/gate2-requirements-map.md) | 330 | Lane: authority/requirements map — WBS verbatim obligations, notation rules, acceptance-language analysis, prohibitions, checkbox language, G2.2.2 preconditions |
| [`lanes/independent-verification.md`](lanes/independent-verification.md) | 36 | Lane: independent verification — 9 check groups, 8 PASS / 1 FAIL (the FAIL is the pre-existing report-vs-carrier defect) |

## 3. Evidence base (exact identity)

| Item | Value |
| --- | --- |
| Executed-run evidence head | `4453430a9be0edd21d89ccaa389bd662f48219f6` (ancestor of this baseline; `src/gate2`, `schemas/gate2`, `tests/gate2` unchanged since) |
| Executed-run head tree | `2a7423d5b643e9ab84f7a84ba67048afead15983` |
| Source digest | `a20ffdbb61311d95b97471ef4d41edeff41a2c7887c77b3974ba8ee5bfce14b2` |
| Merge base with origin/main | `fe2e5352a284f0ce39012eb42f062cd3a47681e2` |
| Merged PR #161 candidate | `eb4603a0ad9a0409055b4f969d4a00704ecc0b42` |
| Evidence bundles | `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/{run-v2,run-v2-confirmation}` + `BUNDLE_MANIFEST.json` (28/28 sha256 verified) |
| Frozen workload identity | `gate2-synthetic-scale-v2` / workload `ccb38bfd…` / config `gate2-synthetic-config-20261025-v2` `a2e3e050…` / fixture `b5a83917…` / fault schedule `db283f36…` / preregistration `f4e04e1c…` / decision `b80c9ec5…` |
| Frozen dimensions | 6 jobs × 4 stages × 65,536 B = 1,572,864 B, seed `20261025`, cost 400, fault_position 2, concurrency 1, repetitions 3 |
| Host | Apple M5 Pro, 15 physical/logical cores, 25,769,803,776 B RAM, macOS 27.0.1 build 26A434, APFS `/dev/disk3s5`, CPython 3.14.9, pytest 8.3.3 |
| Tests at this baseline | `pytest tests/gate2 -q` → **829 passed in 20.00 s** (project venv) |

Authoritative values are the **carriers and receipt**, not the human report: `gate2-reliability-execution-report.md` §3B/§4 disagrees with the digest-bound carriers (fixture 187.3550 vs 178.02525 ms; peak RSS 42,762,240 vs 42,532,864 B; and further throughput/latency/RSS-before mismatches). Recorded as gap G-12; independently confirmed.

## 4. Verdict summary

| Question | Verdict |
| --- | --- |
| Can `G2.1.3` be checked `[x]`? | **No.** Subitem 1 (real archive counts/lengths/codecs/storage/operator usage) has zero admissible observations. |
| Are subitems 2–3 closable? | **Specified, not closable as measurements.** The workload catalogue, metric contract and synthetic workload identity freeze are complete and traceable; they cannot substitute for observation, and "accepted" remains an Owner/integration-controller act. |
| Is the synthetic evidence sufficient as a representative profile? | **No.** Uniform random bytes, one size, rectangular grid, `concurrency=1`, 1.57 MB payload; no media/duration/codec/PTS fields exist in the generator; scale gap to the design premise is ~6–7 orders of magnitude (and the premise itself is `EDITORIAL_INFERENCE`). |
| Is any Redis/ANN/queue/cache change justified? | **No.** No such dependency exists; all nine mechanisms are `adopted=false eligible=false`; no measured deficit; C1/C7 map to no mechanism at all. |
| What is READY now? | Re-running the frozen synthetic workload (M1, apparatus regression only) and this documentation packet. |
| What is the smallest next step? | Owner completes the W1 **inventory + operator-usage** blocks of `OBSERVATION_INPUT_TEMPLATE.md` for an already-local, non-protected subset — that converts G-01/G-02 from hard blockers into admissible `OWNER-REPORTED` facts. |

## 5. Review path

1. Read §2–§3 of `G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md` (evidence matrix + identity) — 5 minutes.
2. Check the numeric table against carriers: `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/evidence/*` and `BUNDLE_MANIFEST.json`; the independent verification memo lists every command.
3. Read the gap register and confirm no gap is closed by prose.
4. If applying WBS wording, use `G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md` verbatim, after this PR merges, citing the merge commit.

## 6. Explicit non-authorizations preserved

No real-archive execution, no protected media access, no model loading/download, no provider call, no network egress, no production export, no Gate promotion, no mechanism adoption, no schema/contract amendment, no canonical-main merge, no Owner-backup modification. `docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md` is absent from this baseline and is not cited as read.
