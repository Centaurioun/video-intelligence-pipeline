# T5/B1 compatibility evidence

## Scope

Read-only assessment of the spike's existing representation identity and generation evidence. No model, index, media, or record was opened or used. This is not an EG2 compatibility decision.

## Observed source contract

- `src/vip_embed_spike/profiles.py`: `Profile` identifies a `profile_id`, segment duration, requested frame count, vision tokens per frame, and stride duration.
- `src/vip_embed_spike/index.py`: each local row stores `profile_id`, vector dimension, vector bytes, and arbitrary metadata JSON. Search can filter by profile and skips dimension mismatches.
- `src/vip_embed_spike/model.py`: `processor_receipt` reports retained frame count, token count, and tensor shapes for one invocation. It does not establish a stable processor revision/configuration identity.
- The indexed code provides no trusted per-record model revision/weights identity, processor identity, or end-to-end representation generation attestation.

## Disposition

Treat existing records as **compatibility unknown** for EG2. Equal dimensions, matching profile IDs, and invocation receipts do not prove that vectors share a model space or generation contract. Do not reuse, adapt, or recompute against any protected index until trusted model and processor identities and per-record provenance are available, and the Owner authorizes the relevant operation. Do not introduce an EG2 profile from the present evidence.

This is an evidence boundary, not a schema or migration proposal. Resolving the gap may require an authoritative source identity and record-level attestation contract; neither should be fabricated from local profile names or vector dimensions.

## Verification and limits

Evidence was obtained from the prebuilt source graph for `profiles.py`, `index.py`, and `model.py`. No files in the spike checkout were changed. No tests or inference were run. The graph scan does not establish behavior of a live database, installed model package, actual EG2 weights, or protected records.
