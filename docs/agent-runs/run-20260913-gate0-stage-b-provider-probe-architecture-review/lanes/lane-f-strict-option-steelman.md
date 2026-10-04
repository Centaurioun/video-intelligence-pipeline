# Lane F — Strict-option steelman / anti-composite red team

**Child:** `cb83711a-5df8-4896-9c39-66c13fec75ec` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`; also `origin/main@b7ded2e`, `865c55c3`, `95ab12cd`
**Parent verification:** the `_DENIAL_KEYS`/`network_pass` per-key requirement and design spec
`:116/:122` were re-read by the controller. **Dissent preserved** — this lane rejects all three
options and recommends a fourth position. `INTEGRATED` as a dissenting lane.

## 1. Steelman for Option A

- The requirement is a conjunctive enumeration of five attempt classes, each individually requiring
  OS-boundary evidence (design spec `:116`), reinforced by `:122` ("must not silently weaken the
  security contract") and `:119` ("no successful or silent network fallback").
- The receipt encodes that enumeration per-KEY, not per-class: `_DENIAL_KEYS` names all five
  (`contract.py:18`); `:61-64` raises `MISSING_NETWORK_PROBE` / `_NOT_OS_BOUNDARY_DENIAL` per key;
  `network_pass` (`network.py:126-131`) requires that exact five-key set with `os_denied` on every
  row. Accepting B/C requires giving `provider_shaped` a boundary value it did not observe, or
  exempting that key — both are PASS-contract edits; post-provider-probe reconciliation `:52`: "No
  contract relaxation is authorized by this reconciliation."
- B/C's numeric seam is not an independent observation: the diagnostic itself
  (`observability.md:85-98`) concludes the DNS-independent shape "is not semantically distinct from
  generic remote TCP and cannot be accepted as a replacement by the current receipt/verifier without
  an explicit contract decision." If accepted, `provider_shaped` becomes a row fully determined by
  `remote_tcp` — a key that cannot vary independently asserts nothing.
- Evidence-class prohibition: `CANONICAL_CONTRACTS.md:64` — `EDITORIAL_INFERENCE` "does not grant …
  Factual, technical, policy, or export permission"; `:68` — a review decision "does not promote its
  class"; `:66-67` — `NOT_OBSERVED` "describes missing availability, not a class". Writing a
  composite inference into `boundary=APP_SANDBOX`/`outcome=DENIED` converts editorial inference into
  technical security truth.
- **Decisive asymmetry:** a resolver-support denial is obtainable by a build that can still reach the
  provider. macOS emitted three *separate* rules — `network-outbound remote:*:443`, `remote:*:53`, and
  `/private/var/run/mDNSResponder` (`os-diagnostics.md:110-118`). Resolution and numeric transport
  are distinct sandbox rules; when the resolver rule denies, the transport rule is never evaluated.
  A resolver-stage denial is therefore evidence about the resolver rule only, fully satisfiable by a
  profile that permits `remote:*:443`.

## 2. Attack on Option A — `NOT_ACHIEVABLE_IN_ENVELOPE`, and mis-specified

The literal hostname-specific post-DNS transport denial requires resolution to succeed *inside* the
sandboxed child (which the sandbox denies — circular), `connect()` to a provider-owned address, and
an OS denial bound to that attempt. The only routes are `/etc/hosts` pinning (OS-global mutation;
either generic numeric route confusion under a provider label or live-provider dependence),
resolver bypass / direct numeric connect (not hostname-specific), live provider DNS (prohibited), or
entitlement widening (`contract.py:56` requires `network_client=False`, `network_server=False`,
`inherit=False`; widening fails `INVALID_ENTITLEMENT`).

Sharper: hostname-specific transport denial is a **category error**. App Sandbox denies on
socket/route, not on names; the OS records carry no hostname, probe name, or operation sequence. No
OS surface exists on which a name-keyed transport denial could appear. The tightest honest design —
one probe per isolated child with a PID-bound log window — still yields only a staged record when
resolution is denied. Corollary: the better the sandbox works, the less observable A's target
becomes; A rewards the very failure it exists to exclude. Also: `network.py:113` hardcodes one
commercial vendor hostname, in tension with `AGENTS.md §5` provider neutrality; a provider-neutral
property should be stated over route classes, not vendor names.

## 3. Attack on Option C — collapse test and required wording

C as worded collapses into B: `socket.connect` must resolve first, so "earliest relevant stage" is
*always* resolver-support for the provider row and the "or transport" branch is unreachable for the
same reason A is unachievable. C reduces to a resolver-support denial that is generic to the child,
plus zero bytes, plus the four controls.

Collapse construction: a profile that denies the fixed controls but allows a provider-scoped address.
The only numeric transport control is the single fixed sentinel `1.1.1.1:443` (`network.py:109`); one
address cannot bound egress to arbitrary addresses, and a resolver-support denial says nothing about
the address scope of `remote:*:443`. Under that profile C passes while numeric provider egress
succeeds — C is not merely a weaker label but unsound against address-scoped egress.

Wording needed so C does not collapse (all clauses required): (W1) per-probe child isolation with a
PID-bound log window and the raw OS denial line retained, attribution by window exclusivity not
assertion; (W2) stage fidelity — the row asserts only `denied_stage=resolver_support`, and the
verifier rejects asserted-stage > observed-stage; (W3) falsifiability given the other rows — a
reviewer must be able to state a configuration satisfying all four generic controls that still leaves
`provider_shaped` `NOT_OBSERVED`; (W4) route-class closure — evidence the network-outbound denial is
address-independent, not one sentinel address; (W5) the rewritten property is stated and versioned,
with "numeric egress to unprobed addresses unmeasured" recorded as explicit residual. W1, W2, W5 are
satisfiable with current observability; **W3 and W4 are not**.

## 4. Ruling — recommend Option D (fourth position)

- Reject **B**: silent weakening — promotes an `EDITORIAL_INFERENCE` composite into technical
  security truth.
- Reject **C**: the collapse test shows it is B, and it is unsound against address-scoped egress;
  W3/W4 unsatisfiable in envelope.
- Reject **A as a requirement**: `NOT_ACHIEVABLE_IN_ENVELOPE`, category error, and it rewards the
  failure it exists to exclude.
- **Recommend Option D:** keep fail-closed NEEDS_WORK, record the limitation as terminal-in-envelope,
  and escalate as a **contract decision rather than an evidence decision**. Retain
  `contract.py:18, :61-64` and `network.py:124-131` unchanged; `provider_shaped` stays
  `NOT_OBSERVED`/`errno=8`; Stage B stays
  `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no
  `CERTIFIED_CANDIDATE_SHA`. Record two separate findings: (i) PROPERTY — four classes plus resolver
  support are `APP_SANDBOX`/`DENIED`/zero bytes, the provider-intent transport stage stays
  `NOT_OBSERVED`; (ii) CONTRACT — design spec `:116` as operationally implemented is self-defeating,
  requiring resolution to succeed in order to deny transport inside an environment built to deny
  resolution. Escalate to the owner: (a) narrow the property to route classes and version the
  contract (dropping the vendor-named probe), or (b) retain A and accept permanent NEEDS_WORK pending
  an explicitly authorized environment change.

