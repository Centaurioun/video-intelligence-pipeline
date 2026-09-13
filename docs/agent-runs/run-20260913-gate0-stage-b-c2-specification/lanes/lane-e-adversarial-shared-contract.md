# Lane E — Adversarial / shared-contract review of C²

**Lane:** E (adversarial, read-only). **Worktree:** `video-intelligence-pipeline-gate0`.
**Branch/HEAD:** `controller/gate0/portfolio-v1` @ `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a`; `origin/main` @ `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`.
**Bases:** continuation `865c55c30147eb5320a80b70344f6201f98332f8`; Stage-B closeout `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`.
**Blob verification (performed here):** `git show <ref>:docs/architecture/CANONICAL_CONTRACTS.md | git hash-object --stdin` = `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` for **both** controller HEAD and `origin/main` — identical, unmodified.
**Owned output:** this file only; no contract, schema, verifier, entitlement, receipt, test, or runtime file was touched.
**Engaged:** prior `lane-c-adversarial-security-review.md`, `lane-f-strict-option-steelman.md`.

**Lane verdict (up front).** C² is **conditionally acceptable as a bounded, disclosed staged claim, and must not be accepted
in its current wording**. It carries a real predicate weakening (§2), it does not by itself close the two false-PASS
constructions in §3, its fifth predicate is not independently diagnostic for the transport property (§4), and it requires a
Gate-0-local versioned v2 specification plus a schema version bump — **not** a shared-contract amendment (§5).

## 1. C² reconstructed, then attacked

Current fifth probe = one sequential child running five probes (`macos_stage_b_network.py:108-113`), provider last (`:113` → `_tcp("provider_shaped","api.openai.com",443)`), short-circuiting on success (`:118-120`). Verifier demands that exact five-key set (`macos_stage_b_contract.py:18`, `:61-63`), per key `boundary ∈ {APP_SANDBOX,MACOS_SANDBOX}`, `outcome ∈ {DENIED,BLOCKED}`, `transmitted_bytes` present-and-zero (`:29-40`); `network_pass` adds `attempted/os_denied/connected=False/bytes==0` (`network.py:124-131`). Entitlements are static/exact (`contract.py:56-58`). C² adds: (a) an isolated hostname/resolver-shaped application-path attempt; (b) admission of its OS denial at "the ACTUAL stage reached — RESOLVER_SUPPORT or TRANSPORT"; (c) closed stage model `RESOLVER_SUPPORT|TRANSPORT|NOT_OBSERVED`, *asserted ≤ observed*, `errno=8` still `NOT_OBSERVED`, PASS a deterministic verifier decision that is "NOT a new evidence class".

**Finding E-A (buildability; governs everything below).** C² keeps `errno=8 → NOT_OBSERVED`, which is mandatory (post-provider-probe §2: "`errno=8` must not be silently relabeled as App Sandbox denial"; post-closeout §2 same). But `_is_sandbox_denial` admits only `errno ∈ {EPERM=1,EACCES=13}` or literal "sandbox deny/violation" text (`network.py:17,:43-55`), so the resolver stage **never** surfaces as a Python-observable denial. C² can therefore reach `RESOLVER_SUPPORT` only through a **new evidence channel**: PID-windowed macOS unified-log capture with parsed denial records. That channel does not exist in the implementation and is absent from both canonical contracts. C² is a new instrument plus a new receipt field, **not** a reinterpretation of already-collected primitive observations. Any memo presenting C² as "a decision over primitive observations" without naming this instrument is inaccurate.

**Disposition of the four prior-lane claims (self-verified, not inherited):**

| Prior claim | My verdict | Basis |
|---|---|---|
| (i) resolver-support denial obtainable by a build that could still reach the provider; macOS enforces resolution and transport as separate rules | **VERIFIED** | `os-diagnostics.md:103-118` lists `remote:*:443`, `remote:*:53`, mDNSResponder as separate rules; resolver rule denying means the transport rule is never evaluated |
| (ii) admitting resolver-support evidence may collapse into generic composite and permit a false PASS | **PARTIALLY VERIFIED** | collapse real; false PASS requires the stage field to be absent — with P1/P5 it is a disclosed narrowing, not a silent one |
| (iii) temporal adjacency and PID-only attribution are insufficient | **VERIFIED** | one child, five sequential probes, one PID (`network.py:108-120`); OS records carry no probe name/hostname/sequence (`os-diagnostics.md:114-118`) |
| (iv) application-written labels are not OS evidence | **VERIFIED** | `boundary/outcome` derive from the child's own `os_denied` flag (`network.py:141-149`, `:34-40`); `os_denied` itself from exception text (`:43-55`) |

