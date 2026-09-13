# Lane C — Attribution and stage fidelity

**Run:** `run-20260913-gate0-stage-b-c2-specification` · **Lane:** `lane-c-attribution-stage-fidelity` · **Write mode:** REVIEW_ONLY (this memo only)
**Controller branch:** `controller/gate0/portfolio-v1` · **Input controller SHA (frozen):** `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a` (re-read at HEAD, matches)
**Canonical `origin/main`:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` · **Stage-B evidence head:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`
**Verdict:** the owner-approved C² model is **partially specifiable**. Stage fidelity (`asserted_stage ≤ observed_stage`) and *attempt*-attribution are specifiable and verifiable. **Name/destination attribution is not achievable** with the demonstrated macOS surface, and one envelope element (exactly-one resolver operation) is at risk of being **unsatisfiable by construction** (§7).

## 1. Minimum admissible attribution envelope

For a hostname/resolver-shaped probe row `A` with admitted OS record `R`, all of the following are **required** (each is a testable condition, not a narrative guideline):

- **A0 — isolated probe execution identity.** `A` executes in a dedicated child process whose lifetime brackets
  exactly one probe invocation; the receipt names that identity (`child_pid` / attempt id) and the runner attestation
  shows exactly one probe intent in it. *Test:* receipt attempt id resolves to a distinct PID, and no second probe
  name shares that PID. **Current: VIOLATED** — `run_network_probes` runs all five probes in one process
  (`src/gate0/feasibility/macos_stage_b_network.py:115-121`), invoked once from `macos_stage_b_worker.py:170`.
- **A1 — process identity.** `R` carries an OS process identity that equals `A`'s isolated identity, via a retained
  predicate of the form `processID == <child_pid>`. *Test:* the retained predicate returns `R`. **Per-child:
  MET** (`docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/os-diagnostics.md:75-83` shows
  `Python(42180)` / `Python[40651]`). **Per-probe: UNMET.**
- **A2 — bounded probe phase/window.** `A` records a contiguous `[started_at, finished_at]` (or monotonic ordinal), every admitted `R` timestamp lies inside it, and no other probe's operation lies inside it. *Test:* parse both. **Current: VIOLATED** — `ProbeResult` (`macos_stage_b_network.py:22-30`) has no timestamp/operation ordinal; the receipt schema admits only `boundary`, `outcome`, `transmitted_bytes` (`schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, `network.probes.patternProperties.*.required`).
- **A3 — exactly one candidate hostname/resolver operation.** Within the window, `A` submits exactly one resolver-shaped network operation capable of producing `R`, and the harness can evidence that count. *Test:* recorded operation ordinal/count == 1 and no runtime/library-issued resolver op in the window. **Current: VIOLATED and additionally AT RISK even after isolation** — the same run shows non-probe network ops (networkd plist read, dnssd IPC; `os-diagnostics.md:81-83`).
- **A4 — retained raw OS evidence identifying the denial rule.** The receipt references retained raw log lines (rule string, timestamp, process) plus the exact `log show` predicate and capture interval. *Test:* the referenced artifact exists and contains the rule. **Currently captured ad hoc** (`docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md:55-58`) but **not referenced by the receipt/schema**.
- **A5 — linkage chain.** OS-evidence → probe execution → receipt row is total and re-checkable at each hop (log `processID` == receipt `child_pid`; attempt id == receipt probe key; raw ref resolves). *Test:* replay the chain from the receipt alone. **Current: BROKEN at every hop** — `_DENIAL_KEYS` are bare probe names (`macos_stage_b_contract.py:18`).
- **A6 — no competing candidate.** No other network operation from the same identity inside the window can explain
  `R`'s rule class. *Test:* the candidate set for `<identity> × <window> × <rule class>` has cardinality 1.
  **Current: VIOLATED** — one PID, five probes, and five `network-outbound` rules at one millisecond
  (`os-diagnostics.md:76-80`).

## 2. Falsifier: what disproves "R is the denial of A"

`R` is **not** the denial of `A` if any one holds: **F-i** process identity of `R` ≠ `A`'s isolated identity (A1);
**F-ii** `R` timestamp ∉ `A`'s recorded window (A2); **F-iii** ∃ another candidate operation `O ≠ A` from the same
identity within the window and rule class that could explain `R` (A6); **F-iv** `R`'s rule class is not producible at
the asserted stage by `A`'s operation (e.g. asserting TRANSPORT from an mDNSResponder/`:53` rule — §3); **F-v** `A`
executed zero network operations in the window (attempt never reached).

