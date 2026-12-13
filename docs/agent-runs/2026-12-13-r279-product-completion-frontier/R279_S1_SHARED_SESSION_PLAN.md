# R279-S1 Shared Personal Local Search Session Plan

**Status:** frozen for implementation against the assembled R279 base

## Base and ownership

- Assembled integration base: `69315bcb880681d4e0f2f4a63444658871bf2ef7`
- Tree: `01267613cccf12d90993ad79c7b1e35ae91ee46e`
- Parents, in order: Controller receipt checkpoint `816887f1dd899f6a5eae9aaf6844fdc9c80cab6e`; accepted P1 candidate `7cfd37f8f30200046a1fc8ff2c1030e7a6584d31`.
- Sole shared-session writer: R279 Controller.
- Primary implementation paths: `src/vip_fvs/personal_local_search_session.py`; `tests/vip_fvs/unit/test_personal_local_search_session.py`.
- No P2/P3 adapter source edits until this candidate is accepted. N2 retains its exclusive five Swift paths.

## Frozen interface

```python
class PersonalLocalSearchSessionAuthorization:
    @classmethod
    def from_canonical_bytes(cls, raw: bytes, *, expected_sha256: str): ...

def initialize_new_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization,
    startup: PersonalLocalStartupConfig, startup_raw: bytes,
    completion_raw: bytes, state_root: Path,
    direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession: ...

def open_existing_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization,
    startup: PersonalLocalStartupConfig, startup_raw: bytes,
    completion_raw: bytes, state_root: Path,
    direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession: ...

class PersonalLocalSearchSession:
    def search(self, query: str, *, top_k: int) -> tuple[object, PersonalLocalSearchEvidence]: ...
    def close(self) -> None: ...
```

The two lifecycle functions are deliberately distinct. New initialization is called only by trusted local startup composition. Reopening verifies the exact existing parent commitment and ledger and must never create replacement state. MCP and desktop receive only the already-open typed session and send `query` plus `top_k`; they receive no authority, path, or callback parameter.

The closed parent JSON field set is: `schema_id`, `authorization_mode`, `authorization_reference`, `session_id`, `generation_id`, `revision_id`, `attempt_id`, `startup_sha256`, `reservation_sha256`, `build_evidence_sha256`, `artifact_inventory_sha256`, `source_sha256`, `source_revision_id`, `query_implementation_sha256`, `session_implementation_sha256`, `runtime_identity`, `model_identity`, `direct_modality_identity_path`, `direct_modality_identity_sha256`, `state_root_path`, `state_root_device`, `state_root_inode`, `operation_scope`, `issued_at`, `expires_at`, `max_top_k`, `query_budget`, `constructor_budget`, `max_wall_clock_seconds`, `max_rss_bytes`, `max_mps_driver_bytes`, and `max_temp_bytes`. The record independently pins one generation/revision and attempt; stable session ID and delegated owner reference; startup, reservation, completion, artifact inventory and source commitments; current P1 query implementation digest; current session module digest; runtime/model identity; exact direct-modality identity file and digest; canonical external attempt/state root plus device/inode identity; search-only operation; issuance/expiry; resource ceilings; maximum `top_k`; finite query and constructor budgets. Reject extra/missing fields, duplicate keys, noncanonical JSON, digest mismatch, invalid scope, and out-of-range values. Parent authorization trust comes from trusted local startup; its digest supplies integrity and identity, not a claim of protection from the trusted owner.

## Durable accounting and execution

Use a session-specific namespace below the existing external `personal-local-search-attempts` state area under the authorized attempt root. Reuse `personal_local_video.py` no-follow directory opens, exclusive creation, `.state.lock`/`flock`, bounded regular-file reads, and fsync primitives. Initialization creates the namespace exclusively and writes the canonical parent commitment. Opening checks that the namespace and exact parent record already exist. Missing, partial, corrupt, mismatched, replaced-root, or unexpected state fails closed. This design does not claim resistance to deliberate rollback/deletion/replacement by the trusted local owner.

Each `search` validates query, top_k, generation retention, parent expiry, current P1/session implementation pins and state-root identity; serializes a budget check; and durably writes one unique query/constructor reservation before execution. The write is the debit: failures and crashes do not refund it and there is no implicit retry. Valid complete reservations remain consumed if no P1 child was reached. Actual constructor and query-encoding observations are appended as separate outcome records and never inferred from reserved budget.

Derive a unique one-shot child with existing `prepare_personal_local_search_authorization`; bind its exact query digest/top_k, parent/session/attempt lineage in the existing delegated reference and external reservation record, authorized generation/revision, P1 implementation/runtime/model identity, and limits/expiry no greater than the parent or verified generation retention. Pass that child through existing `prepare_persistent_personal_local_search` and `execute_prepared_personal_local_search`. Reuse the current CLI-private loader and query-owned temporary sampler through a private session-owned composition path; no adapter-controlled runtime/authority callback. Record actual P1 evidence after execution. Close only releases local process resources.

No new result DTO, P1 auth format, snapshot verifier, ranking engine, global authorization registry, supervisor, remote approver, resident model service, or multi-generation ranking. One generation/revision per session; multi-source aggregation remains the next product frontier.

## TDD acceptance sequence

1. **RED — parent contract:** canonical closed fields, digest pin, invalid field/scope/runtime/source/state-root/implementation/expiry/budget refusal.
2. **RED — lifecycle:** exclusive new-session creation; distinct reopen; absent/corrupt/mismatched existing state never initializes; changed state-root device/inode refuses.
3. **RED — durable budget:** two different queries under one parent yield distinct child digests/attempts and consume cumulative budget; exact exhaustion; failure between debit and P1 child consumption leaves debit spent; no retries/refunds.
4. **RED — concurrency:** independent processes racing for the last query/constructor slots cannot overspend. Reservations serialize under the existing filesystem lock.
5. **RED — scope:** child expiry, resource ceilings, top_k, generation/revision, source/evidence and implementation identities cannot exceed/change the parent; invalid and expired requests stop before constructor.
6. **RED — shared-to-P1 path:** two model-free searches execute actual accepted P1 prepare/consume/snapshot/ranking code on synthetic fixtures; source attribution, integer PTS, rational timebase and evidence classes remain intact; no video-window encoder/build is called and sealed artifact inventory is unchanged.
7. **RED — evidence semantics:** reserved query/constructor budgets are separate from actual constructor/encoding counts, including crash/unobserved outcomes.
8. **GREEN/regression:** existing exact P1 86-test suite remains green; new session tests pass; CLI standalone behavior remains covered. Run workspace verifier, runtime bootstrap/import-origin check, and redacted Gitleaks over the candidate range before publication.

## Integration and stop conditions

Only the two primary paths above may change unless a concrete, evidenced need requires the Architect-authorized narrow extraction in `cli.py`, `personal_local_search.py`, and existing focused P1 tests. If required, record exact changed API/path before editing and preserve CLI behavior; recompute P1 implementation commitments and rerun P1 acceptance tests. Any inability to reuse P1 auth/storage semantics without a second child format is a stop-and-report contract blocker. After the signed candidate is independently reviewed and published, request `READY_FOR_R279_SHARED_SESSION_FINAL_ADJUDICATION`; only then can P2 and P3 start on disjoint adapter scopes.
