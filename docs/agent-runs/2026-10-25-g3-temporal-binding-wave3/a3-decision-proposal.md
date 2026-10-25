# A-3 decision request — snapshot temporal evidence schema v2

- Status: `DECISION_REQUEST_PENDING`. **This document approves nothing and implements nothing.**
- Authority classification: `A-3` = **PENDING** (`(c)`) in
  `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:25`; decision owner = contract owner
  (evidence schema). `IT-1` = PENDING on A-3 (matrix `:36`).
- Wave-3 base: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`.
- **Line-numbering convention:** `src/vip_fvs/source_snapshot.py` citations use **base** (`5439bfcc`)
  numbering unless marked otherwise; the A-9 enforcement commit (`3779cad05`, a separate PR) inserts 7 lines
  inside `bind_temporal_authority`, so on that branch the same statements are 7 lines lower. Test and
  `src/gate3/` citations are identical on both.
- Supporting analysis (independent lane): `a3-alternatives-analysis.md`; measured v1 baseline:
  `v1-evidence-baseline.md`; IT-8 dependency: `it8-provenance-handoff.md`.
- Nothing here is a new Owner approval, and the working branch deliberately contains **no** v2 schema change.

Why a decision is required at all: the Owner approved **C′ / strict origin-zero V1**, not the detail of every
A-item. For A-3 the matrix records the precise gap — *"No governing document dictates the snapshot evidence
schema or a version bump"* (matrix `:25`). The design's own §17 asks only that the versioning approach be
confirmed (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:424`), so the
exchange rate between "additive" and "historical v1 meaning" is exactly what is undecided.

---

## 1. The decision, as five separable questions

| # | Question | Recommendation |
|---|---|---|
| **D-1** | Versioning approach: additive `schema_version: 2` on the existing snapshot binding, a separate composed object, or refusal-only extension? | **Additive v2 on the existing binding** (Option A′ below) |
| **D-2** | Exact v2 field set | **6 fields**, not the plan's 9 (§3.2) |
| **D-3** | Is v1 **creation** retained, or only v1 read/verify? | **Retain v1 creation unchanged** via a new public v2 creation method (§3.1) — this is what keeps the committed v1 tests meaningful |
| **D-4** | May the pinned source-token invariant be amended? | **Yes, narrowly** — one assertion, replaced with a provenance-scoped form that still forbids nominal-rate use (§6) |
| **D-5** | Must a v2-requiring consumer be able to refuse v1 evidence, and what is that behavior? | **Yes** — name it as contract, consumer-side, refusal `TEMPORAL_AUTHORITY_SCHEMA_VERSION_INSUFFICIENT` style code stays PENDING under A-5; the *duty* is decided here, the code name is not (§5.3) |

D-1…D-4 are required before any A-3 code change. D-5 is required before IT-6 can be built on v2 evidence but
does not block the v2 producer itself.

---

## 2. What is already authorized, and must not be conflated with A-3

| Item | Verdict | Consequence for this proposal |
|---|---|---|
| **A-9** strict V1 `elst.media_time == 0`, refusal `EDIT_LIST_ORIGIN_NOT_APPLIED`, no subtraction | `(b)` AUTHORIZED_BY_OWNER_APPROVAL, resolved (matrix `:31`) | **Already implemented on this branch** (commit `3779cad05`) as a fail-closed refusal with the v1 payload untouched. Not part of this request. |
| **A-2 / IT-2** VFR basis = presentation ticks, not decode deltas | `(a)` AUTHORIZED_BY_PREEXISTING_AUTHORITY (matrix `:24`), *"ships only inside v2 (A-3)"* | Blocked on A-3 only. Cannot be shipped by editing v1, because that would retroactively unverify historical v1 receipts (§5.2). |
| **A-7** FFprobe stream index vs `trak` ordinal | `(c)` PENDING | v2 seals the two mapping facts so a later A-7 decision has evidence to consume; it does **not** decide A-7. |
| **A-12 / IT-6** duration & tail policy | `(c)` PENDING | v2 seals the facts IT-6 needs; it decides no policy. |
| **A-5 / A-6** `TEMPORAL_AUTHORITY_*` namespace and `src/gate3/composed_temporal.py` | `(c)` PENDING | This proposal invents **no** new code names and adds **no** new Gate-3 module. |