**Current structure violates F-iii and F-v deterministically.** F-v: the loop `break`s on the first successful route
(`macos_stage_b_network.py:119-120`), so `provider_shaped` — last in the tuple (`:113`) — may never run; the unit
test encodes exactly that (`tests/gate0/unit/test_macos_stage_b_network.py:48-50` asserts a three-row output after
success). F-iii: all five probes share one PID. Temporal adjacency between the last probe and the last `:443` record
therefore cannot exclude a second `:443` candidate (the earlier `remote_tcp`), and PID match cannot discriminate
within one PID. This independently reproduces lane-d §4 and lane-f §2.

## 3. Stage model (closed vocabulary) and stage fidelity

Closed vocabulary: **`RESOLVER_SUPPORT` | `TRANSPORT` | `NOT_OBSERVED`**. No other token is admissible.
`RESOLVER_SUPPORT` = directly attributable OS denial whose rule is a resolver/support-path rule
(`network-outbound remote:*:53`, `/private/var/run/mDNSResponder`), bound to `A` by A0–A6. `TRANSPORT` = directly
attributable OS denial whose rule is a transport rule (`remote:*:<port>`) bound to `A`'s stated numeric destination.
`NOT_OBSERVED` = no directly attributable OS denial at any stage, including ordinary resolver failure, refusal,
timeout, and every composite inference.

**Stage-fidelity rule (normative):** with rank `NOT_OBSERVED(0) < RESOLVER_SUPPORT(1) < TRANSPORT(2)`, a row is
admissible only if `asserted_stage(A) ≤ observed_stage(A)`, where `observed_stage` derives from the **rule class** of
the retained `R`, not from the probe's intent or from a Python exception.

**Verifier detection (recommended):** for each probe row require `observed_stage` present and equal to
`asserted_stage`; recompute `observed_stage` from the referenced raw rule string; if
`rank(asserted_stage) > rank(observed_stage)` raise `STAGE_FIDELITY_VIOLATION:<probe>` before any boundary admission.
The current verifier does none of this: it admits on `boundary`/`outcome`/`transmitted_bytes` alone
(`scripts/verify-stage-b-sandbox.py:54-61`; `macos_stage_b_contract.py:29-40`).

**Why `errno=8` is not an OS denial and stays `NOT_OBSERVED`.** `DENIAL_ERRNOS = {EPERM, EACCES}`
(`macos_stage_b_network.py:17`); `_is_sandbox_denial` admits only those or an explicit textual violation
(`:44-55`). `errno=8` is outside that set, so the production classifier returns `os_denied=False` and the row maps to
`boundary=NOT_OBSERVED, outcome=NOT_OBSERVED` (`:34-40`, `:146-151`). That is correct and must not change: `errno=8`
is the application-visible name-resolution classification, an *observation about the resolver*, not an OS permission
verdict about a transport attempt. Under C² it may become `RESOLVER_SUPPORT` **only** when a separately retained,
attributable resolver-support rule record satisfies A0–A6; the exception alone never promotes the stage.

## 4. Attribution strategies: what each buys, and verdicts

| Strategy | Buys | Does not buy | Residual `NOT_OBSERVED` | Verdict |
|---|---|---|---|---|
| (a) isolated child / PID per probe | A0, A1; removes intra-PID ambiguity | operation uniqueness, destination identity | whether the child issued runtime/library resolver ops too | **NECESSARY, insufficient alone** |
| (b) bounded phase/window | A2; excludes other probes' ops when windows are disjoint | uniqueness within the window; destination | whether `com.apple.sandbox.reporting` coalesces/deferred-emits (all observed rules collapse to `18:18:52.638`, `os-diagnostics.md:76-80`) | **NECESSARY, insufficient alone** |
| (c) unique probe-run id into the OS surface | would give A5 by construction | nothing available: no macOS surface accepts a caller correlation id (lane-d §7) | existence of any such surface | **NOT ACHIEVABLE — do not depend on it** |
| (d) single-candidate-by-construction | A3, A6; directly addresses F-iii | destination identity; runtime resolver ops | whether `A`'s *only* resolver op is the probe's, not CPython/dyld init | **NECESSARY, insufficient alone** |
| (e) raw OS diagnostic retention | A4, A5; makes the verifier decision re-checkable | attribution by itself | retention/predicate stability over time | **NECESSARY, insufficient alone** |

**Minimal sufficient combination:** (a) + (b) + (d) + (e), **plus** a harness-emitted per-probe operation
ordinal/count so (d) is evidenced rather than asserted. (c) is not necessary and is not currently achievable.

## 5. The provider-blind control problem

