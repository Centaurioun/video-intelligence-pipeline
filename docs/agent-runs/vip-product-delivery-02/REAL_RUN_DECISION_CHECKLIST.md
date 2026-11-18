# Future real single-video decision checklist

This checklist is a decision aid only. The current `VIP/PRODUCT-DELIVERY/02` grant is SOURCE_ONLY: it authorizes source-code work and generated fixtures. It does **not** authorize opening, hashing, probing, decoding, indexing, or querying an actual/protected video or existing real index, nor loading or downloading authentic model assets. Do not perform those operations until the owner gives a separate, exact authorization.

Keep the completed decision packet in an owner-approved private location. Do not put source paths, titles, thumbnails, credentials, or other private media details into this public repository.

## Before any source or model operation

- [ ] **Exact source:** the owner identifies the one source and its permitted revision/identity in the private decision packet. State which actions are allowed: read, hash, probe, decode, index, query, or produce a named local artifact. Do not infer permission for one action from permission for another.
- [ ] **Purpose and limits:** record the exact question to answer, permitted scope, expiration or stop condition, and any prohibited outputs or use. Confirm the source-use rights and any sensitivity/retention rules.
- [ ] **Exact model/runtime:** identify the already-available local model and immutable revision/profile, required asset identity/digests, runtime/device, and whether inference is in scope. Model use or asset access must be explicitly named; this Goal does not authorize downloading weights or contacting providers/cloud services.
- [ ] **Exact local paths:** record the approved source, index, and output locations privately. Confirm whether existing state may be read and whether any writes are allowed. Do not replace, migrate, or delete an existing index without separate authority.
- [ ] **Evidence contract:** define how source revision, bytes, selected stream, integer source PTS, rational timebase, attempt/run identity, configuration/model identity, and output artifacts will be bound and verified. Keep semantic `MATCHED` points separate from `MEASURED` source evidence and editorial decisions.
- [ ] **Acceptance and stop rules:** state the exact outputs, refusal conditions, error handling, privacy boundary, and what will remain `NOT_OBSERVED`. A synthetic pass or prior alpha run is not acceptance for this source.
- [ ] **Authorization review:** bind the owner’s approval to the exact source, model/runtime, operations, and paths above. If any identity or scope changes, stop and obtain a replacement decision before proceeding.

## After an authorized run

- [ ] Preserve the run identity, source revision and digest, model/tool/configuration identity, artifact provenance, evidence classes, and authorization reference in the private evidence record.
- [ ] Treat run authorization and artifact acceptance as separate decisions. Permission to execute does not verify that the result is authentic, complete, or correctly bound.
- [ ] Complete the applicable AC06 receipt/attestation checks against the exact produced bytes and declared source/model/run identities. Do not claim AC06 acceptance or reopen/query an authentic generation unless the required artifact attestation has been independently verified and accepted.
- [ ] Report only what was observed. Mark absent execution, model, media, or attestation evidence `NOT_OBSERVED`; do not promote fixture results, `MATCHED` candidates, or semantic timestamps into measured edits or human approval.

## Current exclusions

No real-source action is authorized by this checklist or the product-delivery Goal. Owner approval must arrive as a separate decision before the first actual-source or authentic-model operation.