---

## 3. Recommended approach — Option A′: additive v2, new creation entry point, v1 untouched

### 3.1 API surface (exact)

```text
# signature sketch (not runnable); unchanged, byte-for-byte behaviour and signature
SourceSnapshotStore.bind_temporal_authority(snapshot, *, selected_stream_index,
                                            declared_vfr, declared_reordering)  -> VerifiedSourceTemporalBinding  # schema_version 1

# new, additive; same validation discipline, emits schema_version 2
SourceSnapshotStore.bind_temporal_authority_v2(snapshot, *, selected_stream_index,
                                               declared_vfr, declared_reordering) -> VerifiedSourceTemporalBindingV2

# unchanged public signature, now version-dispatching
SourceSnapshotStore.verify_temporal_authority(snapshot, evidence) -> binding   # v1 -> v1 rebind; v2 -> v2 rebind
```

Rationale for a **new method** rather than "`bind_temporal_authority` always emits v2" (the variant analysed at
`a3-alternatives-analysis.md:134-163`): the committed v1 bind-signature invariant
(`tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:181-184`) forbids a version keyword, so
"always emit v2" is only implementable by *deleting v1 creation* and by amending the pinned VFR-success case
`…:187-202`, which currently encodes exactly the defect A-2 corrects. A′ keeps both committed tests meaningful
and confines the amendment surface to one assertion (§6). Cost: one extra public method and a shared private
core — acceptable, and it makes the blast radius explicit and revertable.

### 3.2 Sealed v2 body — closed set, exact types

`schema_version: 2`, then the 13 v1 body keys **unchanged in name and type**, then exactly these 6 additions.
Total body = 19 keys + `evidence_sha256` = **20 keys**. Closed: any other key is a refusal.

| Field | Type | Measured at | Why it is in v2 and not derivable from v1 |
|---|---|---|---|
| `duration_ts` | `int >= 0` | `src/gate3/container.py:190` (`mdhd` duration) | IT-6 tail gate needs `duration_ts > pts_ticks[-1]`; not recoverable from sealed ticks |
| `duration_consistency` | `"MATCH"` \| `"MISMATCH"` | `container.py:190` | recomputing it needs `duration_ts` **and** the tail; a consumer cannot re-derive it |
| `tail_duration_ticks` | `int > 0` | `container.py:187,197` (last `stts` delta) | sealed `dts_ticks` recover only the first N−1 deltas; the terminal interval is otherwise unmeasurable |
| `presentation_origin_ticks` | `int`, must be `0` in V1 | `container.py:198` (`elst` media_time, else 0) | makes strict-V1 origin-zero an **evidence-carried** fact, so consumption can refuse `EDIT_LIST_ORIGIN_NOT_APPLIED` without re-measuring bytes |
| `stream_handler` | `str` (e.g. `"vide"`) | `container.py:199` (`hdlr`) | only evidence-only proof that the selected `trak` is video |
| `stream_identity_derivation` | `str` | `container.py:200` | distinguishes sole-video fallback from explicit-ordinal resolution — the mapping proof A-7 needs |

**Deliberately excluded** (measured, but redundant or unauthorized):

| Excluded | Reason |
|---|---|
| `nb_frames` | exactly `len(pts_ticks)`; a derived duplicate in a sealed body invites divergence |
| `has_b_frames` | exactly `sorted(pts)==dts` predicate input already sealed; and its parser basis disagrees with the receipt's reordering predicate (measured, `v1-evidence-baseline.md:§5`) |
| `composition_offsets` | only V2 *rule E* origin projection needs the per-sample association; strict V1 refuses nonzero origin outright, so the association has no authorized consumer |
| `media_time_offset`, `presentation_pts_ticks`, `derivation` | aliases / fixed strings; one name per fact |
| `selected_stream_index` duplicated from parser | already a v1 field, verified against the parser's measured ordinal |

Rejecting `nb_frames`/`has_b_frames`/`composition_offsets` matters: the plan's 9-field list is a *proposal*, and
three of its nine are not load-bearing. Each unsupported fact would otherwise be an unverifiable claim in a
closed evidence object.

### 3.3 Validation discipline for v2 creation (same shape as v1, stricter where stated)