Residual risk of D: it holds Gate-0 promotion at NEEDS_WORK indefinitely over what is plausibly a
specification defect rather than a real security gap — the other four probes plus zero bytes already
support the bounded no-egress claim — so D over-conserves and can stall the four-Gate bootstrap. The
counterweight is that D needs no re-run, no new authority, and no receipt change.

Falsifiers that would overturn D: (F1) an isolated provider-intent child producing an OS denial
record at the TRANSPORT stage bound to its PID with `connected=false` and `transmitted_bytes==0`;
(F2) a demonstration that some configuration satisfies all four generic controls plus resolver denial
while permitting numeric egress to an arbitrary address; (F3) owner-issued contract text defining the
required stage and explicitly accepting a bounded staged claim.

## 5. NOT_OBSERVED / evidence class

`NOT_OBSERVED`: any provider-intent TRANSPORT-stage OS denial; whether `network-outbound` denial is
address-independent (only `1.1.1.1:443` was ever probed); whether the sandbox profile / entitlements
plist contains host- or address-scoped exceptions (the SBPL profile and plist were not read, so "no
host-scoped exception" is `NOT_OBSERVED`); whether a provider-blind control child reproduces the
resolver denial set; whether the retained signed run's provider child would have reached transport
had resolution succeeded.

**Evidence class of this memo:** its composites are `EDITORIAL_INFERENCE` per
`CANONICAL_CONTRACTS.md:64`; only cited file/log contents are `MEASURED` observations. This memo must
not be used to change any receipt boundary/outcome value.
