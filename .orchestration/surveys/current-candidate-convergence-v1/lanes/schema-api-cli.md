# Lane: schema / API / CLI convergence

## Scope and snapshot

- Lane base: `72c71b7474968fa2dc88ecf9145489226a4cc986` (`main` = `origin/main` after fetch; clean at inspection).
- This is a read-only survey of main plus named local execution refs. No product/test behavior was run or changed.
- Current main contains Gate 0 and Gate 3/VIP-FVS code, but not `src/gate1/` or `src/gate2/`. Those Gate 1/2 sources are on the Root-I–O execution candidate lineage, so do not describe them as current mainline APIs.

## Provenance relevant to this lane

| Ref | Exact tip | Relevance |
|---|---|---|
| `main` / `origin/main` | `72c71b7474968fa2dc88ecf9145489226a4cc986` | synchronized survey base; Root G+H integration only at this point |
| `execution/software-architecture-completion-20260925-v1/root-o-final-recertification-v1` | `79770e70472b261b94dd53acaf0b13a4ba720a57` | cold recert found `PROB-ROOT-O-RECERT-001`, a direct-service authorization bypass; candidate was not mutated |
| `execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1` | `30ba5837a20885f262aff49338789b4b61a0be64` | explicitly blocked before implementation: required sanctioned Python 3.11.9 missing; no implementation candidate, review, or recertification |
| `execution/software-architecture-completion-20260925-v1/root-o-remediation-convergence-v1` | `d9cd3b5275715821e39465d1ec5bc7d1dd84723b` | candidate merges `a091e299…`, `4cc4f376…`, and `1fd7d53…`; exact handoff says tested candidate but leaves `PROB-ROOT-O-012` (Root-G malformed timestamp alias) `BLOCKED_VERIFICATION`; not canonical main |
| `execution/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation` | `79770e70472b261b94dd53acaf0b13a4ba720a57` | R1 exact temporal parser change is present at this tip; separate from unresolved Root-O-RECERT-001 API boundary |

Do not use the `root-o-remediation-convergence-v1` handoff’s candidate-tested statement as closure of the authority bypass: its listed merge inputs do not include the authority remediation, and the latter’s own handoff records no source/test changes.

## Contract and producer/consumer map

- **Gate 0 schema/API:** `src/gate0/contracts/types.py` defines typed records and `src/gate0/contracts/validator.py` is the validation surface. `src/gate0/cli.py` and stage producers emit persisted artifacts consumed by `scripts/verify-gate0.py` / workspace verifier. Keep schema validation, producer output construction, and verifier interpretation in sync; these are separate producers/consumers, not interchangeable evidence.
- **Gate 1/2 candidate APIs:** candidate lineage adds `src/gate1/*` and `src/gate2/*`, with module-level artifact/verify APIs and no standalone Gate-1 CLI (Root-O cold lane J marks CLI compatibility N/A). Gate 2 bundles/verification have their own owner remediation state (`PROB-ROOT-O-012` concerns timestamp normalization, not a CLI contract). Keep their schemas and verifiers attached to their exact candidate tip, not main.
- **Gate 3 receipt path:** `src/gate3/runmanifest.py` produces run/module execution records consumed by `src/gate3/receipt.py`; receipt logic re-derives claimability from persisted manifest, verifier attestation and measurement records. `receipt.py` intentionally re-exports selected runmanifest helpers to avoid duplicate derivation. Producer summaries/booleans alone must not become receipt authority.
- **VIP-FVS real-source path:** `src/vip_fvs/cli.py::_prepare_real` loads `PilotAuthorization`, invokes `require_prepare_authorization` before runtime construction and again with runtime semantic-space identity, then calls the service. `src/vip_fvs/real_source_service.py::prepare_real_source` is separately exported in `__all__` and accepts direct callers. Its `_validate_prepare_authorization` checks selected mapping values but does not invoke the owner envelope validator or enforce `PilotAuthorization` type, `record_digest`, `policy_digest`, `scope_digest`, or mandatory expiry. It also permits `selected_stream_index=None` to avoid a stream binding comparison. This is the confirmed `PROB-ROOT-O-RECERT-001` bypass: CLI checks do not protect the service API.
- **Source/workspace resolution:** CLI resolves paths and performs authorization checks, while service code independently creates index/output/run paths and probes source. Convergence must bind canonical resolved paths and source identity at the service boundary as well as in CLI; avoid having wrapper and direct API accept different authorization semantics. Gate-3 receipt/verifier paths also resolve persisted artifact references, so preserve path/provenance bindings through manifest-to-receipt consumption.

## Convergence risks and required dispositions

1. **Load-bearing open API defect:** Do not mark `PROB-ROOT-O-RECERT-001` resolved from the CLI tests or from the unrelated candidate convergence merge. The authorized remediation attempt at `30ba5837…` stopped at environment preflight without a candidate. A later scoped repair must make the service consume validated typed authorization (including record/policy/scope digests, expiry, selected stream scope) and test direct API bypasses; then rerun recertification on the exact repaired candidate.
2. **Parallel producers of authority:** CLI, service, policy/authorization loader, Gate-3 adapters, runmanifest, and receipt each carry some identity/provenance. Treat the authoritative loader/validator and verifier/receipt derivations as canonical; remove or constrain weaker duplicate checks only under a bounded repair task. Do not infer that wrapper checks secure exported lower-level functions.
3. **Gate-0 vs later Gate schemas:** Gate-0 is an approved narrow local synthetic runtime; Gate-1/2/3/VIP-FVS branches add later contracts. Keep Gate-0 verifier flags and artifact schemas stable; do not pull later-gate capabilities into it during convergence.
4. **Cross-branch source overlap:** `root-o-remediation-convergence-v1` and the Root-O source/auth/ordinal branch both touch `src/vip_fvs/real_source_service.py`, `src/vip_fvs/cli.py`, and Gate-3 receipt/verification-adjacent surfaces. Reconcile by exact commit/path diff before integration; the temporal service edits do not demonstrate authorization closure. Preserve each handoff’s base/head and open Problem ids.
5. **Receipt/API claimability:** Keep status labels, verifier attestation, persisted measurement, subject/source digest, attempt identity, and runmanifest as independent bound inputs. Do not let a CLI exit code or in-memory result promote an unclaimable receipt.

## Evidence limits

This memo records source/ref inspection and the cited durable handoffs. It does not assert fresh test results, current remote status of non-main execution refs, Gate promotion, real-media execution, or closure of any open Problem.
