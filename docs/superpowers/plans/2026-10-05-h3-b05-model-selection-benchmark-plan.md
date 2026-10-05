# H3-B05 Model-Selection Benchmark Execution Plan

> **For agentic workers:** Use the repository's execution-first parallel workflow for this bounded benchmark run. This plan freezes benchmark steps only; it does not authorize model acquisition, model execution, protected-host provisioning, provider requests, or archive-media processing.

**Goal:** Compare at least two separately admitted exact SigLIP-compatible model revisions on the preregistered public-safe generated image benchmark and either recommend one exact identity or report no selection.

**Architecture:** Freeze a deterministic corpus/query/gold package first. Execute each admitted model in an isolated local CPU run with a closed artifact manifest and unique semantic-space identity; run a fixed lexical baseline against the same held-out corpus. A separate scorer joins frozen rankings to blinded judgments and applies the preregistered quality, repeatability, resource, license, and tie gates.

**Tech Stack:** Existing semantic-space identity contract; deterministic procedural image generation; local CPU inference for already-authorized artifacts; exact cosine ranking; fixed BM25 baseline; JSON/JSONL manifests and deterministic offline scorer.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md`

## Global Constraints

- Minimum 480 generated images across 12 independent source strata, split by source family into four development and eight held-out strata.
- Freeze 120 held-out queries across five families and 40 separate development queries before scoring.
- At least two distinct exact model identities/revisions must pass candidate admission before model load.
- Preserve `padding=max_length`, 768 dimensions, `float32`, L2 normalization, and candidate-specific `space_id`.
- Use CPU only; maximum four worker threads; ceilings are 30 wall-clock minutes, 120 CPU-minutes, 8 GiB RSS per candidate per repeat.
- Three cold repeats must satisfy exact coverage/order/failure equality and score tolerance `1e-6`.
- All absolute quality, paired baseline lift, license/use, artifact, resource, and unique-winner margin gates in the spec are mandatory.
- No protected/archive media, model downloads, unapproved network, provider API, model substitution, deployment, or edit authority.

## Review Focus

- Candidate identity, artifact, license, or authority mismatch before loading — reject as `NOT_ADMITTED`.
- Held-out leakage or post-result query/label changes — invalidate the run and require a fresh split.
- Missing/failed query hidden from denominators — count as zero and retain a per-query failure record.
- Candidate-specific score space mixed across identities — invalidate comparison; never cross-score embedding spaces.
- Near-duplicate or source-family split crossing dev/eval — invalidate the corpus and regenerate under a new protocol version.

---

### Task 1: Freeze and independently admit the candidate pool

**Files:**
- Create: `docs/agent-runs/<benchmark-run-id>/candidate-admission.json`
- Reuse as authority: `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json`

**Interfaces:**
- Consumes exact owner authorization, candidate source metadata, license/use records, and closed artifact manifests.
- Produces a frozen register with at least two exact candidates, each admitted or explicitly rejected.

- [ ] Verify exact identity and immutable 40-hex revision; reject mutable refs and aliases.
- [ ] Verify authority, acquisition scope, source/trust evidence, license/use evidence, closed manifest, byte digests, processor digest, preprocessing digest, and semantic-space identity without loading model code.
- [ ] Establish output-contract evidence for the exact candidate/runtime; if this needs execution, wait for separate authority and do not count a smoke as a scored run.
- [ ] Freeze candidate-set digest. If fewer than two pass, stop `BLOCKED_PREREQUISITE` before model load.

### Task 2: Build deterministic generated corpus and split

**Files:**
- Create under the run artifact root: generator source/config, source-family manifest, image manifest, duplicate manifest, corpus split manifest.

**Interfaces:**
- Consumes only deterministic procedural generators and documented permissively usable primitive assets.
- Produces 480 content-addressed images in 12 independent source strata, four development and eight held-out.

- [ ] Generate 40 images per stratum from fixed per-stratum seed namespaces; record source/config digests and per-image SHA-256.
- [ ] Generate/register exactly 24 held-out near-duplicate pairs with a controlled query-relevant difference.
- [ ] Assert no scene seed, source family, base image, or duplicate family crosses dev/eval.
- [ ] Freeze corpus/split digests before ranking.

### Task 3: Freeze queries, captions, and gold judgments

**Files:**
- Create under the run artifact root: queries, captions, blinded judgments, adjudication, and label-version digests.

**Interfaces:**
- Consumes the frozen split, not model outputs.
- Produces 40 development and 120 held-out queries; each held-out query has one grade-2 positive and ten hard negatives; exactly 15 queries are assigned to each held-out source stratum.

- [ ] Author eight development and 24 held-out queries per each of five families before model scoring.
- [ ] Have two independent judges assign grade 0/1/2 to every held-out query/image pair (120×320), blind to scores; adjudicate and record disagreements. Separately designate at least ten hard negatives per query.
- [ ] Write independent short image captions for the BM25 baseline without model results or query text.
- [ ] Freeze query/caption/judgment/adjudication digests; keep held-out gold separate from ranking inputs.

### Task 4: Run baseline and candidates under frozen CPU settings

**Files:**
- Create: run manifests, frozen rankings, CPU/runtime logs, per-query/image outcomes, failure/refusal ledger.

**Interfaces:**
- Consumes the candidate register and frozen corpus/query/configuration digests.
- Produces three independent cold-process rankings for the BM25 baseline and three independent cold-process runs per candidate.

- [ ] Run fixed BM25Okapi (frozen tokenizer/formula/k1/b/epsilon/captions) three times with candidate-ID tie rule; require identical ordered rankings across repeats and report CPU/RAM/time.
- [ ] For each admitted candidate, perform three CPU-only cold runs using its own exact `space_id`; enforce fixed threads and resource ceilings.
- [ ] Write one explicit success/failure row per expected query and candidate image; retain all errors and never substitute or fake an embedding.
- [ ] Freeze ranked outputs before giving scorer access to held-out labels.

### Task 5: Independently score and apply the frozen rule

**Files:**
- Create: metrics, bootstrap results, repeatability report, resource summary, independent review, terminal decision receipt.

**Interfaces:**
- Consumes frozen rankings and separately frozen gold; cannot alter candidates, prompts, labels, thresholds, or runtime.
- Produces one run-level disposition: `BENCHMARK_RECOMMENDATION_ONLY`, `NO_SELECTION`, `BLOCKED_PREREQUISITE`, or `INVALID_PROTOCOL`. Candidate-level failures remain individual records; fewer than two valid candidates after a properly started run yields `NO_SELECTION`.

- [ ] Independently recompute metrics and 10,000 stratified paired bootstrap resamples from saved rows.
- [ ] Verify baseline rankings match across three runs; otherwise preserve attempts and terminate `INVALID_PROTOCOL` without in-place repair. Verify candidate repeatability, complete identity/coverage, license/use, baseline lift, absolute/per-family/per-source gates, and resource ceilings.
- [ ] Recommend the highest-nDCG candidate that passes all gates only if it beats every other valid admitted repeatable candidate (including quality-gate failures) by the 0.02 margin and positive paired interval; if exactly one candidate passes, apply the same comparator rule; otherwise report `NO_SELECTION`.
- [ ] Record exact identity/revision, artifact manifest digest, nine semantic-space fields, `space_id`, license/use disposition, and inference limits.
- [ ] Stop after the recommendation. Acquisition, protected release, deployment, and archive execution each require separate explicit authority.

## Handoff

This plan is ready for a later benchmark-execution task only after exact eligible candidate identities and separate artifact-acquisition authority exist. Do not fetch artifacts or execute a model under this protocol-authoring task.