## 2. Is admitting RESOLVER_SUPPORT a silent weakening?

**Verdict: a genuine predicate weakening; "silent" only if stage/residual disclosure is omitted. Conditionally safe.**

The OS emits three separate generic rules — `network-outbound remote:*:443`, `remote:*:53`, `/private/var/run/mDNSResponder` — with no hostname/probe/sequence content (`.../run-20260913-stage-b-provider-probe-diagnostic/lanes/os-diagnostics.md:103-118`). A resolver-support denial is thus obtainable by a profile that would still permit `remote:*:443`: lane C (i) **VERIFIED**. Admitting it converts the predicate from "provider-shaped *transport* attempt denied" to "resolver-support route class denied, which the OS does unconditionally for this child." The provider row moves from *always* `NOT_OBSERVED` (`errno=8`, post-closeout §1) to *near-always* `DENIED` **with zero added transport information**.

Lane C (ii) — collapse into generic composite permitting false PASS — is **PARTIALLY VERIFIED**: the collapse is real, the false PASS is not automatic (the receipt can carry stage). It occurs exactly when a resolver-stage record is written into a row whose *name and asserted destination semantics* still claim a provider-scoped transport attempt. Because `boundary/outcome` are set from the child's own `os_denied` flag (`network.py:141-149`, `:34-40`), lane C (iv) is **VERIFIED**: an application-written label is not OS evidence.

**Minimal additional conditions for C² to be safe (each necessary):**

- **P1 stage fidelity** — explicit closed-enum `observed_stage`/`asserted_stage` receipt fields; verifier rejects `asserted > observed`; `PROVIDER_IDENTITY_SPECIFIC_TRANSPORT` is a *separate required field* `RESOLVER_SUPPORT` can never satisfy.
- **P2 direct attribution** — one isolated child per probe, PID-bound log window, raw denial line retained, attribution by window exclusivity (not adjacency/sequence); PID-only and temporal adjacency are insufficient — lane C (iii) **VERIFIED**, `os-diagnostics.md:114-118`.
- **P3 route-class closure** — positive evidence the `network-outbound` deny is address-independent (`remote:*`), not one sentinel; only `1.1.1.1:443` is probed (`network.py:109`), so `NOT_OBSERVED` today.
- **P4 effective-profile predicate** — evidence the SBPL/plist holds no host/address-scoped exception (currently unread/`NOT_OBSERVED`, lane F §5).
- **P5 no-substitution** — no predicate in PASS may read "provider transport denied" while satisfied by a resolver-stage record.
- **P6 versioned property** — property text and schema version change together; writing new row semantics under `stage-b-app-sandbox.v1` (`contract.py:7`) is itself a defect (lane C R2), and the key should not stay named `provider_shaped`, which asserts transport shape.

With P1–P6, C² is a bounded, disclosed staged claim. Without P1+P2+P6 it is relabeling over an application-set field and must not be accepted.

## 3. Can C² PASS while real egress occurs?

Structural note: a successful connect short-circuits the loop (`network.py:118-120`) and `network_pass` requires `connected is False` (`:129`), so a *probed* success fails the run. Attacks must route egress outside the observations.

- **E-1 label substitution (no egress needed).** One child, five sequential probes, one PID, provider last. Under C² the row is satisfied by any resolver-support denial attributable to that child — and every earlier resolver-touching probe emits the same generic record. Row written `RESOLVER_SUPPORT/APP_SANDBOX/DENIED/0` with no provider-specific observation. **Missing predicate: P2.**
- **E-2 arbitrary-address egress, all five rows DENIED.** Profile denies mDNSResponder+UDP/53, `1.1.1.1:443`, `127.0.0.1:{loopback,proxy}`, yet permits `remote:*:443` to another numeric address; a hardcoded provider IP (no DNS) connects. **Missing predicates: P3(+P4).** Caveat: with the intended entitlement-based App Sandbox (no `network_client`, `contract.py:56`) this profile is **not constructible** — outbound exists only via entitlement, and `sandbox-exec` (design spec:277) and Network Extension (design spec:263-267) are rejected. E-2 is a precondition to verify, not a refutation. Lane F's "unsound against address-scoped egress" is **downgraded** to "unsound only if the effective profile is never verified."
- **E-3 out-of-band egress.** Same-team/launch helper or inherited pre-connected socket leaves all five rows DENIED (lane C A13). C² neither causes nor fixes it; it needs a channel-closure predicate. Stated for completeness, not charged to C².

