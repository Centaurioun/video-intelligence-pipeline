# Certification outcome — run `run-20260914-gate3-tail-vfr-evidence-closure`

- **Frozen SHA:** `d80e8734b1ab364eb5f900ccfcf0c530443b2948` (plan blob `bd9a8c99f6f80b85bdef248494857627dc0135f1`)
- **Wave:** exactly one three-lane read-only certification wave (one per lane, same frozen SHA)
- **Verdict: FAIL**
- **`PLAN_VERDICT` = `G3_PLAN_NEEDS_WORK`**
- **`G3_PLAN_EXECUTION_SHA`: NOT BOUND. Implementation: NOT STARTED. Maturity: `M1_CONTRACTED`.**

Threshold is `0 VERIFIED BLOCKING / 0 VERIFIED MATERIAL`, no vote averaging. One VERIFIED BLOCKING
defect is established and independently reproduced by the main controller.

## Lane verdicts (all re-checked by the main controller; lane agreement is not acceptance)

| Lane | Verdict | Findings upheld |
| --- | --- | --- |
| A executability / declared paths | `PASS_WITH_COMMENTS` | 3 material |
| B evidence adversarial | `FAIL` | **1 blocking** + 2 material |
| C contract / schema / structural | `FAIL` | 3 material |

Effective model for all lanes: `deepseek-v4-flash` / `high` under this task's explicit §21 override,
recorded honestly and **not** claimed as Luna Medium compliance.

## VERIFIED BLOCKING — B2 is NOT closed

The caller boolean was genuinely removed (`discriminating_vfr_passed` raises `TypeError`). But the
decisive verdict was **merely RENAMED into caller-authored strings** — `control_measurement.vfr` and
`fixture_measurement.vfr` — which nothing re-derives. This is the same class of failure as the
previous generation's `tail=` → `container_measurement=` rename.

Main-controller reproduction against the materialised runtime:

- `verify_discriminating_report` calls `classify_container` **0 times**. It compares the **recorded**
  value against the expected constant; it never compares the **measured** value against the recorded
  one.
- Tampering **only** the `vfr` strings — digests left untouched and still real — flips verification
  from `False` to **`(True, [])`**. A report asserting the expected classifications over bytes that do
  not exhibit them verifies clean.
- With real containers, real matching digests and paths supplied, Lane B reached
  `m3_would_be_claimable=True`, `m3_blocked_by=None`, `evidence_errors=[]` using a real CFR re-encode
  as the "VFR fixture" with `vfr` asserted `"true"`. No bytes forged — one field asserted.
- The **only non-test `build_receipt` call site** (`scripts/make-gate3-receipt.py`) passes **no**
  `control_container_path` / `fixture_container_path`, so the digest-binding branch is **dead** in
  production. A fully hand-written report whose digests match no on-disk bytes is claimable.
- The plan's stated requirement that the fixture be *discriminating* (naive `seconds × nominal FPS`
  must fail **and** enumerated-PTS lookup must succeed) appears in **no** `REQUIRED_CHECKS` entry. Any
  non-uniform container satisfies the enforced "contrast", which degenerates to uniform-vs-non-uniform.

**Why the freeze was wrong.** The frozen generation's own matrix reported 21/21 fail-closed. It was
insufficient: it tampered the `vfr` fields to values that *deviate from the expected constants*, which
the verifier catches trivially. The actual attack is to assert the **expected** values over wrong
evidence, which the verifier cannot detect because it never measures. My own matrix therefore
confirmed the repair instead of falsifying it — the identical trap that produced the previous
generation's false "M4 FIXED" claim.

## VERIFIED MATERIAL

| # | Finding | Lane(s) | Main-controller check |
| --- | --- | --- | --- |
| M-8-res | M-8 not closed for **adjacent** constrained A.1 fields: `validate_candidate` returns `ADMITTED` for records the real A.1 rejects (`invocation_provenance.method_kind="bogus"`, string `start`/`end`, `evidence_assertion_refs=[1,2]`, `provider_status=None`, `invocation_provenance={}`). The three *named* enums are correctly closed. `validate_candidate` never validates its own output against A.1 | B, C | Confirmed: A.1 requires `invocation_provenance` with `required:[method_kind,tool,derivation,config_digest]`; the runtime checks presence only. Mitigating: no production consumer in `src/` |
| Task-6-block | Task 6's two T7 deviation tests sit in an **unlabelled**, class-indented block with no insertion instruction. A literal append compiles and silently runs **5** tests where Step 4 claims **7** — the assertions land after `unittest.main()` inside the `__main__` guard. Appendix D's "claimed ≥ written holds for all 38 tasks" is false for Task 6, so safety-critical T7 deviation coverage can vanish with a green suite | A, C | Confirmed: block is introduced only by prose, carries no path marker |
| §2-drift | §2 interface contract drifts from the runtime: `ingress.DISPOSITIONS` is declared and never implemented; `build_receipt`'s `control_container_path`/`fixture_container_path` are absent from §2 **and** passed by no caller — the structural face of the B2 blocker | C | Confirmed |
| M-A | Undeclared `.gitignore` precondition: Task 29 asserts `git check-ignore media/probe.bin`, but the plan never instructs creating a `.gitignore`. A bare materialisation fails `test_contract_compat`; green holds in-repo only via the pre-existing `.gitignore:26` | A | Lane-reported |
| M-B | `docs/gate3/run-manifest.json` is declared and written but **never `git add`ed** by Task 38; it is left untracked after applying the plan's own staging commands | A | **Confirmed** — no `git add` line matches it |
| M-6-res | Stream identity is genuinely bound but only at the verifier and only to stream 0 (`parse_iso_bmff_timing` hard-codes the first timing-bearing trak); the measurement's `stream_index` is never cross-checked at the receipt (measurement 7 vs attestation 0 still claimable) | B, C | Lane-reported |

## What held up

B1 is **closed** and survived three independent attacks: the literal prior exploit dies with
`TAIL_RECOMPUTED_END_DIFFERS`; both legacy kwargs raise `TypeError`; same-PTS/different-bytes,
`MISMATCH`-duration and non-tail ends all block; the verifier re-derives the tail and returns
`DISAGREE` for every fabricated tail including a hand-crafted subject that bypasses `refine()`
entirely. **M-1, M-2, M-3, M-4, M-5, M-6, M-7 are closed** by executable evidence, with A.1–A.12 all
having real producers whose output validates, the document structurally clean (135 paired fences, 13
parseable JSON blocks, 9 well-formed tables, no genuine placeholders, 38 sequential tasks, zero
orphan declared paths), the five removed interfaces having **zero live occurrences**, and the full
38-module suite green.

## Disposition

Per the governing rule: with a VERIFIED BLOCKING defect surviving, this task **does not repair again**,
**does not run another wave**, **does not bind `G3_PLAN_EXECUTION_SHA`**, and **does not begin
implementation**. The run stops here for a human turn.

A correct B2 repair is design-level, not a rename: `verify_discriminating_report` must **re-measure**
the named bytes itself (calling `classify_container` on `control_path`/`fixture_path`, failing closed
when they are absent), the production caller must pass both paths, and `REQUIRED_CHECKS` must carry
the actual naive-vs-lookup discriminator. Changing the recorded strings' shape is **not** a fix.