1. `self.verify(snapshot)` **before** measurement and again **before** returning (unchanged).
2. Read retained bytes **once**; `parse_iso_bmff_timing_bytes` on those bytes only. No second parse, no
   caller-supplied timing.
3. Every new field is an exact `int`/`str` by `type(x) is ...` (bool is not an int); `tail_duration_ticks > 0`;
   `duration_ts >= 0`; `presentation_origin_ticks == 0` else `EDIT_LIST_ORIGIN_NOT_APPLIED`.
4. `duration_consistency` ∈ `{"MATCH","MISMATCH"}`; it is **sealed, not enforced** — enforcing it is IT-6
   policy (A-12 PENDING) and must not be smuggled into A-3.
5. VFR predicate for v2 = **presentation** deltas only, no tail folded in (design §8.6):
   `deltas = tuple(b - a for a, b in zip(pts_ticks, pts_ticks[1:]))`; `observed_vfr = len(set(deltas)) > 1`.
   Reordering predicate is unchanged from v1 (`sorted(pts) != dts`) because no new fact is sealed to improve it.
6. `evidence_sha256` = `sha256(canonical_json(body_without_evidence_sha256))`, same canonicalization, same
   digest domain as v1. `schema_version` is inside the digested body, so a v1/v2 relabel changes the digest.

### 3.4 Measured / derived classification of every v2 addition

All six are **MEASURED** — recomputed from digest-verified retained snapshot bytes on every creation, with the
parser's `source_bytes_sha256` cross-checked against `snapshot.sha256` (v1 behaviour retained). None is
caller-declared. `duration_consistency` is a **DERIVED** comparison of two measured values, sealed as measured
input; this is stated explicitly so no consumer reads it as an independent measurement.

---

## 4. Behaviour differences, v1 vs v2 (the exact contract delta)

| Aspect | v1 creation (retained as-is) | v2 creation (new) |
|---|---|---|
| `schema_version` | `1` | `2` |
| Body keys | 13 + digest | 19 + digest |
| VFR basis | `stts` decode deltas **+ tail**, exact set inequality (`source_snapshot.py:599-600`, base numbering) | **presentation** deltas only, exact set inequality |
| Reordering basis | `sorted(pts) != dts` | identical (unchanged) |
| Origin | refused if measured `!= 0` (A-9, this branch) | refused if `!= 0`; `0` also sealed |
| Duration/tail | used only inside the VFR tuple, never sealed | `duration_ts`, `duration_consistency`, `tail_duration_ticks` sealed, not enforced |
| Stream identity | ordinal only, matched to parser | ordinal + `stream_handler` + `stream_identity_derivation` sealed |
| Verification | exact v1 key set + v1 rebind (legacy predicate) | exact v2 key set + v2 rebind (presentation predicate) |

The **only** semantic changes are: (i) v2 classifies VFR on presentation ticks — the authorized A-2 correction;
(ii) v2 attests origin-zero and stream identity as evidence rather than as a producer-time side effect. Nothing
already sealed changes meaning.

---

## 5. Compatibility obligations (must be proven by tests before merge)

### 5.1 v1 read/verify is bit-identical

- v1 field-set gate, type gate, canonical comparison, digest domain, and error codes unchanged.
- v1 verification must re-run the **legacy** predicate. Because `verify_temporal_authority` rebinds, a shared
  predicate would re-classify historical v1 receipts and refuse them — a silent evidence regression under an
  "additive" change. Measured example: a legitimately-bound v1 receipt (audit case C: `dts (0,40,120)`,
  `pts (0,40,80)`, `declared_vfr=True`) becomes `SNAPSHOT_VFR_DECLARATION_MISMATCH` under the presentation basis.

### 5.2 Existing refusals stay refusals

Measured today (`v1-evidence-baseline.md:§9.3`): a v1 receipt plus `composition_offsets` →
`SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`; a v1 receipt relabelled `schema_version=2` →
`SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`. Both must remain true after the change; the version dispatch
must be ordered so that no currently-pinned v1 error code changes. This is a hard acceptance criterion, not a
style preference.

### 5.3 No silent upgrade, no silent downgrade

