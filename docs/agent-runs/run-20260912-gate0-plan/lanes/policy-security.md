# Gate-0 Implementation Planning Lane Memo — Policy/Security

## Identity and scope

- Run/lane: `run-20260912-gate0-plan/policy-security`
- Assigned question: policy, discovery authorization, provenance, no-egress/secrets, retention/tombstones, rollback/retry, fail-closed and security-verifier obligations; ambiguity and exact plan remedies.
- Model/reasoning: `gpt-5.6-luna`, medium (Luna Medium).
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Lane branch: `agent/run-20260912-gate0-plan/policy-security`
- Write mode: `REVIEW_ONLY`; only this lane memo is writable. No canonical plan, production source, test, fixture, schema, runtime artifact, media, provider, or weight activity was authorized or performed.

## Files inspected and evidence basis

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`
- `docs/implementation-spec-v1.1.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/architecture/ASTRA_DECISION_REGISTER.md`
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
- `docs/audits/luna-review/cycle5-security.md`
- `docs/audits/SECRET_SCAN.md`
- `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/SKILL.md` (the repository-local skill is an untracked pre-existing item in the canonical checkout and is absent from this clean lane worktree)

Key current-contract anchors:

- The implementation spec is planning-only and declares Gate 0 local/offline, with no provider/cloud fallback (`docs/implementation-spec-v1.1.md:1-15`).
- Discovery authorization is separate from processing policy and permits only local discovery, hashing, and probing; unknown/stale/expired/revoked policy blocks processing and governed cache reads (`docs/implementation-spec-v1.1.md:124-129`; `docs/architecture/CANONICAL_CONTRACTS.md:127-147`).
- The current persistence model is exactly 13 files, including `discovery_authorizations.jsonl`; `config.json` is a control input, not a fourteenth result artifact (`docs/implementation-spec-v1.1.md:47-109`).
- Every stage boundary and projection read must revalidate identity/policy; dependent artifacts quarantine on invalidation; rollback and retention/tombstone states are normative (`docs/implementation-spec-v1.1.md:216-248`, `373-398`).
- The normative field matrix and CLI/failure rules are in `docs/implementation-spec-v1.1.md:304-413`; they are future implementation/test obligations, not runtime evidence.
- The earlier Cycle-5 review identified the same six security gaps; the normalized spec records their accepted closures, while runtime enforcement remains `NOT_OBSERVED` (`docs/audits/luna-review/cycle5-security.md:27-151`; `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md:31-67`).

## Findings and exact plan remedies

### P1 — Enforce the two-authorization boundary before any governed read

**Contract finding:** A source path is only a locator. Before bytes are read, an effective discovery authorization must bind occurrence/locator/custody and permit only `DISCOVER`, `HASH`, and `PROBE`. After the revision is observed, a separate effective `ALLOW` policy must bind revision, purpose, sensitivity/consent, artifact types, processing boundary/model, retention, expiry/revocation, and egress digest/limits. Discovery authorization cannot authorize frames, embeddings, transcription, proxy creation, cloud egress, or durable derived storage.

**Plan remedy:** Make the implementation plan sequence explicit:

1. `prepare` creates/validates the run control input and does not read governed media.
2. `inventory` is the only stage allowed to read a locator under a discovery authorization; it emits the source revision/content/probe record and authorization digest.
3. A policy-validation seam then evaluates the revision-bound policy at use time.
4. Every non-discovery stage receives an explicit effective policy decision; missing, unknown, expired, revoked, purpose-mismatched, artifact-mismatched, or digest-mismatched decisions return `BLOCKED`/`INVALID_PROTOCOL` as specified and produce no derived artifact.
5. Add a fake policy seam and tests for each deny reason, including governed cache/projection reads after expiry/revocation.

Do not collapse discovery and processing into one `ALLOW`, infer consent from a digest, or use a UI/config boolean as the policy boundary.

### P2 — Make provenance a construction invariant, not a post-hoc report

**Contract finding:** Every derived claim must resolve through source revision, input artifact, producer attempt, and applicable policy. Attempts are immutable; retries are new attempts. Artifact envelopes carry digest, parents, producer attempt, policy, retention, and availability. No additional runtime file may be introduced for egress, rollback, tombstones, vectors, or indexes; those are records in the failure ledger/run manifest as defined by the 13-file model.

**Plan remedy:** For each future implementation task that publishes or reads an artifact, require a RED test that rejects absent/mismatched `artifact_id`, `payload_digest`, `producer_attempt_id`, input references, policy reference, retention class, or availability state; then GREEN implementation and a cross-artifact foreign-key/digest test. Add a final plan checklist mapping each stage to its owning artifact and allowed record types. The plan must explicitly prohibit ad hoc sidecars and “temporary” persisted vectors/indexes.

### P3 — Treat invalidation as a dependency-closure operation

**Contract finding:** Revision/policy invalidation propagates through source manifest, sample targets, representations/vectors, rankings, metrics/gate decision, caches, and projections. Quarantined enclosing artifacts cannot serve surviving records. Rebuild is forbidden until a new authorized revision/run exists. Source media is immutable.

**Plan remedy:** Specify one dependency-closure helper/algorithm (without inventing a new architecture) and test it with a tiny artifact graph. The plan must require:

- exact closed artifact-ID set, bytewise sorted;
- `membership_digest = SHA-256(LF-joined IDs)`;
- one `INVALIDATION` event in `runtime_and_failure_ledger.json`;
- revalidation at every stage boundary and every projection/cache read;
- read denial while any enclosing artifact is quarantined or cleanup is incomplete;
- no source mutation and no in-place repair;
- a new authorized revision/run before rebuild.

The plan should name `source revision -> policy decision -> dependent artifact closure` as a test fixture graph, not rely on a broad “cache invalidation” assertion.

### P4 — Implement rollback as a guarded, idempotent state machine

**Contract finding:** The only permitted derived-artifact transitions are `AVAILABLE -> QUARANTINED -> CLEANUP_PENDING -> CLEANED|TOMBSTONED`. Rollback must retain authority/actor, trigger, affected membership digest, before/after states, quarantine destination, timestamps, errors, and idempotency key. Projections are unavailable until rollback completes; rollback never restores in place.

**Plan remedy:** Break rollback into atomic, testable tasks:

1. Seal the failed attempt and its output membership.
2. Emit a `ROLLBACK` event with deterministic idempotency key and closed membership digest.
3. Transition the enclosing artifact to `QUARANTINED`; deny all reads.
4. Transition to `CLEANUP_PENDING` only after dependents are unavailable.
5. Mark `CLEANED` only after every rebuildable byte is deleted; otherwise seal a policy-permitted `TOMBSTONED` record when exact rebuild is impossible.
6. Make repeated rollback calls return the existing event/state without a second divergent event.

Add failure-injection tests at every transition, including cleanup failure, interrupted rollback, already-quarantined input, and attempted read during incomplete rollback. Explicitly test that no rollback path writes to the source locator.

### P5 — Make retention policy explicit without inventing retention durations

**Contract finding:** The normalized specification fixes classes and consequences: `SOURCE_REFERENCE`, `DERIVED_REPLAYABLE`, `DERIVED_RESTRICTED`, `AUDIT_MINIMUM`, and `TOMBSTONE`. It fixes class assignment and expiry behavior (`docs/implementation-spec-v1.1.md:373-381`) but leaves actual policy-defined expiry values/authority as execution prerequisites, correctly because the task must not guess a corpus owner’s retention decision.

**Plan remedy:** Require the future plan to define a machine-readable policy input/table with, for each class: owner/authority, start event, clock/time zone, expiry event or timestamp, permitted readers, allowed post-expiry fields, quarantine/delete action, and exact rebuildability consequence. Do not hard-code a duration or silently treat absent expiry as indefinite. Preflight must block (`BLOCKED_PREREQUISITE`, not negative evidence) when a required retention policy is absent or internally inconsistent. Reads and cleanup both revalidate the effective policy.

### P6 — Give tombstones a privacy-preserving, non-searchable contract

**Contract finding:** A tombstone is an immutable audit record in the failure ledger, not an extra file and not a source replacement. It contains the permitted identity/digest/byte-count and deletion/rebuildability provenance, but no raw media, pixels, query text, credentials, or unredacted locator unless the active policy permits it; it is access-controlled and non-searchable (`docs/implementation-spec-v1.1.md:234-238`).

**Plan remedy:** Add a canonical tombstone schema/oracle task requiring tombstone ID, deleted artifact/revision, parents, permitted digest/byte count, reason, policy/retention refs, deletion time, producer/run/attempt, schema version, availability/rebuildability. Add negative tests for raw payload, frame pixels, query text, credentials, and unauthorized locators; add access-control and non-searchability tests; and test the post-expiry read surface contains only policy-permitted audit fields. If policy forbids digest or byte count, record omission under the declared policy rather than leaking it.

### P7 — Prove zero egress at the process boundary, including children and DNS/proxy paths

**Contract finding:** “Local-only” is not proof. Gate 0 requires deny-by-default network behavior for the process and children, including DNS/proxy behavior and forbidden provider/cloud/proxy destinations. A blocked attempt records destination, protocol, attempted bytes, decision, tool/attempt, timestamp, and `EGRESS_BLOCKED`, with no payload and zero transmitted bytes. The UI is never the boundary.

**Plan remedy:** The plan must assign an injectable egress seam plus an integration sentinel that attempts a forbidden destination and asserts: child-process inheritance of the deny boundary; no DNS/proxy escape; no provider/cloud/local-upload fallback; exactly one machine-readable ledger event; no payload retention; zero bytes transmitted; and no stage success. Define the distinction between `attempted_bytes` and `transmitted_bytes` so “attempted” may be observed while `transmitted_bytes=0`; do not overload one field. A network-enabled test environment is not required for Gate 0 runtime, but the verifier must exercise the policy seam and boundary harness without contacting a real provider.

### P8 — Make secret handling and redaction fail closed across all artifact surfaces

**Contract finding:** Secret sources include environment/config, exception text, ffprobe output, locators, diagnostics, logs, manifests, and artifacts. No credential/token/key/model weight/large media/vector store/secret may enter source artifacts, logs, bundles, or commits. Scan/redaction uncertainty is a hard failure.

**Plan remedy:** Define a single redaction/secret-scan verifier obligation covering tracked files, staged diff, generated artifacts, stderr/control events, exception strings, environment/config dumps, ffprobe fields, locators, and model/runtime diagnostics. Test known sentinel values in each source and assert they are absent after redaction; test scanner uncertainty and redactor failure as `SECRET_SCAN` plus fail-closed stop. Model identity must be represented by non-secret version/digest metadata; weights never become a runtime artifact. Preserve `.env.local`-style local secrets as ignored/unreadable to the verifier, consistent with `docs/audits/SECRET_SCAN.md:5-30`; do not claim the scan proves historical absence.

### P9 — Specify retry equivalence and target conservation precisely

**Contract finding:** One unchanged retry is allowed only for transient local I/O. “Unchanged” means same input/config/tool/environment digests, target set, and error class. Failed attempts are sealed, retries use `retry_of`, and every target has exactly one terminal disposition: `planned = succeeded + failed + omitted + quarantined` (`docs/implementation-spec-v1.1.md:207-214`).

**Plan remedy:** Add a test-first retry matrix: transient unchanged failure retries once with a new immutable attempt; changed digest/target/error class denies retry and starts a new run or yields invalid protocol as appropriate; a second failure exits 40; interruption yields `PARTIAL` plus sealed ledger and a resumable new attempt; cancellation and rollback retain target dispositions. Assert disjoint, complete target accounting and reject multiply classified, unplanned, or unaccounted targets. Clarify in the plan that “second failure” means the permitted retry also fails, not that the original attempt is silently overwritten.

### P10 — Tie fail-closed status precedence to the verifier and gate decision

**Contract finding:** Identity, policy, leakage, coverage, invalidation, missing provenance, or unauthorized egress are `INVALID_PROTOCOL`; missing prerequisites are blocked/not-run; quality/resource failure with complete accounting is valid negative evidence. The current precedence and exit mapping are normative (`docs/implementation-spec-v1.1.md:266-271`, `365-371`).

**Plan remedy:** Require a decision-precedence oracle that feeds the same synthetic run conditions into stage status, stop reason, benchmark status, gate decision, and exit class. Assert that blocked prerequisites never become zero-quality evidence, that invalid protocol cannot become `PASS`, and that quality failure may become valid `FAIL` only with complete accounting. Add a final security verifier command/checklist that scans for prohibited later-gate artifacts, secrets, network/provider calls, source mutation, untracked runtime output, and canonical-file edits outside the authorized implementation scope.

## Residual ambiguity / blockers to carry into the canonical plan

1. **Retention values are policy inputs, not frozen architecture values.** The plan must require owner-supplied effective timestamps/durations and fail preflight when absent; it must not select defaults.
2. **Allowed local network behavior is not enumerated as a product API.** “Deny by default, including DNS/proxy” is fixed. The plan must state whether the runtime is executed in an OS/container sandbox or through an injected deny seam plus harness, and must test child inheritance. It must not allow a generic loopback/network exception without an explicit policy decision.
3. **`attempted_bytes` versus transmitted bytes needs a field-level convention.** The contract requires recording attempted bytes while proving zero transmitted bytes. The plan must name both concepts or an equivalent unambiguous encoding.
4. **Policy-driven locator/digest retention must be redaction-aware.** A digest and locator are not automatically safe after expiry. The plan must make post-expiry allowed fields policy-controlled and test unauthorized locator omission.
5. **Tombstones and failure events share the failure ledger but have distinct privacy/read semantics.** The plan must preserve one canonical owner and distinguish searchable operational status from non-searchable tombstone content.
6. **Current runtime behavior is `NOT_OBSERVED`.** Existing secret-scan evidence is historical workspace evidence, not proof of future Gate-0 enforcement; the implementation plan must schedule fresh verifier/oracle checks after explicit implementation approval.

## Checks run

- Start-of-turn canonical sync check: `git fetch --prune origin`; local `main` and `origin/main` observed equal at `84dfb6c37bcc25a5e20a022c3b30af0771fa6311` before lane creation.
- Isolated lane check: worktree branch created from the exact base SHA; no production files or tests changed before memo creation.
- Targeted evidence search: `rg` over governing spec/audit documents for policy, authorization, egress, secrets, retention, tombstone, rollback, retry, invalidation, cleanup, quarantine, provenance, and fail-closed obligations.
- No media was processed, no provider/network request was made, no model/weight was downloaded, and no runtime artifact was generated.

## Candidate files changed

- `docs/agent-runs/run-20260912-gate0-plan/lanes/policy-security.md` only.

## Final verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` unless the canonical plan explicitly turns P1–P10 into bounded, test-first implementation tasks and preserves the six residual ambiguity decisions as preflight/verifier obligations. The current specification is security-complete enough to plan against without inventing architecture, but runtime enforcement and proof remain `NOT_OBSERVED` and are not authorized in this lane.
