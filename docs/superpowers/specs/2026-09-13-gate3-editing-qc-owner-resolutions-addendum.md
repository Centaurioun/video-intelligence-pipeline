# Gate 3 — Owner Resolutions Addendum to G3-DESIGN-v1

**Status:** `OWNER RESOLUTIONS` — closes the §24 items of the approved design specification
**Applies to:** `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` (`G3-DESIGN-v1`)
**Approved specification SHA:** `0f3c2fcf4211fa7ea337a910725edf72af800425`
**Approved architecture baseline:** `36f5002028bd06481c184e64cbf318ceaa9bbfbc`
**Gate-3 maturity:** `M1_CONTRACTED` (unchanged; no promotion)

---

## Why this addendum exists

`G3-DESIGN-v1` §24 escalated three items to the owner. The owner has now resolved them. This addendum
records those resolutions **without rewriting the approved specification**, so that the approved artifact
retains its approval integrity at its approved SHA. Where this addendum and the specification differ, this
addendum governs for implementation planning, and the difference is stated explicitly per item.

This addendum is **specification-level**. It authorizes **no implementation** and is not a maturity
promotion, protected-media authorization, provider/cloud authorization, model authorization,
shared-contract change, or canonical-`main` write authorization.

---

## A. Resolution of §24 item 2 — §21.1 local-tool fallback

**Decision: KEEP the bounded local-tool fallback in the specification, but YAGNI applies to implementing
it.**

- The **pure in-repo deterministic generator is the default** and the only path that may be *implemented
  now*.
- The fallback is **dormant and unimplemented**. It must **not** be implemented merely because the
  specification permits it.
- A fallback becomes **READY only if a measured mandatory failure mode cannot be generated or verified
  through the in-repo path**. Until such a measurement exists, the fallback is a **reconsideration
  trigger**, not implementation work.
- Any fallback use must remain local, reversible, **non-provider**, **non-model**, **non-production**,
  explicitly recorded as a **capability deviation**, and subject to the single heavy-execution lease.
- Successful coverage by the in-repo generator leaves the fallback dormant.
- **This decision selects no production renderer or toolchain.**

*Supersedes:* §24 item 2's framing as a pending owner question. The specification's §21.1 text stands as
written; this addendum supplies the YAGNI constraint on acting on it.

## B. Resolution of §24 item 3 — §21.2 numerical resource ceilings

**Decision: the qualitative ceilings in §21.2 are replaced, for implementation-planning purposes, by these
exact initial limits for the mandatory Gate-3 synthetic suite.**

| Limit | Value |
| --- | --- |
| Maximum complete serial suite wall clock | **300 seconds** |
| Maximum transient generated/test-media disk footprint at any instant | **256 MiB** |
| Maximum heavy-execution concurrency | **1** |

The "complete serial suite" means the required **generate → measure → synthetic round-trip verification**
path over the mandatory synthetic fixture set.

- Exceeding **either** 300 seconds **or** 256 MiB is a **RESOURCE FAILURE** and must be recorded as
  **negative operational evidence**.
- **Do not respond by increasing concurrency.**
- A later **accepted measurement** may justify changing these ceilings through the normal review path.
  **Convenience alone does not justify changing them.**
- **The canonical portfolio heavy-execution limit remains binding and is higher authority.**

*Supersedes:* §21.2's "deliberately conservative" qualitative wording and §24 item 3.

## C. Resolution of §24 item 1 (S-4 history) — normative T7

**Decision: no corrective architecture cycle is required for §26's historical S-4 wording.**

Interpret the record **chronologically**:

1. **S-4** records the controller's *first attempted correction* of T7 (supplying a missing derivation for
   the reference period `p`).
2. The independent verifier's **B2** finding subsequently **supersedes that ordering** — the S-4 fix
   introduced a declared-rate-first precedence that could itself misclassify the `cfr_4s` control.
3. The **final normative T7** is the current **measured-span-primary / declared-rate-confirmatory** rule:
   the measured span `(last_pts − first_pts)/(n − 1)` is primary; a declared rate is accepted only when
   within one tick of that measured span, otherwise the measured span governs and the inconsistency is
   recorded as a deviation.

**The implementation plan MUST follow normative T7**, not the superseded intermediate S-4 fix. No task may
implement declared-rate-first reference-period derivation.

*Supersedes:* §26's S-4 row as a description of the *final* rule. §26 remains an accurate historical record
of the sequence of corrections and must not be rewritten.

---

## Consequential planning constraints recorded by the owner

These are binding on the implementation plan:

- **Test runner:** the plan must use a runner that is actually available in the environment. Measured at
  planning time: Python `3.14.7` is present, **`pytest` is not installed**, and Gate-0's `.venv-gate0` is
  absent. Package installation would require network egress, which is unauthorized. The plan therefore uses
  the **standard-library `unittest`** runner.
- **Gate-0 non-regression:** Gate-0's suite is pytest-style and cannot be executed in this environment.
  Gate-0 non-regression is therefore asserted **structurally** (no Gate-0 path is created, modified, or
  deleted — verifiable from the commit diff) and the inability to *execute* Gate-0's suite is recorded as
  `NOT_OBSERVED`.
- **No new dependencies:** the plan introduces **no** third-party package, no lockfile change, and no
  network access.
