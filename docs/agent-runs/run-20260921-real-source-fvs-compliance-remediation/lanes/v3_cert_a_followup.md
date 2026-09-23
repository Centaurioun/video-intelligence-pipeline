# V3 certification lane A follow-up

status=NEEDS_WORK
base_sha=d46a04b2e99dde66de5a378c79a329ed082ece9c
scope=follow-up certification of undefined-ref fix, owner authorization, and stream cross-check

## Resolved from prior certification

- `real_plan.py` now compares `pinned_evidence_digests` against
  `{rid: summary["evidence_digest"]}`; the previously reported undefined
  `ref` is gone.
- CLI now calls `load_pilot_authorization()` and the extended authorization
  loader verifies the canonical `record_digest` preimage.
- Preview verification now checks producer stream identity against the fresh
  measured stream (`PRODUCER_STREAM_MISMATCH`).

## Remaining blockers

1. The owner authorization's selected stream is not carried into the REAL
   request. `_prepare_real()` loads `owner_authorization.selected_stream_index`
   but omits it from the derived authorization mapping and does not set
   `RealSourceRequest.selected_stream_index`. Consequently the service's new
   comparison only compares two request-side values and never cross-checks the
   owner-authorized stream against the measured probe. With a valid artifact
   authorizing stream 0 and an auto-selected probe stream 1, preparation can
   proceed. The owner stream must be required/carried and compared to the
   measured `probe.selected_stream_index` after probing.

2. The CLI still re-manufactures part of the authorization scope from the
   runtime/CLI arguments instead of binding the loaded owner artifact exactly.
   In particular `model_revision`, `weights_sha256`, and `semantic_space_id`
   are taken from `runtime.semantic_space`/CLI values, while the owner artifact
   has model revision/weights fields that are not compared to the runtime.
   Thus an authorization for one model can be replayed with another model and
   receive a new derived authorization dictionary. The exact authorization
   path must validate runtime model root/revision/weights and semantic-space
   identity against the owner artifact before runtime use, then preserve the
   owner record digest/reference rather than silently manufacturing a new
   scope.

3. Expiry/revocation is not fully enforced at prepare. The service only rejects
   `expires_at` values lexicographically at or before `1970-01-01T00:00:00Z`;
   an authorization expired in 2020 or yesterday is accepted. It checks the
   boolean `revoked`, but does not enforce a valid current expiry timestamp.
   Canonical loader/service validation must fail closed for malformed and
   actually expired owner authorizations.

## Verification

- `python3 -m compileall -q src/vip_fvs` passes.
- No real/archive/protected media was accessed.
- The available environment does not provide `pytest`; no runtime test pass is
  claimed. The unresolved issues above are visible by direct source inspection.

## Verdict

NEEDS_WORK. The prior undefined variable is fixed and owner-artifact loading is
present, but exact model binding, owner-selected stream binding, and current
expiry enforcement remain incomplete. Do not issue V3 READY until these are
closed and a generated prepare -> ACCEPT -> plan chain plus stream/auth
negative cases runs without monkeypatching Gate-3 authority predicates.
