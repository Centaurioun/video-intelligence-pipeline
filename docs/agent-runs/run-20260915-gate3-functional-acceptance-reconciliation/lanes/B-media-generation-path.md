# Lane B — Actual Media Generation Path

**Lane id:** B (media-generation-path)
**Run id:** run-20260915-gate3-functional-acceptance-reconciliation
**Mode:** READ-ONLY on `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` and
`/Users/yusuf/Repos/video-intelligence-pipeline`; scratch writes under `/tmp` only; lane memo is the
only repo write.
**Date:** 2026-09-15

## 0. Identity inspected (verified, not assumed)

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
$ git log --oneline -3
dadbcfc docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
1eddef9 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
f8b031d docs(gate3): functional-prototype completion handoff (docs-only)
$ git rev-parse HEAD
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1
$ git diff 1eddef9 -- src/gate3/ | wc -l
       0                      # EMPTY → src/gate3 bytes at HEAD == 1eddef9
$ git diff 1eddef9 --stat -- src/
                           # EMPTY → all of src/ byte-identical
$ git status --porcelain
?? docs/gate3/             # pre-existing untracked docs only
```

`FINAL_FUNCTIONAL_CODE_SHA = 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` — CONFIRMED as the src/ bytes
under test; worktree HEAD is the docs-only `dadbcfc`.

Handoff read: `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md`
§2 "Media observation" (lines 61–67), §4 F1 (137–157), §7 Generated media (225–237), §9 Unresolved
functional limitations (254–263).

---

## 1. Which component creates the real MP4 bytes? (every path)

Four distinct writers exist. Exactly **one** writes decodable OUTPUT media.

| # | Writer | file:line | What it writes | Decodable media? |
|---|--------|-----------|----------------|------------------|
| 1 | `generate_real_synthetic_source` | `src/gate3/functional_prototype.py:109-124` | `source.mp4` via `ffmpeg -f lavfi -i testsrc2=... -c:v libx264` (cmd built at :116-118, run at :119) | YES — but this is the **SOURCE**, not the output |
| 2 | `render_media_ffmpeg` | `src/gate3/functional_prototype.py:192-216` | `rendered_media.mp4` via `ffmpeg -i <src> -filter_complex "trim/setpts/concat" -c:v libx264` (cmd :209-210, run :211) | **YES — the only OUTPUT media path** |
| 3 | `gate3.fixturegen.generate_fixture` | `src/gate3/fixturegen.py:112-116` | ISO-BMFF **container-structure fixture** (`build_recipe`, :103) — `mdat` is 8 zero bytes (`:72`, `:77`) and `stsz` declares 0 sample sizes with `stco` offset 0 (`_tables`, :45-48) | NO — ffprobe-readable, zero decodable samples |
| 4 | `render_adapter.render_synthetic` / `SyntheticRenderAdapter.render` | `src/gate3/render_adapter.py:172-196` / `:233-273` | `synthetic-render-envelope.bin` = `b"G3RENDER\0"` + JSON (header write :188 / :253) | NO — a metadata/attribution envelope, not pixels |

Call-site enumeration (`grep -rn` over `src/ tests/ scripts/`, excluding `__pycache__`):

```
src/gate3/functional_prototype.py:409:        rendered_media = render_media_ffmpeg(source["path"], out / "rendered_media.mp4",
```

`render_media_ffmpeg` is defined at `functional_prototype.py:192` and referenced at exactly one
call site, `:409`. No test calls it directly (grep over `tests/` returns no match for
`render_media_ffmpeg`).

## 2. Does the executable prototype itself invoke the byte-creating operation?

**YES — inside `run_chain`, i.e. inside the executable pipeline.**

* Step 5 of `run_chain` (`functional_prototype.py:391-411`):
  * `:395-397` frozen adapter render → `synthetic-render-envelope.bin`;
  * `:401` `render_adapter.verify_rendered_output(frozen_render)` (re-measures the envelope bytes);
  * `:406-410` `rendered_media = None` … `if kind == "real": rendered_media = render_media_ffmpeg(source["path"], out / "rendered_media.mp4", intervals, timescale=timescale)`;
  * `:411` `rendered_measurement = measure_source(rendered_media["path"])`.
* CLI: `main()` (`:632-659`) parses args and calls `run_chain(...)` at `:642-645`; module entry
  `if __name__ == "__main__": raise SystemExit(main())` at `:662-663`. So
  `python3 src/gate3/functional_prototype.py …` → `main()` → `run_chain()` → `:409` → ffmpeg.
* The prototype then independently *proves* the output is media, not merely a file:
  `media_probe = ffprobe_video(rendered_media["path"])` (`:525`), `media_ok` requires ffprobe exit 0
  and `codec_type == "video"` (`:526-527`), and the check
  `"rendered_output_is_decodable_media": media_ok` (`:573`) is in `MEDIA_CHECKS` (`:80`) and is
  **required** whenever `source_kind == "real"` (`:284-285`), with CLI exit status driven by
  `all_checks_passed` (`:597`, `:659`).

So the media-materialization step is invoked by the shipped executable, not only by a test body.

## 3. Is output creation merely test-fixture setup outside the pipeline?

**NO.** `tests/gate3/test_functional_prototype_runner.py`:

* `:44-47` `def _run(...)` calls `fp.run_chain(out_dir=d, **kwargs)` — the same production entry the
  CLI calls; the test does not build media itself.
* `:50-61` `test_runner_is_executable_as_a_process_and_emits_a_summary` spawns the CLI as a real
  subprocess (`subprocess.run([fp.interpreter(), str(fp.__file__), "--scenario", "F1", ...])`) and
  requires `returncode == 0` (`:56`).
* `:96-109` `test_rendered_output_is_actual_decodable_media_of_the_refined_interval` reads
  `summary["rendered_media"]["path"]` (produced by `run_chain`), ffprobes it (`_probe_video`,
  `:30-39`), and asserts duration plausibility plus that
  `summary["rendered_media"]["sha256"] == sha256(file)` (`:107-108`).
* `:64-73` is the only test that calls a generator directly, and it calls
  `fp.generate_real_synthetic_source` — i.e. it exercises the pipeline's own source generator, it
  does not manufacture media for the pipeline.

The test's only ffmpeg/ffprobe usage is `shutil.which` probes (`:26-27`), `_probe_video` (`:30-39`)
and the `skipUnless` guard (`:42`). No test writes a media file that the chain then consumes.

## 4. Does `SyntheticRenderAdapter.render()` own the OUTPUT artifact?

It owns **an** output artifact — the envelope — and attributes it by its own bytes; it does not
produce media.

* Body `render_adapter.py:233-273`. `out_path` comes from the caller; the harness passes
  `out_path=str(out / "synthetic-render-envelope.bin")` (`functional_prototype.py:396`).
* `:251-253` payload/blob write: `blob = b"G3RENDER\0" + json.dumps(payload, sort_keys=True, default=str).encode()`;
  `p.write_bytes(blob)`.
* `:254` `written = p.read_bytes(); digest = hashlib.sha256(written).hexdigest()` — attributed by the
  bytes actually written (R-02.g.1).
* `:255-259` `artifact` contents exactly:
  `artifact_id = "render_" + digest[:16]`, `artifact_type = "rendered_output"`, `digest`,
  `digest_algorithm = "sha256"`, `byte_count = len(written)`, `scope = SYNTHETIC_SCOPE`
  (`"SYNTHETIC_FIXTURE"`), `render_kind = "SYNTHETIC_TEST_HARNESS"`, `adapter_id =
  "gate3.synthetic-render.v0"`, **`production_eligible = False`**,
  **`production_renderer_selected = False`**, `plan`, `segments`, `time_domain = "rendered_output"`,
  `path`.
* `:265-270` the returned mapping is built over that same `digest`:
  `MappingArtifact(mapping_id="map_"+digest[:12], artifact_type="mapping_artifact", digest=digest,
  parents=(digest,)+tuple(seg["placement_id"] …), hop=HOP_TIMELINE_TO_RENDERED, method="identity",
  validated_sample=ticks, residual=0, …)`.

`render_synthetic` (the module-level seam, `:172-196`) is the same shape: admission requires
`src[4:8] == b"ftyp"` (`:181`), the envelope is built from the SOURCE digest (`:182-187`), the file
is written at `:188`, and the returned `artifact` carries `digest`, `byte_count`,
`production_eligible: False`, `production_renderer_selected: False` (`:191-196`).
`verify_rendered_output` (`:199-216`) re-measures the file and refuses any mismatch
(`:207-208`), byte-count mismatch (`:209-210`), non-sha256 algorithm (`:211`) or
production-eligible flag (`:212-213`).

**Conclusion for 4:** the adapter creates and owns the *envelope* artifact (a mapping/attribution
surface), not the MP4. The MP4 is created by `render_media_ffmpeg` at the prototype-harness layer.
The envelope is honest about this: it is named `…-envelope.bin`, and `production_eligible` /
`production_renderer_selected` are both `False` by checked construction (`:230-231`, `:257-258`,
`:212`).

## 5. Is the rendered-byte digest bound to the artifact later consumed by mapping / reverse resolution / QC?

### (a) `mapping.digest` vs the frozen render (envelope) digest — EQUAL, by construction

* `render_adapter.py:254` computes `digest` from the envelope bytes; `:255` puts it in `artifact`,
  `:266` puts the *same local* `digest` into `MappingArtifact(digest=digest, …)`.
* Observed in the builder's own evidence (`F1-real/chain-evidence.json`):
  `frozen_render.digest == mapping.digest == 755ada52e176f755f4f5a760be4ddbc556b5fa9b2f16dc0d468b7f038bc4c2d4`
  → `True`; `mapping.parents[0] == 755ada52…`, `mapping.parents[1] == "p1"`.
* This equality is **derived from shared construction, not asserted**. The R-02.g.1 controls
  (`tests/gate3/test_fr15_full_chain.py:141-190`) assert only that the render digest is the digest of
  the rendered output bytes (`:161`), that the byte count is measured (`:166`), and that the
  attribution is *not* the source-bytes hash (`:174`). No test or production line asserts
  `mapping.digest == artifact["digest"]`, and none needs to, since `render_adapter.py:266` passes the
  identical value.
* The integrity that IS re-measured is over the envelope:
  `functional_prototype.py:401` and `:571-572` call `render_adapter.verify_rendered_output(frozen_render)`,
  which compares `artifact["digest"]` to `sha256(bytes on disk)` (`render_adapter.py:207-208`).

### (b) The real MP4's sha256 — recorded as an inventory entry, NOT semantically bound

Where the real MP4 digest appears:

1. `functional_prototype.py:214` (`render_media_ffmpeg` return) →
   `:539` `"rendered_media": rendered_media` in `chain-evidence.json`, and `:609` `"rendered_media"` in
   `chain-summary.json`.
2. `:484-486` the rendered-media path is appended to `staged`;
   `:496` `output_artifact_digests=[f"{p}:{sha256_file(p)}" for p in staged]` in `run-manifest.json`.
3. `:501-505` `staging-set.json` → `"staged_digests": {p: sha256_file(p) for p in staged}`.

Where it is **absent**:

* `mapping` — `render_adapter.py:266` binds the envelope digest only.
* `reverse_resolution` — `resolve_output_frame` (`render_adapter.py:323-347`) iterates
  `out.get("segments")` (the placement records handed in from the plan) and never reads a media byte
  or digest.
* QC — `functional_prototype.py:421` `QCReport(report_id=…, artifact_id=frozen_render["artifact_id"], …)`
  → QC's artifact identity is the **envelope** (`render_755ada52e176f755` in builder evidence).
  QC's own digest axis is the **SOURCE**:
  `:430` `source_content_digest=source["sha256"]` (= `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8`).
  The QC check that would look like an output-media assertion is a **hard-coded literal**:
  `:423-424` `{"check": "rendered_output_attribution", "result": "PASS", "evidence_class": "MEASURED"}`
  — computed from nothing.
* Verifier — `functional_prototype.py:418-419` `run_verification(…, container_path=source["path"], …)`;
  the attestation's `named_input_digest` is the **source container** bytes
  (`src/gate3/verify.py:122` `measured = hashlib.sha256(pathlib.Path(container_path).read_bytes()).hexdigest()`).
  Observed: `verifier_report.attestation.named_input_digest == a9fc788b…` == `source.sha256`, i.e. the
  SOURCE, not `8343db06…`.
* Receipt — `receipt.json.container_source_sha256 == a9fc788b…` (the source).

Digest equality, measured (my `/tmp/laneB-f1` run):

```
render(envelope) digest        : a91b4866628cd1202ff95b3f2fa3798651dea381bf3d3098f4dee5ec48f8c7ae
mapping.digest                 : a91b4866628cd1202ff95b3f2fa3798651dea381bf3d3098f4dee5ec48f8c7ae
rendered_media.sha256          : 8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966
envelope == mapping            : True
realMP4  == mapping            : False
realMP4  == envelope           : False
```

So the answer to 5 is two-sided and must be stated precisely:

* **Yes for the envelope:** `mapping.digest` equals the frozen-render (envelope) digest, and
  `verify_rendered_output` re-measures the envelope bytes; the mapping hop, reverse resolution and QC
  artifact identity all live on the envelope.
* **No for the real MP4:** the real MP4's sha256 is bound only as a *staging/manifest artifact
  inventory entry*. It is recompute-verified fail-closed but never semantically joined to the mapping
  hop, the reverse-resolved source interval, the verifier attestation or QC. No line anywhere asserts
  `rendered_media["sha256"] == mapping.digest` (or any equivalent). Empirical confirmation that the
  inventory entry is at least *load-bearing*: tampering the MP4 byte caused the production predicate
  to fail closed —

```
$ python3 -c "... receipt.manifest_inventory_errors(m2, root=REPO) ..."
CLEAN  : ['RUN_MANIFEST_INVENTORY_INCOMPLETE:157_LOAD_BEARING_PATH(S)_UNDECLARED']   # because my ad-hoc manifest declared one entry
TAMPERED (appended b'X' to rendered_media.mp4):
         ['RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH']
$ python3 -c "... receipt.manifest_inventory_errors(builder_manifest, root='.') ..."
AUTH builder manifest, root=REPO : []          # clean
```

`manifest_inventory_errors` (`src/gate3/receipt.py:225-246`) is wired into the receipt at
`receipt.py:314` (`cid_errors.extend(inventory_errors)`) and gates `CANDIDATE_IDENTITY_UNBOUND`
(`receipt.py:340`), so a deleted/forged MP4 blocks the receipt — but only as *"an inventory entry
whose bytes changed"*, never as *"the mapped/output media is the wrong media"*.

## 6. Verdict on "actual output media must be created" without pretending an envelope is a render

**Satisfied, at the prototype-executable layer, with two honest caveats.**

* The executable prototype (`main()` → `run_chain()` step 5, `functional_prototype.py:409`) itself
  spawns local `ffmpeg` and writes a real, H.264, ffprobe- and decode-verifiable
  `rendered_media.mp4` over the exact rational source-native PTS intervals that the production
  `refine` measured (`:337-345`, `:192-216`). The decodability claim is *measured*, not declared
  (`:525-527`, `:573`), and a failure makes the CLI exit non-zero (`:659`).
* It does **not** pretend the JSON envelope is a render: the envelope is written to a distinct path
  named `synthetic-render-envelope.bin` (`:396`), is attributed by its own bytes
  (`render_adapter.py:254-255`), is re-measured (`:401`, `:571-572`), and self-declares
  `production_eligible: False` / `production_renderer_selected: False`
  (`render_adapter.py:257-258`), which `verify_rendered_output` enforces (`:212-213`) and the chain
  re-checks (`functional_prototype.py:588-589`). The envelope and the MP4 are recorded as two
  separately attributed artifacts (`:538-539`).
* Caveat 1 (layer): the media materialization lives in the prototype harness module
  (`src/gate3/functional_prototype.py`), not in a frozen `gate3` semantic module. A synthetic
  non-production renderer is explicitly in scope, so this is not a defect — but it does mean the
  *Gate-3 frozen render seam* (`render_adapter`) still produces no pixels, exactly as the handoff
  §2/§9 states.
* Caveat 2 (coverage/binding): output media is created only for `source_kind == "real"`
  (`:406-410`); for `--source-kind recipe` (e.g. F1-recipe, F2-vfr) `rendered_media` stays `None` and
  only an envelope is produced — the handoff's §7 table records `n/a` for F2-vfr. And per §5(b) the
  MP4 digest is not semantically bound into mapping / reverse resolution / verifier / QC.

Neither caveat falsifies the owner requirement as stated ("actual output media must be created"),
and a synthetic renderer is allowed.

## 7. Independent reproduction (media materialization)

Commands run (all exit codes as observed):

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
$ rm -rf /tmp/laneB-f1
$ PYTHONPATH=src python3 src/gate3/functional_prototype.py --scenario F1 --source-kind real \
      --out-dir /tmp/laneB-f1 --attempt-id att-LaneB-f1
CLI_EXIT=0

$ shasum -a 256 /tmp/laneB-f1/rendered_media.mp4
8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966  …/rendered_media.mp4

$ ffprobe -v error -select_streams v:0 \
      -show_entries stream=codec_name,codec_type,time_base,nb_frames,duration \
      -show_entries format=duration,size -of json /tmp/laneB-f1/rendered_media.mp4
{
    "streams": [
        { "codec_name": "h264", "codec_type": "video", "time_base": "1/15360",
          "duration": "1.000000", "nb_frames": "30" }
    ],
    "format": { "duration": "1.000000", "size": "3541" }
}
FFPROBE_EXIT=0

$ ffmpeg -v error -i /tmp/laneB-f1/rendered_media.mp4 -f null -
FFMPEG_DECODE_EXIT=0
```

CLI stdout (exit 0):

```
{"scenario":"F1","attempt_id":"att-LaneB-f1","source_kind":"real",
 "refined_interval":{"ticks":[1024,16384],"duration_seconds":1.0},
 "mapping_exactness":"exact","verifier_agreement":"AGREE","technical_qc":"PASS",
 "receipt_claimable":false,"receipt_blocked_by":"SUITE_COMPLETENESS_NOT_DERIVED",
 "all_checks_passed":true,"failed_checks":[]}
```

Produced files (14): `chain-evidence.json`, `chain-summary.json`, `container-measurement.json`,
`discriminating-vfr-report.json`, `lease-evidence.json`, `module-execution-records.json`,
`receipt.json`, `rendered_media.mp4`, `run-manifest.json`, `source.mp4`, `staging-set.json`,
`synthetic-render-envelope.bin`, `verification-report.json`, `vfr.mp4`.

**sha256 comparison against the handoff's claimed value:** handoff §4 F1 line 149 and §7 line 231
claim `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` for F1-real
`rendered_media.mp4`. My independent run produced **byte-identical**:
`8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` — **MATCH**. The builder's own
artifact is also identical: `shasum .gate3-artifacts/…/F1-real/rendered_media.mp4` →
`8343db06…`. Source is likewise identical (`a9fc788b…`).

Handoff §4's envelope digest differs from mine (`755ada52…` claimed vs `a91b4866…` observed) — NOT a
contradiction: the envelope embeds the plan, which embeds `container_path` / `origin.ref`
(`/tmp/laneB-f1/source.mp4`); a different `--out-dir` yields a different envelope digest. The handoff
value is the one for its own relative out-dir.

## 8. Determinism

Three runs, `--scenario F1 --source-kind real --attempt-id att-LaneB-f1`:

* **Different out-dirs** (`/tmp/laneB-f1` vs `/tmp/laneB-f1b`), CLI exit 0 both:
  * `rendered_media.mp4`: IDENTICAL `8343db06…`
  * `source.mp4`: IDENTICAL `a9fc788b…`
  * `vfr.mp4`: IDENTICAL `56bbe0b4…`
  * `synthetic-render-envelope.bin`: **DIFFERENT** (`a91b4866…` vs `7d96ead7…`). A payload diff shows
    the only differences are the embedded absolute out-dir path
    (`plan/pinned_refinements/ref_…/validation_results/1/byte_authority/container_path` and
    `/origin/ref`) and the two evidence digests that transitively cover it
    (`plan/digest`, `plan/pinned_evidence_digests/ref_…`). No semantic field differs.
* **Same out-dir** (`/tmp/laneB-det`, run twice, snapshot between):
  ```
  IDENTICAL  rendered_media.mp4            8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966
  IDENTICAL  synthetic-render-envelope.bin cf0df8eeaffb0787550875ea38331382138140d20362542ec2645aa5c2baea35
  IDENTICAL  source.mp4                    a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8
  IDENTICAL  vfr.mp4                       56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b
  DIFFERENT  chain-summary.json            5108e467… vs 59b667ff…   (lease wall-clock/timestamps)
  DIFFERENT  chain-evidence.json           232dbec6… vs e296642e…   (same)
  ```
  So: **media bytes are fully deterministic** (identical across runs and across out-dirs, and equal
  to the builder's artifact); the envelope is deterministic given a fixed out-dir (path-embedding is
  the only variable); the run-evidence JSON is not byte-deterministic (wall-clock/lease fields).
* Incidental reuse observation (not a media-path defect, recorded for completeness): re-running the
  CLI into a **pre-existing populated** out-dir makes the second run's manifest carry a stale digest
  for `chain-evidence.json`, because `staged` filters on `is_file()`
  (`functional_prototype.py:481-487`) while `chain-evidence.json` is written *after* the manifest
  (`:556`). On a fresh out-dir the authoritative manifest inventory is clean
  (`manifest_inventory_errors(builder_manifest, root='.') == []`).

---

## Explicit answers 1–8

1. **Real MP4 bytes:** `render_media_ffmpeg` (`functional_prototype.py:192-216`) for the OUTPUT;
   `generate_real_synthetic_source` (`:109-124`) for decodable SOURCE media. `fixturegen.generate_fixture`
   (`fixturegen.py:112-116`) writes a non-decodable structural container; `render_adapter` writes only
   `synthetic-render-envelope.bin`.
2. **Executable invocation:** YES — `render_media_ffmpeg` is called at `functional_prototype.py:409`
   inside `run_chain`, which `main()`/CLI calls (`:642-645`, `:662-663`). Single call site; no test
   calls it directly.
3. **Test-fixture-only?** NO. Tests call `fp.run_chain(...)` (`test_functional_prototype_runner.py:47`)
   and spawn the CLI as a subprocess (`:53-56`); they only observe/probe outputs produced by the chain.
4. **Adapter ownership:** `SyntheticRenderAdapter.render()` (`render_adapter.py:233-273`) owns the
   *envelope* artifact it writes (`synthetic-render-envelope.bin`, `:253`), attributed by its own
   bytes (`:254`) with `artifact_id = "render_"+digest[:16]`, `digest` (sha256 of the envelope),
   `production_eligible = False`, `production_renderer_selected = False` (`:255-258`). It creates no
   media.
5. **Digest binding:** (a) `mapping.digest == frozen_render.digest` — TRUE, by shared local `digest`
   construction (`render_adapter.py:254-255` vs `:266`), re-measured over the envelope by
   `verify_rendered_output` (`:207-208`), called at `functional_prototype.py:401`/`:571-572`; not
   separately asserted by any test. (b) The real MP4 `sha256` (`8343db06…`) is NOT bound in mapping,
   reverse resolution, verifier or QC; it appears only as a staging/manifest inventory entry
   (`functional_prototype.py:484-486`, `:496`, `:501-505`, `:539`) that is recompute-verified
   fail-closed (`runmanifest.py:84-94`; `receipt.py:225-246`, wired at `:314`, gate at `:340`).
   QC's `artifact_id` is the envelope (`:421`) and its `rendered_output_attribution: PASS` is a
   hard-coded literal (`:423-424`); QC's digest axis is the SOURCE (`:430`); the verifier's
   `named_input_digest` is the SOURCE container (`verify.py:122`).
6. **Verdict:** the implemented executable path creates actual output media and does not pretend the
   envelope is a render — satisfied at the prototype/harness layer (caveats: harness-layer rather
   than frozen seam; media only for `source_kind == "real"`; MP4 digest not semantically bound into
   mapping/QC).
7. **Reproduction:** CLI exit `0`; `ffprobe` exit `0` → `h264`/`video`, `time_base 1/15360`,
   `nb_frames 30`, `duration 1.000000`, `size 3541`; `ffmpeg -f null -` exit `0`; sha256
   `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` — **MATCHES** the handoff claim
   and the builder artifact.
8. **Determinism:** media bytes byte-identical across runs and out-dirs; envelope byte-identical for
   a fixed out-dir (out-dir path is embedded, so it differs across out-dirs); `chain-summary.json` /
   `chain-evidence.json` differ run-to-run (lease wall-clock/timestamps).

LANE_B_VERDICT: A_PROTOTYPE_PRODUCES_MEDIA — the executable prototype's own `run_chain` step 5 spawns local ffmpeg to write a decodable `rendered_media.mp4` (`functional_prototype.py:409`, ffprobe-verified at `:525-527`/`:573`; reproduced sha256 `8343db06…`), while `render_adapter` emits only a separately-attributed, explicitly non-production envelope whose digest (not the MP4's) is what mapping/QC bind.