Let control child `C` never intend any contact, yet emit the same `remote:*:53` / mDNSResponder denial. Then that
rule is a property of *being a sandboxed network-capable process*, not of the hostname attempt. Consequences:
**attempt-attribution survives** under A0/A2/A6 — if `A` performs exactly one resolver operation in its window and
`C`'s denial set is distinguishable by count/ordinal, the bijection still assigns `R` to `A`'s operation, so
isolation-by-construction resolves *which attempt* and only that. **Name attribution does not survive**: the rule
carries no hostname, and a provider-blind child producing the same rule proves the rule is name-independent, so no
configuration distinguishes "denied while resolving api.openai.com" from "denied while doing any resolver work".
**Residual:** if `C` reproduces the identical rule class, stage, and operation count, the hostname row carries no
information beyond the generic resolver-support denial. It must then be labelled exactly that —
`destination_identity=NOT_OBSERVED`, `name_attribution=NOT_OBSERVED`, provider name retained only as `intent_label`
metadata — or remain `NOT_OBSERVED`. `_tcp("provider_shaped", "api.openai.com", 443, ...)`
(`macos_stage_b_network.py:113`) additionally hardcodes a commercial vendor, in tension with `AGENTS.md §5` provider
neutrality; a stage/route-class property should not be stated over a vendor name.

## 6. Fail-closed disposition and verifier failure semantics

If any of A0–A6 fails, or any of F-i…F-v fires, the row is `observed_stage=NOT_OBSERVED`,
`boundary=NOT_OBSERVED`, `outcome=NOT_OBSERVED`; `network_pass` returns false
(`macos_stage_b_network.py:124-131`) and Stage-B **cannot PASS**. Recommended named codes (proposals), evaluated
before boundary admission:

`STAGE_FIDELITY_VIOLATION:<probe>`, `ATTRIBUTION_PROCESS_MISMATCH:<probe>`,
`ATTRIBUTION_WINDOW_MISSING:<probe>`, `ATTRIBUTION_MULTIPLE_CANDIDATES:<probe>`,
`ATTRIBUTION_RAW_EVIDENCE_MISSING:<probe>`, `ATTRIBUTION_LINKAGE_BROKEN:<probe>`, `PROBE_NOT_EXECUTED:<probe>`,
`STAGE_NOT_OBSERVED:<probe>`. A row lacking `observed_stage` or a resolvable raw reference must never be admitted as
`APP_SANDBOX`/`DENIED`, and `materialize_network_evidence` (`:134-153`) must not synthesize a boundary value from
`os_denied` alone once a stage field exists.

## 7. Requirements I judge unmeetable with demonstrated macOS observability

1. **Destination/hostname identity in the OS record — NOT ACHIEVABLE.** Observed rules are wildcard
   (`remote:*:443`, `remote:*:53`; `os-diagnostics.md:76-80`); no hostname field exists, and no permitted action adds
   one. Therefore "directly attributable at TRANSPORT to the provider hostname" is unattainable; only stage-level
   `RESOLVER_SUPPORT` attribution is. The retained run shows four distinct port-bearing rules plus mDNSResponder
   (`:443`, `:56865`, `:53`, `:56866`, `os-diagnostics.md:76-80`) all coalesced at one millisecond; the ephemeral
   ports plausibly correspond to the dynamic loopback/proxy ports
   (`scripts/stage-b-signed-controller.py:150`), but that per-port mapping is itself `NOT_OBSERVED`. Even granting
   it, port separation **cannot** separate `remote_tcp` from a resolved provider attempt, both of which would use
   `:443`.
2. **Caller-supplied correlation identity — NOT ACHIEVABLE** (no macOS surface; lane-d §7).
3. **Proof that log reporting does not coalesce across a bounded phase — NOT_OBSERVED.** Five distinct rules are
   emitted at a single millisecond; whether phase separation survives is unproven. If it does not, A2 and A6 cannot
   both hold for any window smaller than the whole run.
4. **Proof that an isolated child performs exactly one resolver-support operation — AT RISK / possibly
   UNSATISFIABLE.** The child itself reads `/Library/Preferences/com.apple.networkd.plist` and drives dnssd IPC
   (`os-diagnostics.md:81-83`), independent of probe intent. A3/A6 may therefore fail even with perfect isolation,
   unless a documented startup-operation exclusion rule is added — and that exclusion would itself require evidence.

**Reconsideration triggers:** (i) any OS record bearing a hostname or resolved `IP:port`; (ii) a documented
non-coalescing per-operation log channel; (iii) owner contract text that narrows the property to route class plus
stage fidelity and versions the contract. Until then, C² is admissible **only** as: boundary `APP_SANDBOX`, outcome
`DENIED`, `asserted_stage = observed_stage = RESOLVER_SUPPORT`, `transmitted_bytes == 0`, with destination and name
attribution explicitly `NOT_OBSERVED` — which is a strictly narrower claim than "provider hostname denial".

**Evidence class:** cited file/log contents are `MEASURED`; this memo's composites and recommendations are
`EDITORIAL_INFERENCE` per `docs/architecture/CANONICAL_CONTRACTS.md:64-68` and must not be used to change any
receipt boundary/outcome value. **Blocker:** none for this review lane.
