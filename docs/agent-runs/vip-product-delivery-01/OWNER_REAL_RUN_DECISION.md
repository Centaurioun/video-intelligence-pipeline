# Future One-Video Local Real-Run Decision Packet

**State:** `BLOCKED / NOT_OBSERVED` — required concrete inputs and Owner decision are not supplied here. This packet is a checklist, not an authorization or runnable command. Completing it would support a separate bounded `ONE_VIDEO_LOCAL_REAL_RUN` decision; it would not imply alpha acceptance or Gate promotion.

Do not include private host paths, media/model names, content, thumbnails, credentials, or actual digests in this repository document. Supply sensitive values only through the separately agreed private authorization channel. No real media or model content was inspected to prepare this template.

## 1. Exact local inputs — Owner to provide

- **Model identity:** candidate lineage to verify against the local asset: `google/siglip2-base-patch16-224`. This is not a finding that the asset is present or an accepted identity for a real run. Owner to provide the verified concrete `model_id`; Mac-local `model_root`; immutable upstream/local revision; weights digest; processor/configuration digest(s); runtime/library versions and exact device (`cpu` or `mps`). Confirm assets already exist locally and state that no download or provider call is authorized.
- **Source:** exactly one Mac-local `source_path`; source occurrence/revision identity; byte count and SHA-256; selected stream index; probe evidence/digest; custody and rights/consent basis, permitted purpose, retention, and expiry. Confirm the source is already local and read-only.
- **Destinations:** new bounded `index_root` and `output_root` that do not overlap any existing real index or source. Specify storage, byte, runtime, and I/O limits; retention and cleanup/tombstone requirements.
- **Run identity:** unique run and attempt IDs, exact candidate commit, configuration/profile digest, and any required source snapshot identity. Keep actual sensitive paths and digests out of this tracked packet.

Each value must identify its evidence source and be checked against the exact bytes/objects before use. A locator/path is not content identity. Missing or conflicting values remain `NOT_PROVIDED` and block execution.

## 2. Exact operation grant — Owner to approve

Write an allowlist in order, with input and output paths, resource bounds, and stop conditions for each operation. The proposed narrow sequence is:

1. Verify the already-local authorization and input identities without opening source/model contents beyond the expressly authorized checks.
2. Locally probe the one selected source stream and record source identity, stream, PTS/timebase, and probe evidence.
3. Load the exact already-local model/runtime; perform only the approved local decode/sample/embed/index operation into the new bounded index.
4. Close the indexing process, reopen that persisted generation in a fresh process, and run the explicitly approved text query and bounded known-moment review.
5. Record ranked point candidates with integer source PTS and exact positive timebase, model/runtime/config identity, digests, output provenance, and coverage/limitations.

Owner must explicitly choose which steps are permitted. No implicit extension to another source, stream, query set, model, index, rerun, or purpose. Disallow editing cuts, render/export, cloud/provider use, archive access, Gate promotion, and broad indexing unless separately authorized.

## 3. Rights, stream, and evidence acceptance

- Confirm the named person/authority can grant the exact purpose and local processing; record consent/license, retention, revocation, and restrictions.
- Confirm the selected stream and source-native temporal evidence are acceptable. Variable-frame-rate or ambiguous PTS mapping must stop or remain visibly unresolved; never convert timestamps using nominal FPS.
- Identify the exact AC06 reviewer attestation artifact and its SHA-256 digest. Record the independent reviewer, scope, candidate/source/model identities covered, validation result, and date.
- Owner acceptance is a separate decision bound to that exact attestation digest and exact candidate/config/input digests. An operator cannot self-approve it; an attestation does not grant source rights.

## 4. Network and execution boundaries

Default-deny all egress, including providers, model registries, package downloads, telemetry, and remote storage. Verify the intended offline behavior before starting; any unexpected connection attempt is a stop condition. No credentials should be present in the execution environment unless a separately authorized operation requires them.

Run only on the specified Mac/runtime/device, with the approved local assets and new bounded destinations. Record start/end, resource use, process identity, exact command or invocation receipt in the private run record, and every deviation. This tracked packet intentionally contains no real-operation command.

## 5. Stop, preserve, and recover

Stop before continuing if any identity, rights, authorization, attestation, or digest check is missing or mismatched; source bytes change; stream/PTS provenance is ambiguous; runtime/device differs; an output escapes its approved root; a resource limit is reached; unexpected egress occurs; or the tool reports an unapproved operation.

On stop, preserve logs and partial receipts in the approved private output area, do not overwrite or delete the source or any prior index, mark the attempt failed/blocked with the reason, and notify the Owner. Recovery requires diagnosis and a new attempt identity; changed inputs or scope require a new explicit decision. Do not retry by weakening checks or silently expanding the grant.

## 6. Owner decision record — leave pending until filled

- Decision: `PENDING`
- Exact candidate commit / configuration digest: `NOT_PROVIDED`
- Candidate model lineage: `google/siglip2-base-patch16-224` — verify against local asset; accepted local identity, `model_root`, revision, processor/configuration digests, and weights digest: `NOT_PROVIDED`
- Runtime/library versions and device: `NOT_PROVIDED`
- Exact source revision, byte count/digest, rights basis, and selected stream: `NOT_PROVIDED`
- New bounded index/output paths and limits: `NOT_PROVIDED`
- Exact allowed operation list and offline/effect limits: `NOT_PROVIDED`
- AC06 reviewer attestation digest and independent review evidence: `NOT_PROVIDED`
- Owner acceptance bound to exact digest(s): `NOT_PROVIDED`
- Egress-deny verification and stop/recovery owner: `NOT_PROVIDED`
- Decision date, expiry/revocation condition, and approver: `NOT_PROVIDED`

Until a separate exact decision is recorded, authentic one-video/model work remains blocked. Synthetic rehearsal is not a substitute for any field above.