- v1 → v2 upgrade must be impossible from the receipt alone (fields are sealed; relabel changes the digest).
- v2 → v1 downgrade must be impossible to exploit: a consumer that requires tail/origin facts must refuse
  `schema_version != 2` explicitly rather than inferring capability from field presence. The *duty* is D-5; the
  refusal code name remains A-5 PENDING, so the v2 producer can ship while consumers adopt the duty.

### 5.4 A-9 fix interaction (already true on this branch, restated for the record)

The A-9 refusal is applied at bind time only; a v1 receipt still does not *carry* origin-zero. Consequence: a
pre-A-9 receipt legally produced from a nonzero-origin source now refuses at verify. That is the intended
fail-closed direction (strict V1 says such sources are unsupported), and it is recorded as a measured
compatibility note rather than treated as a regression. Under v2 the residual disappears because origin is
sealed.

---

## 6. Pinned-invariant amendments required (exactly one)

`tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:280-282` (the loop over three modules:
`vip_fvs.source_snapshot`, `vip_fvs.real_source_probe`, `vip_fvs.refinement_adapter`) asserts that the tokens
`nb_frames` and `duration_ts` **never appear in those module sources at all**, on the rationale that they are
measured container facts that must not become a nominal-rate substitute. Any v2 sealing `duration_ts` trips it
by construction. Renaming the field to dodge a source-token invariant would be test evasion, so the request is
for a **narrow, stronger, structurally checked** replacement — not a looser substring grep.

A line-text rule of the form "the line contains `measured` or `facts`" would be *weaker* than the ban it
replaces: a future author satisfies it with a variable name or a comment. The replacement must assert
**syntactic position**, which is exactly checkable with `ast`:

```python
# proposed replacement: measured-provenance by AST position, not by substring
import ast

FACTS = {"nb_frames", "duration_ts"}

def _assert_measured_fact_provenance(module_name: str, source: str) -> None:
    tree = ast.parse(source)

    # (1) The token may never be a bare identifier/attribute: it cannot be a local,
    #     parameter, or attribute, so it cannot participate in any computation --
    #     in particular it can never be a multiplicand.
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    names |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (FACTS & names), f"{module_name}: measured fact used as an identifier"

    # (2) No arithmetic or comparison node may contain the token at all.
    for node in ast.walk(tree):
        if isinstance(node, (ast.BinOp, ast.UnaryOp, ast.Compare, ast.IfExp)):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Constant) and sub.value in FACTS:
                    raise AssertionError(f"{module_name}: measured fact used as an operand")

    # (3) Where it legitimately appears it is either a measured-mapping read
    #     (measured.get("duration_ts") / measured["duration_ts"]) or nowhere else.
    allowed = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get" and node.args
                and isinstance(node.args[0], ast.Constant) and node.args[0].value in FACTS):
            allowed.add(id(node.args[0]))
        elif (isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
              and node.slice.value in FACTS):
            allowed.add(id(node.slice))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value in FACTS:
            assert id(node) in allowed, f"{module_name}: unprovenanced measured fact {node.value!r}"
```

This keeps the invariant's real target — a measured container fact must never become a nominal-rate substitute —
and makes it *stronger* than the current ban in the direction that matters: the token cannot be an identifier or
an arithmetic operand anywhere, and a string occurrence outside a measured read is a failure. The existing
provenance-marker loop for `gate3.refinement` (`:284-289`) is unchanged by this request.

The concrete assertion is to be written in the same PR that adds v2, so the invariant and the field it admits
land together instead of pre-loosening the check.

Under A′ no other committed test needs amendment: the bind-signature pin (`:181-184`) is satisfied because v1's
signature does not change, and the VFR-success pin (`:187-202`) keeps its v1 meaning.

---

## 7. Alternatives considered and why they are not recommended

**Option B — separate composed temporal facts artifact.** Preserves the v1 schema untouched (its only genuine
advantage) but requires: a second independent parse of the same bytes and a second seal (duplicated
identity/provenance chain and an invented cross-link invariant), **plus** A-6 (new module
`src/gate3/composed_temporal.py` + object id), which is itself `(c)` PENDING and conflicts with S1 §8
`src/gate3/**` NO DELTA. A-3 alone cannot dispose of B; it would need two decisions and still duplicate the
A-9 origin rule. Rejected as not smallest.