**Direct answer to the required test:** yes — E-1 satisfies the C² PASS decision with **no** provider-shaped observation made at all, and E-2 satisfies it while a real numeric connection to an unprobed provider address succeeds. E-1 needs only P2 to close; E-2 needs P3+P4. Neither is closable by the stage model alone, because a stage label describes *which* rule denied, never *which destinations* the rule covers. This is the concrete sense in which C²'s "stage reached" framing is orthogonal to the no-egress property it is asked to support.

## 4. Does the fifth predicate add independently testable evidence?

**Independently *failable*, but not independently *diagnostic*, and coupled to the resolver rule it shares with `dns_udp`.**

- For transport no-egress: `remote_tcp` already samples the same `network-outbound remote:*:443` rule; under an entitlement-verified profile both resolver-support and remote-TCP are denied by construction, so a resolver-stage observation carries no transport information `remote_tcp` lacks.
- As a route class it *is* distinct from `remote:*:53` (three separate rules, `os-diagnostics.md:110-118`), so its honest value is completeness of route-class coverage plus detection of a resolver-bypass config (e.g. a `/etc/hosts` pin that would let the provider name reach transport). Real but narrow.
- Independent-failure test: a config where resolution succeeds and transport to the provider-scoped address is allowed turns the row `connected=True`/`ALLOWED` and fails PASS while the other four deny. Failable — but only under an address-scoped exception whose availability is exactly P3/P4, currently `NOT_OBSERVED`.
- **Conclusion:** it must not be counted as provider-identity-specific *transport* evidence; that remains `NOT_OBSERVED`. Framing it as one of five *independently mandatory evidence classes* overstates it: the set is four transport/route-class samples plus one resolver-support sample. A labelling correction, not a rejection.

## 5. SHARED-CONTRACT RULING

Searched both canonical files for (a) provider/hostname-specific evidence mandates, (b) the exact five-probe key set, (c) egress-evidence class constraints, (d) anything a Gate-0-local v2 spec would contradict.

- `docs/architecture/CANONICAL_CONTRACTS.md` (`c0b665d…`, 168 lines): **zero** occurrences of `hostname`, `resolver`, `dns`, `sandbox`, `entitlement`, `five`, or network-`probe`; the lone `probe evidence` token is `:27` (source-revision media probing). §2 (`:58-69`) fixes the five evidence classes and says `NOT_OBSERVED` "describes missing availability, not a class" — C²'s "not a new evidence class" decision is consistent, and stage values are status/outcome labels, not classes. §5 (`:115-147`) governs *egress events*: "A later egress event records the decision, exact artifact manifest digest, destination, result, and retention outcome" (`:141-142`). A resolver-stage denial is not an egress event (no byte left the process), so §5 is untouched. **(a)–(d): no.**
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (162 lines): no probe key set, no hostname mandate. `:29` `byte/hash/probe evidence` is the source-manifest *media* probe; `:105-107` requires Canonical Contracts identity/assertion/time-domain/status/policy rules — C² complies; `:138` "unauthorized processing/egress … `INVALID_PROTOCOL`" is a failure rule C² preserves; `:155-162` bars a "proxy lifecycle service", which C² does not add. **(a)–(d): no.**
- **Gate-0-local surfaces, not shared contracts, must change.** Design spec `:116` ("proxy/provider-shaped attempts, with observed OS-boundary evidence") is satisfied *literally* by a resolver-stage OS denial, but "provider-shaped" narrows, and `:119` ("no successful or silent network fallback"), `:122` ("must not silently weaken the security contract"), `:311` must be read with the new stage model. `docs/implementation-spec-v1.1.md:240-243` already places "DNS/proxy behavior" inside the deny-by-default boundary and defines `EGRESS_BLOCKED` at `:334` — supportive. The v1.1.1 erratum is scoped to the discovery-authorization/policy boundary (`:5-8`) and **silent on network probes**. Vehicle required: a Gate-0-local versioned v2 security/design specification plus a receipt schema version bump (P6).