**Option C — narrower compatible extension: derive from v1 / refuse.** Zero schema change and zero amendments,
and it does supply the three IT-8 facts (all already sealed in v1: `source_sha256`, `selected_stream_index`,
`timebase.den`). But it **cannot** deliver the authorized A-2/IT-2 correction (it can only detect basis
divergence and refuse), cannot seal duration/tail for IT-6, and cannot seal stream identity for A-7. It is the
correct fallback **if and only if D-4 is declined**, and in that case IT-6/A-7/A-2 delivery stays pending by
decision rather than by omission.

---

## 8. What approval of A′ would unblock, and what it would still not authorize

| Item | After A-3 approval |
|---|---|
| A-2 / IT-2 presentation-basis VFR | **READY** — implemented inside v2 creation; RED already captured on this branch |
| IT-1 dual-version evidence | **READY** |
| IT-8 provenance | **not unblocked by A-3 either** — see §8.1 |
| A-7 stream mapping | mechanism READY, acceptance still A-7 PENDING |
| IT-6 tail | facts READY, policy still A-12 PENDING |
| Composition A-5/A-6 | unchanged, still PENDING |
| Nonzero `elst` origin / V2 rule E | still **NOT authorized** — strict V1 stands |

Approval of A′ authorizes **no** behaviour outside `src/vip_fvs/source_snapshot.py` and its tests, no
`src/gate3/**` change, no new failure-code namespace, and no relaxation of any existing refusal.

### 8.1 IT-8 is NOT unblocked by A-3 (measured correction to the wave brief)

The wave brief assumed A-3 would supply the three facts IT-8 lacks. The measured handoff
(`it8-provenance-handoff.md`) says otherwise, and this matters for the Owner's decision:

- `source_bytes_sha256` ← v1 `source_sha256`; `media_timescale` ← v1 `timebase.den`; `stream_index` ← v1
  `selected_stream_index`. **All three are already MEASURED and already persisted** in the refinement
  `byte_authority` binding (`src/gate3/refinement.py:581-590`, record `:612-616`) on both preview chains.
- v2 adds **nothing** for these three facts.
- Two real blockers remain, neither of them A-3: (i) `stream_index` lives in the **`trak` ordinal** namespace and
  nothing proves correspondence to the FFprobe global stream index — that is **A-7 `(c)` PENDING**, and equal
  integers in a single-stream fixture prove nothing; (ii) the **fixture chain never captures a snapshot**
  (`src/vip_fvs/cli.py:202-306`), so it has no byte-custody evidence to project, while the verifier prefers the
  raw FFprobe artifact (`real_preview_verifier.py:369`) and its provenance guards are therefore vacuous
  (`:373/375/377`).

So IT-8 stays `PARKED_BLOCKED` after A-3 approval. Its real dependencies are A-7 (namespace), A-11 (who may
derive the facts at consumption) and a fixture-chain snapshot-custody decision — recorded here so that A-3
approval is not mistaken for an IT-8 unblock.

---

## 9. Verification plan if approved (RED/GREEN, generated fixtures only)

RED first, on the unmodified branch, for each of: v2 creation emits the closed 20-key body; presentation-basis
VFR governs in both measured divergence directions; origin-zero sealed and nonzero refused; duration/tail
sealed but unenforced; `stream_handler`/`stream_identity_derivation` sealed; v1 create/verify bit-identical;
v1 receipt + new field refuses `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`; v1 receipt relabelled v2 refuses
`SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`; v2 receipt re-verified after `json` serialization; tampered
digest, tampered source bytes, tampered revision, wrong selected stream, missing/conflicting timescale all
refuse; forged-PTS-with-recomputed-digest refuses. Exact integer arithmetic only; no `seconds × FPS`.

The two `xfail(strict=True)` tripwires already committed in
`tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py` will turn into `XPASS(strict)` failures the
moment the v2 predicate lands — the intended signal that the RED has been consumed.

---

## 10. Residual decisions that A-3 does not answer

A-1, A-5, A-6, A-7, A-10, A-11, A-12 remain PENDING exactly as recorded in the authority matrix. In
particular, approving A′ must not be read as approving the `TEMPORAL_AUTHORITY_*` code namespace (A-5) or any
composed-authority object (A-6).