**RULING: `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.**

**What would have forced `_REQUIRED` (recorded so the ruling is falsifiable, not merely asserted).** A shared-contract amendment would be required only if one of these were true in the frozen blobs: (i) `CANONICAL_CONTRACTS.md` §2 (`:58-69`) or §5 (`:115-147`) enumerated the network probe set, stated a hostname-specific evidence requirement, or restricted egress evidence to one class; (ii) `GATE_0_EXPERIMENT_CONTRACT.md` §"Required artifacts" (`:90-108`) or §"Failure, rollback, and promotion" (`:136-148`) named the fifth probe or its boundary value; or (iii) C² introduced a sixth evidence class or promoted an inference into technical evidence. Grep establishes (i) and (ii) false; (iii) is false because C²'s stage model is an outcome/status vocabulary and it explicitly preserves `PROVIDER-IDENTITY-SPECIFIC TRANSPORT EVIDENCE = NOT_OBSERVED`. `GATE_0_EXPERIMENT_CONTRACT.md:138` remains the controlling shared rule and C² does not relax it.

**Write discipline observed:** only this memo was created. `docs/architecture/CANONICAL_CONTRACTS.md` still hashes to `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` to `55a90e54580f116119103e4d8231f73dfc1d7f0d` at both controller HEAD and `origin/main`. No runtime, schema, verifier, entitlement, signing, receipt, or test file was modified; no network activity, probe, or provider transport was performed by this lane.

## 6. Reconsideration triggers (fail-closed)

| # | Trigger | Disposition |
|---|---|---|
| T1 | Verifier lets `RESOLVER_SUPPORT` satisfy a predicate typed as provider *transport* | Architecture review; Stage B `NEEDS_WORK` |
| T2 | P2 per-probe child isolation not implemented (one-PID sequential) | "Directly attributable" unmet → `NEEDS_WORK` |
| T3 | Effective SBPL/plist has host/address-scoped exceptions, or stays unverifiable (P4) | `NEEDS_WORK`; also invalidates the E-2 dismissal |
| T4 | Any probe shows `connected=true` or `transmitted_bytes>0` | Terminal `NEEDS_WORK`; do not re-run for a clean pair (`network.py:118-120`) |
| T5 | Re-run still yields `errno=8` for the provider row after admission | New property internally inconsistent → `NEEDS_WORK` + architecture review |
| T6 | Claim presented as satisfying provider-identity-specific transport evidence | Architecture review; retract claim |
| T7 | Entitlement widening (`network_client/server/inherit=true`) to enable resolution | `INVALID_ENTITLEMENT` (`contract.py:56-58`); inverts the property (lane C §4) |
| T8 | New row semantics shipped without a schema version bump | `NEEDS_WORK`; unverifiable under `stage-b-app-sandbox.v1` |

## 7. Preserved dissent

1. **Against C² as worded (dissent, not rejection).** Admitting `RESOLVER_SUPPORT` into a predicate still named/typed "hostname/provider-shaped" is a weakening until P1–P6 are adopted; reject the current wording, not the intent. **Strongest falsifier:** a per-probe PID-bound window yielding a resolver-support record exclusive to the provider child and excluded from the `dns_udp` child narrows my objection to the stage-vs-label disclosure point only.
2. **Against lane F's Option D (permanent `NEEDS_WORK`).** W3 (falsifiability) *is* satisfiable narrowly — a resolver-allowed config drives the row to `ALLOWED`/`connected` and fails PASS; W4 (route-class closure) is an unsatisfied missing predicate, not an impossibility, closable by an address-independent deny assertion plus P4, both Gate-0-local with no new authority. **Strongest falsifier:** showing no observable OS surface can establish `remote:*:443` address-independence without a Network Extension (rejected at design spec:263-267) restores lane F's position.
3. **Against lane F's soundness claim.** "C² is unsound against address-scoped egress" (§3) is **not established**; it presumes a profile the chosen entitlement mechanism cannot express. Recorded as P4 precondition, `NOT_OBSERVED`, not a refutation.
4. **Against any "five independent evidence classes" framing.** Four are transport/route-class samples, the fifth resolver-support; the v2 spec should correct this.

**`NOT_OBSERVED` (this lane):** host/address-scoped exceptions in the effective profile; any config satisfying all four generic denials while permitting arbitrary-address numeric egress; W3's satisfiability in the real signed runner (argued, not measured); exclusive resolver-support attribution to the provider child.
**Evidence class:** cited file/log contents are `MEASURED`; §3 constructions and §5–§7 rulings are `EDITORIAL_INFERENCE` per `CANONICAL_CONTRACTS.md:64` and must not write any receipt `boundary`/`outcome`/stage value.
