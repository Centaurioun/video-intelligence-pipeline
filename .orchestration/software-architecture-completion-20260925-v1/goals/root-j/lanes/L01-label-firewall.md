# L01 label-firewall
BASE_SHA=187baad58939c7cfc961c31958d11f5dfd34f263
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=7
## FALSIFIED_HYPOTHESES
- **H1 — deep lineage *chain* still yields RecursionError.** FALSIFIED. A 1200-node chain whose only edges are `input_refs` raises `Gate1Error(ARTIFACT_LINEAGE_DEPTH_EXCEEDED)`; the historical fix works (`tests/gate1/unit/test_lineage.py::test_deep_lineage_chain_raises_gate1_error_instead_of_recursion_error` passes, and removing the depth check (`/tmp/l01/mutate2.py` mutant `DEPTH_EXCEEDED`) fails exactly that one test). The remaining untyped-recursion channel is *within a single node's channel structure*, not the chain (see D4).
- **H2 — undecodable / surrogate text crashes the validator.** FALSIFIED. `b"\xff\xfe\x00"` in `digest_inputs` → typed `INVALID_ARTIFACT_CHANNEL` ("undecodable binary preimage"); a lone surrogate in a `str` channel is handled without exception (`"\ud800"` → PASS, `"\ud800gold_label"` → `LABEL_FIREWALL_VIOLATION`); JSON `\ud800` escapes are parsed and inspected (probe `/tmp/l01/p11_surrogate.py`).
- **H3 — mutable envelope/container retained after registration.** FALSIFIED for the historical case. `_freeze` projects `to_canonical_projection()` objects, `Mapping`→`MappingProxyType`, `list/tuple`→`tuple`, `set/frozenset`→`frozenset`; post-registration mutation of the caller's dict/list is invisible to the node and cannot inject labels. The residual mutable-retention channel is `bytearray` only (D5).
- **H4 — stage-order inversion is a firewall hole.** OBSERVED BUT NOT A DEFECT FOR THIS LANE. `validate_lineage` accepts `CANDIDATE → ARM_OUTPUT` and `RANKING → ARM_OUTPUT` (probe `/tmp/l01/p10_misc.py`); no label content is involved, and ordering for the declared run shape is enforced separately by `artifacts.validate_registry` (`STAGE_INAPPROPRIATE_REFERENCE`, `src/gate1/artifacts.py:125`). `lineage.py` declares only closure + evaluation-stage + label enforcement.
- **H5 — the firewall is dormant in the shipped synthetic path.** OBSERVED (not a defect). `RankingInput.lineage` defaults to `None` (`src/gate1/ranking.py:34`) and `_assert_label_free_lineage` returns early when it is `None` (`src/gate1/ranking.py:110-112`); the only product constructor `produce_synthetic_arms` (`src/gate1/synthetic.py:43-50`) never sets `lineage`, so the firewall is reachable only through an explicitly supplied registry. Recorded as a reachability observation: every defect D1–D7 is reachable by construction through `ArtifactNode`/`validate_lineage`, hence through `rank()` whenever a lineage registry is supplied, but the synthetic fixture path exercises no registry.
- **H6 — label values under a fully innocuous key are undetectable.** OBSERVED BUT OUT OF DECLARED DETECTION SURFACE. `payload={"rows": {"u1": 1, "u2": 0}}` is accepted (probe `/tmp/l01/p6_spelling.py`, key `rows`). `validate_lineage` has no unit-id knowledge, so it cannot detect this; the sibling run verifier closes it downstream by rejecting any key/value that names a planned evaluated unit (`src/gate1/verify.py:102-112`). Not reported as a defect; D3 is limited to spellings of the module's *own* declared term set.
- **H7 — non-JSON-expressible keys carrying label names.** OBSERVED BUT NOT REACHABLE. `payload={b"gold_label": 1}` is accepted because `_key_is_label_bearing` accepts only `str` keys (`src/gate1/lineage.py:130-131`); bytes keys cannot appear in canonical JSON artifacts, so this is not reachable through the serialized channel and is not reported as a defect beyond D1's key-position note.

## CONFIRMED_DEFECTS
### L01-D1 | SEVERITY=CRITICAL | FILE=src/gate1/lineage.py:134-152
- INVARIANT_AT_RISK: Docstring contract of `_candidate_references` — "any fragment that resolves to a registered artifact becomes a lineage edge, so an alias, nesting, or spelling cannot hide a dependency behind an unexpected key" — and the module contract "Labels are allowed only behind the downstream evaluation boundary". A *textual preimage* channel (`str`/`bytes`, including `digest_inputs`, `cache_identity`, `identity_material`, `payload`, and the sealed preimage) is scanned for label *names* by `_find_label_channel_in_text` (which structurally re-parses JSON at lines 214-216) but is **never structurally parsed for artifact *references***; references in a Mapping **key** position are never enumerated either (only `value.values()` is walked, line 141-142). A pre-evaluation artifact can therefore declare a dependency on a registered EVALUATION (label) artifact and still validate as label-free.
- REPRODUCTION:
  ```
  cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  from gate1.lineage import ArtifactNode, ArtifactRegistry, Stage, validate_lineage
  n = ArtifactNode
  EVAL = n("artifact-9", Stage.EVALUATION, payload={"values": [1, 0]})
  for label, payload in [
      ("dict-control   ", {"manifest": {"upstream": "artifact-9"}}),   # caught
      ("str-preimage   ", '{"manifest": {"upstream": "artifact-9"}}'), # NOT caught
      ("bytes-preimage ", b'{"manifest": {"upstream": "artifact-9"}}'),# NOT caught
      ("key-position   ", {"artifact-9": {"note": "benign"}}),         # NOT caught
  ]:
      root = n("rank-1", Stage.RANKING, payload=payload)
      try:
          print(label, "ACCEPTED", validate_lineage(ArtifactRegistry([root, EVAL]), ["rank-1"], Stage.RANKING))
      except Exception as e:
          print(label, type(e).__name__, e)
  PY
  ```
  Same omission on every channel: run `/tmp/l01/p5_channels.py` (5 channels × str/bytes preimage all ACCEPT, while the dict and bare-id forms are rejected).
- OBSERVED:
  ```
  dict-control    : LABEL_FIREWALL_VIOLATION
  str-preimage    : ACCEPTED -> ('rank-1',)
  bytes-preimage  : ACCEPTED -> ('rank-1',)
  key-position    : ACCEPTED -> ('rank-1',)
  ```
  Channel sweep (probe p5): `payload|identity_material|digest_inputs|cache_identity` × `str-preimage|bytes-preimage` = 8/8 ACCEPTED; the same content as a bare string/bytes id or as a nested dict is rejected; `sealed_bytes` preimage also ACCEPTED.
- EXPECTED: `LABEL_FIREWALL_VIOLATION` for every form, because `artifact-9` is a registered EVALUATION artifact reachable from the root's declared channel data — the edge must be discovered and the stage check at lines 275-276 must fire. The `digest_inputs` case is the exact "digest preimage" channel named in Root-J Review Focus #2 ("Label data hidden behind aliases, nested references, digest preimages … must be found transitively").
- SUGGESTED_BOUNDED_FIX: make discovery reuse the same structural understanding the label scan already has. In `_candidate_references`, when a `str`/`bytes` fragment parses via `_parsed_json`, recurse into the parsed structure instead of yielding the raw fragment (and also yield the raw fragment so bare ids keep working); additionally iterate `value.items()` keys for `Mapping` (not just `.values()`). No API change, no new module.

### L01-D2 | SEVERITY=IMPORTANT | FILE=src/gate1/lineage.py:269-270,328-329
- INVARIANT_AT_RISK: "Evaluation traversal … requires complete, acyclic, **sealed** references" — specifically the error's own contract `UNSEALED_EVALUATION_LINEAGE` and the sibling descriptor contract `EVALUATION_REQUIRES_SEALED_RANKING_AND_INPUTS` (`src/gate1/errors.py:34`): an evaluation lineage must reach a sealed **RANKING** artifact. `sealed_reached` is a single boolean set by *any* walked node that carries `sealed_bytes` **or** `sealed_digest`, including the evaluation root itself and non-ranking artifacts. This reproduces historical finding #4 verbatim ("an EVALUATION root with no sealed ranking input was accepted") — the fix is incomplete.
- REPRODUCTION:
  ```
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  import hashlib
  from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage, validate_lineage
  n, R = ArtifactNode, ArtifactRef
  def sealed(aid, stage, b):
      return n(aid, stage, sealed_bytes=b, sealed_digest=hashlib.sha256(b).hexdigest())
  S = {"self": b'{"report":"x"}', "lab": b'{"labels":{"u1":1}}', "cand": b'{"c":["a"]}'}
  cases = {
   "A no-seal-anywhere": [n("eval-1", Stage.EVALUATION, input_refs=(R("labels-v1"),)),
                          n("labels-v1", Stage.EVALUATION)],
   "B self-sealed-root": [n("eval-1", Stage.EVALUATION, input_refs=(R("labels-v1"),),   # root seals ITSELF
                            sealed_bytes=S["self"], sealed_digest=hashlib.sha256(S["self"]).hexdigest()),
                          n("labels-v1", Stage.EVALUATION)],
   "C sealed-labels   ": [n("eval-1", Stage.EVALUATION, input_refs=(R("labels-v1"),)),
                          sealed("labels-v1", Stage.EVALUATION, S["lab"])],
   "D sealed-candidate": [n("eval-1", Stage.EVALUATION, input_refs=(R("labels-v1"), R("cand-1"))),
                          n("labels-v1", Stage.EVALUATION), sealed("cand-1", Stage.CANDIDATE, S["cand"])],
  }
  for k, nodes in cases.items():
      try: print(k, "ACCEPTED ->", validate_lineage(ArtifactRegistry(nodes), ["eval-1"], Stage.EVALUATION))
      except Exception as e: print(k, type(e).__name__, e)
  PY
  ```
  (Equivalent harness with a positive control: `/tmp/l01/p2_sealed.py`.) Case B is the minimal one: the root reaches no ranking artifact at all and is accepted purely because it sealed itself.
- OBSERVED (exact output of the snippet above; probe p2 agrees, plus its positive control `E sealed-ranking-OK` → `ACCEPTED -> ('rank-1', 'labels-v1', 'eval-1')`):
  ```
  A no-seal-anywhere  Gate1Error UNSEALED_EVALUATION_LINEAGE
  B self-sealed-root  ACCEPTED -> ('labels-v1', 'eval-1')
  C sealed-labels     ACCEPTED -> ('labels-v1', 'eval-1')
  D sealed-candidate  ACCEPTED -> ('labels-v1', 'cand-1', 'eval-1')
  ```
- EXPECTED: B, C and D must fail with a typed `Gate1Error` (UNSEALED_EVALUATION_LINEAGE or a ranking-specific code): none of them reaches a sealed RANKING artifact, so nothing proves the ranking was frozen before labels/inputs existed. Only E is a valid evaluation lineage. Independent confirmation that the suite cannot see this: deleting the `sealed_reached` requirement fails exactly 1 of 38 lineage tests (`test_unsealed_evaluation_root_is_rejected`), and no test covers B/C/D.
- SUGGESTED_BOUNDED_FIX: replace the boolean with a stage-aware flag — set it only for a node with `stage is Stage.RANKING` and non-`None` `sealed_bytes` (digest-only already fails `SEALED_ARTIFACT_BYTES_MISSING`), e.g. `if node.stage is Stage.RANKING and node.sealed_bytes is not None: sealed_reached = True`, and keep the existing check at line 328.

### L01-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/lineage.py:99-103,130-131
- INVARIANT_AT_RISK: Module contract "Labels are allowed only behind the downstream evaluation boundary" and `_find_label_channel`'s docstring "Find label/metric/report content through nested **aliases** or textual preimages". `_LABEL_TERMS` requires each term to be a whole `[_\W]`-delimited word, so compound/renamed spellings of the same concept are invisible, and inline label values under such a key are accepted into a pre-evaluation artifact. The repository's own sibling firewall for the same concept uses substring matching (`src/gate1/verify.py:43`: `("gold", "label", "judgment", "judgement", "reviewer", "adjudication", "metric", "report")`), so the two Gate-1 firewalls disagree.
- REPRODUCTION: `/tmp/l01/p6_spelling.py` builds `ArtifactNode("rank-1", Stage.RANKING, payload={key: {"u1": 1, "u2": 0}})` — unit→numeric label values, exactly the `labels` document shape produced by `src/gate1/control.py:205-206` — for a range of key spellings and compares `validate_lineage` with `verify.py`'s term rule:
  ```
  key                      lineage.py   verify.py
  gold_label_refs          REJECT       REJECT
  gold_standard_refs       ACCEPT       REJECT   <-- bypass
  goldStandard             ACCEPT       REJECT   <-- bypass
  goldLabelRefs            ACCEPT       REJECT   <-- bypass
  evaluationMetricReport   ACCEPT       REJECT   <-- bypass
  unlabeled_rows           ACCEPT       REJECT
  labels / pseudo_labels / metrics / adjudication_note / reviewer_scores  REJECT  REJECT
  ```
- OBSERVED: `regex search('gold_standard_refs') -> False`, `regex search('goldStandard') -> False`; the full probe prints `gold_standard_refs : ACCEPT` and `goldStandard : ACCEPT` while `gate1.verify._LABEL_TERMS` flags both.
- EXPECTED: a key that denotes gold labels (the module's own canonical field is `gold_label_refs`, `src/gate1/descriptors.py:81-82`) must be rejected regardless of camelCase/underscore/compound spelling, since the firewall's stated purpose is that "renaming … cannot hide label material".
- SUGGESTED_BOUNDED_FIX: align the two firewalls — add the compound-tolerant forms to `_LABEL_TERMS` (`gold[_-]?standard`, `ground[_-]?truth`, `judg(?:e)?ments?`, `ratings?`, `scores?` only if intended) or, simpler and safer, match the documented term list by case-insensitive substring on the *normalized* key (`re.sub(r"[^a-z0-9]+", "", key.lower())` against a normalized term tuple) so `gold_standard_refs`, `goldStandard` and `goldLabelRefs` normalize into `goldlabelrefs` → hit. Keep the value/preimage paths unchanged.

### L01-D4 | SEVERITY=IMPORTANT | FILE=src/gate1/lineage.py:111-127,162-169
- INVARIANT_AT_RISK: The module's explicit fail-closed contract — historical fix #5 and `_MAX_LINEAGE_DEPTH`'s comment: "an unbounded chain [becomes] a deterministic fail-closed error instead of a RecursionError". Resource exhaustion must surface as a typed `Gate1Error`. `_MAX_LINEAGE_DEPTH` only bounds `walk()` recursion (lines 265-266); `_freeze` (recursive), `_find_label_channel` (recursive) and `_parsed_json`→`json.loads` (recursive C scanner) are unbounded, and `_parsed_json` catches only `ValueError`/`TypeError` (line 168), so a `RecursionError` escapes uncaught.
- REPRODUCTION: `/tmp/l01/p3_depth.py` (exact runnable script). Minimal:
  ```
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  from gate1.lineage import ArtifactNode, ArtifactRegistry, Stage, validate_lineage
  inner = []
  for _ in range(500): inner = [inner]
  ArtifactNode("root", Stage.RANKING, payload=inner)                 # RecursionError here
  ArtifactNode("root", Stage.RANKING, payload="["*2000 + "]"*2000)   # RecursionError in validate_lineage
  l = []; l.append(l)
  ArtifactNode("root", Stage.RANKING, payload=l)                     # cyclic -> RecursionError
  PY
  ```
- OBSERVED (probe p3):
  ```
  nested_list[500]     : construction RecursionError (UNTYPED)
  nested_list[2000]    : construction RecursionError (UNTYPED)
  nested_json_str[2000]: validation   RecursionError (UNTYPED)
  cyclic_list          : construction RecursionError (UNTYPED)
  cyclic_list-digest   : construction RecursionError (UNTYPED)
  ```
  `nested_list[50]` and `nested_json_str[200]` pass normally, so the limit is a hard stack cliff at ~500 list levels / ~2000 JSON levels, not a gradual bound.
- EXPECTED: a typed `Gate1Error` (e.g. `INVALID_ARTIFACT_CHANNEL` or `ARTIFACT_LINEAGE_DEPTH_EXCEEDED`) with a deterministic depth bound, for both deep and cyclic channel structures, at construction and at validation. A cyclic payload must be named as such, not crash the interpreter stack.
- SUGGESTED_BOUNDED_FIX: add an explicit depth/budget parameter (default 64) to `_freeze` and `_find_label_channel` and fail with `INVALID_ARTIFACT_CHANNEL` when exceeded; wrap the `json.loads` call in `_parsed_json` with `except RecursionError: return None` (an unparseable preimage is not a JSON label channel). Cycle detection can be folded into the same depth budget.

### L01-D5 | SEVERITY=MINOR | FILE=src/gate1/lineage.py:127
- INVARIANT_AT_RISK: `_freeze`'s docstring: "the registered node never retains a caller-owned mutable reference". The fall-through `return value` (line 127) returns `bytearray` (a `bytes`-like channel that `_find_label_channel` and `_candidate_references` both accept and decode) **by identity**, so the registered node aliases caller-owned mutable state.
- REPRODUCTION:
  ```
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  from gate1.lineage import ArtifactNode, ArtifactRegistry, Stage, validate_lineage
  ba = bytearray(b'{"ranked":["a"]}')
  node = ArtifactNode("rank-1", Stage.RANKING, payload={"blob": ba})
  print(type(node.payload["blob"]).__name__, node.payload["blob"] is ba)   # bytearray True
  validate_lineage(ArtifactRegistry([node]), ["rank-1"], Stage.RANKING)   # passes
  ba[:] = b'{"gold_label":"u1=1"}'                                        # mutate retained alias
  print(bytes(node.payload["blob"]))                                      # node now holds labels
  PY
  ```
- OBSERVED: `bytearray True`; first validation PASSES; after mutation `node.payload["blob"]` is `b'{"gold_label":"u1=1"}'`, i.e. the registered EVALUATION-free node now carries label bytes. Re-validation does catch it (`LABEL_FIREWALL_VIOLATION: rank-1:blob`), which is why this is MINOR not CRITICAL — the node is only vulnerable in the window between a passing validation and consumption. Same behaviour through a projected envelope (`/tmp/l01/p4_mut.py` case 4b: `RankingEnvelope({"blob": inner})` → `is-same-object: True`).
- EXPECTED: `bytearray`/`memoryview` channel values are converted to immutable `bytes` (or rejected with `INVALID_ARTIFACT_CHANNEL`), so no caller-owned mutable state is retained.
- SUGGESTED_BOUNDED_FIX: in `_freeze`, add `if isinstance(value, (bytearray, memoryview)): return bytes(value)` before the fall-through.

### L01-D6 | SEVERITY=MINOR | FILE=src/gate1/lineage.py:155-159,162-169
- INVARIANT_AT_RISK: `_find_label_channel`'s docstring: "Keys, textual values, and UTF-8 digest preimages are all inspected, and a JSON fragment is re-inspected structurally. Unsupported channel types fail closed." An *encoded* textual preimage (base64, hex, UTF-16LE) is a `str`/`bytes` channel that passes the type gate but whose content is never decoded, so label data inside it is neither found nor failed closed — the "digest preimage" channel named in Root-J Review Focus #2 leaks.
- REPRODUCTION:
  ```
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  import base64
  from gate1.lineage import ArtifactNode, ArtifactRegistry, Stage, validate_lineage
  p = b'{"gold_label": {"u1": 1}}'
  for label, v in [("plain bytes   ", p),
                   ("base64 str   ", base64.b64encode(p).decode()),
                   ("base64 bytes ", base64.b64encode(p)),
                   ("hex str      ", p.hex()),
                   ("utf-16le     ", p.decode().encode("utf-16-le"))]:
      n = ArtifactNode("root", Stage.RANKING, payload=v)
      try: print(label, "ACCEPTED ->", validate_lineage(ArtifactRegistry([n]), ["root"], Stage.RANKING))
      except Exception as e: print(label, type(e).__name__, e)
  PY
  ```
- OBSERVED (probe `/tmp/l01/p10_misc.py`):
  ```
  plain bytes | LABEL_FIREWALL_VIOLATION
  base64 str  | PASS -> ('root',)
  base64 bytes| PASS -> ('root',)
  hex str     | PASS -> ('root',)
  utf-16le    | PASS -> ('root',)      # decodes as UTF-8 (NUL-interleaved), label text invisible
  ```
- EXPECTED: a pre-evaluation channel whose content is a reversible encoding of a JSON label document must fail closed — either the encoding is decoded and re-scanned, or the opaque value is rejected as an unsupported channel instead of being silently treated as label-free text.
- SUGGESTED_BOUNDED_FIX: in `_find_label_channel_in_text`, after the regex and JSON attempts fail, try a **bounded, conservative** one-level decode: hex (`bytes.fromhex`) and base64 (`base64.b64decode(..., validate=True)`) only, and only recurse when the decoded bytes decode as UTF-8 — otherwise leave the value alone. This keeps real digest strings (32 random bytes, not valid UTF-8) from becoming false failures while closing the reversible-encoding channel. A UTF-16 BOM check is an optional extra.

### L01-D7 | SEVERITY=MINOR | FILE=src/gate1/lineage.py:289-294,297-305
- INVARIANT_AT_RISK: "Evaluation traversal allows those inputs but still requires complete, acyclic, sealed references." The EVALUATION traversal does not need to inspect label material (labels are legal there, line 278), yet it still runs `_candidate_references` over every channel, which calls `_decode_channel` and raises `INVALID_ARTIFACT_CHANNEL` on non-UTF-8 bytes (line 155-159). A legitimately sealed **binary** ranking preimage therefore makes evaluation-lineage validation impossible.
- REPRODUCTION:
  ```
  PYTHONPATH=src:experiments .venv-gate1/bin/python - <<'PY'
  import hashlib
  from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage, validate_lineage
  binary = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
  d = hashlib.sha256(binary).hexdigest()
  root = ArtifactNode("eval-1", Stage.EVALUATION, sealed_bytes=binary, sealed_digest=d)
  try: print(validate_lineage(ArtifactRegistry([root]), ["eval-1"], Stage.EVALUATION))
  except Exception as e: print("eval root  ->", type(e).__name__, e)
  reg = ArtifactRegistry([
      ArtifactNode("eval-2", Stage.EVALUATION, input_refs=(ArtifactRef("rank-1"),)),
      ArtifactNode("rank-1", Stage.RANKING, sealed_bytes=binary, sealed_digest=d)])
  try: print(validate_lineage(reg, ["eval-2"], Stage.EVALUATION))
  except Exception as e: print("eval->rank ->", type(e).__name__, e)
  PY
  ```
  (Full harness `/tmp/l01/p7_binary.py` also covers binary bytes in `payload`/`digest_inputs` and a RANKING-rooted traversal.)
- OBSERVED (exact output of the snippet above; probe p7 adds `RANKING sealed binary` and `RANKING binary digest_inputs`, both `INVALID_ARTIFACT_CHANNEL`):
  ```
  eval root  -> Gate1Error INVALID_ARTIFACT_CHANNEL: <bytes>: undecodable binary preimage
  eval->rank -> Gate1Error INVALID_ARTIFACT_CHANNEL: <bytes>: undecodable binary preimage
  ```
  Note the root's stage is already `EVALUATION` in both cases, i.e. the rejection happens in the one traversal where the firewall does not apply at all.
- EXPECTED: `validate_lineage(..., Stage.EVALUATION)` returns the traversal order for any sealed ranking artifact whose bytes are not decodable text; only the pre-evaluation label scan may require decodability. (The in-repo producer currently seals canonical UTF-8 JSON, `src/gate1/ranking.py` + `canonical.canonical_json_bytes`, which is why this is MINOR — but `sealed_bytes` is typed `bytes` and the validator must not require text.)
- SUGGESTED_BOUNDED_FIX: make undecodable bytes non-fatal when they are not being scanned for labels: have `_candidate_references` skip (yield nothing from) a `bytes` value that fails UTF-8 decode, and keep the hard `_fail("INVALID_ARTIFACT_CHANNEL", …)` only in the pre-evaluation `_find_label_channel` path.

## TEST_EFFICACY_FINDINGS
### L01-E1 | FILE=tests/gate1/unit/test_lineage.py:78-84,136-142
- ASSERTION: `test_alias_key_indirection_to_evaluation_artifact_is_rejected` (`payload={"upstream": "label-blob"}` → expects `LABEL_FIREWALL_VIOLATION`) and `test_nested_alias_to_label_artifact_is_resolved_transitively` (`{"manifest": {"parents": [{"artifact_id": "label-blob"}]}}`).
- WHY_VACUOUS: both are satisfied by the **label-name regex**, not by the typed-identity discovery their names claim. Mutant `NO_reference_discovery` (delete `if registry.get(candidate_id) is not None: refs.append(...)`, `src/gate1/lineage.py:304-305`) leaves 37/38 tests green and the only failure is `test_label_free_alias_resolving_to_evaluation_artifact_is_rejected` — because `"label-blob"` matches `_LABEL_TERMS` on the value text, so the violation is raised before any edge is resolved. Direct probe (`/tmp/l01/p9_efficacy.py` section C): value `'label-blob'` → `LABEL_FIREWALL_VIOLATION` by name; only the value `'artifact-9'` genuinely requires identity resolution. Consequence: two of the three "alias" tests would still pass if transitive reference discovery were deleted entirely (the mutation kills exactly one of them), so reference discovery is pinned by a single test case with a single spelling.

### L01-E2 | FILE=tests/gate1/unit/test_lineage.py:34-41,63-64,108-116
- ASSERTION: the `digest_preimage` and `envelope` parametrization cells (`b'{"gold_label": "labels-v1"}'`), `("payload", "gold_label_ref:labels-v1")`, `("identity_material", '{"judgment_ref": "labels-v1"}')`, and the docstring claim that JSON fragments "are re-inspected structurally" (`src/gate1/lineage.py:211-217`).
- WHY_VACUOUS: the structural JSON re-inspection has **zero coverage**. Mutant `NO_json_reparse` (delete the `_parsed_json` → `_find_label_channel` re-entry at `src/gate1/lineage.py:214-216`) leaves **38/38 tests passing**. Every "preimage" assertion is already satisfied by the flat `_LABEL_TERMS` search over the raw text, so the suite cannot detect removal of the re-parse. The path is load-bearing, not dead code: probe section A of `/tmp/l01/p9_efficacy.py` shows the escaped spelling `'{"gold\\u005flabel": 1}'` has `raw regex match = False` and is caught **only** by the JSON re-parse (`LABEL_FIREWALL_VIOLATION` after `json.loads` → key `gold_label`). Same class of hole on the reference side is D1, which this coverage pattern is structurally unable to catch.

### L01-E3 | FILE=tests/gate1/unit/test_lineage.py:180-183,196-199
- ASSERTION: `assert ranking_a.identity_material == ranking_b.identity_material` (L182), `assert ranking_a.cache_identity == ranking_b.cache_identity` (L183), `assert ranking_a.sealed_bytes == ranking_b.sealed_bytes == sealed` / `sealed_digest == … == digest` (L180-181), and the post-mutation re-assertions at L198-199.
- WHY_VACUOUS: all four blocks hold with the validator call removed — they never consult `validate_lineage`. L180-181/L198-199 echo constructor inputs back; L182-183 are **self-comparing**: `ranking_a` and `ranking_b` are two `ArtifactNode`s built by the same `sealed_ranking()` factory from the same literal dicts (`{"query": "q1", "candidate_set": ["a", "b"]}`), so the assertion tests `_freeze` determinism and "two literals are equal", not the test's stated claim that identity is independent of the label set — no label value participates on either side, and no identity function (e.g. `ranking.ranking_identity`) is invoked at all. Verified by direct evaluation without any validator (`/tmp/l01/p9_efficacy.py` section B: all `True`). Confirming mutant: `STUB_validate_lineage` (immediate `return ()`) makes these individual assertions still true while the test as a whole goes red on the two `== ("ranking-1",)` comparisons.

### L01-E4 | FILE=tests/gate1/unit/test_lineage.py:101-103
- ASSERTION: `assert isinstance(carriernode.payload, Mapping)` and `with pytest.raises(TypeError): carriernode.payload["arm_id"] = "arm-2"`.
- WHY_VACUOUS: both blocks are independent of the validator — they hold on a node that is never validated at all (`/tmp/l01/p9_efficacy.py` section B prints `L101 isinstance(payload, Mapping): True` and `L102-103 TypeError: yes` with no `validate_lineage` call in scope). They pin `_freeze`'s projection/immutability (useful, and `NO_freeze` does kill this test), but they are not evidence of the firewall rejection asserted in the same test; only the final `pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION")` block is.

### L01-E5 | FILE=tests/gate1/unit/test_lineage.py:34-41,70-75
- ASSERTION: `_CONTAMINANT_CHANNELS` + `test_pre_evaluation_stages_reject_label_on_every_channel` claims label rejection "on every channel" for `RANKING/CANDIDATE/ARM_OUTPUT`; the real node content cross-product is 4 stages × 7 channels (`payload, identity_material, digest_inputs, cache_identity, sealed_bytes, sealed_digest, input_refs`) = 28 cells (label-content enforcement is meaningful in 3 stages × 6 content channels = 18).
- WHY_VACUOUS: nominal vs genuinely exercised cells diverge. (a) `sealed_bytes` is omitted from `_CONTAMINANT_CHANNELS`; it is pinned by exactly one test for RANKING only — mutant `NO_sealed_label_scan` fails **1 of 38** tests, so the CANDIDATE×sealed_bytes and ARM_OUTPUT×sealed_bytes cells are enforced by code but unexercised; the sealed-artifact requirement itself is pinned by 1 test (mutant `NO_sealed_requirement` → 1 failure), which is why D2 went unnoticed. (b) The EVALUATION column never appears in the parametrized matrix, so 4 stage-cells are nominally absent. (c) The `digest_preimage` cell is key-name detection, not the digest/identity channel its name implies (see E2). (d) Branch-level mutation sweep of `src/gate1/lineage.py` against the **whole** `tests/gate1` suite leaves **8 of 13** `_fail` branches unpinned: `ARTIFACT_REGISTRY_ID_MISMATCH`, `SEALED_ARTIFACT_DIGEST_MISMATCH`, `SEALED_ARTIFACT_BYTES_MISSING`, `EMPTY_ARTIFACT_ROOTS`, root `ARTIFACT_STAGE_MISMATCH`, both `INVALID_ARTIFACT_CHANNEL` raises, and `DUPLICATE_ARTIFACT_ID`. All eight behaviours are correct when probed directly (`/tmp/l01/p12_unpinned.py`), so these are coverage gaps, not behaviour bugs — but the suite would not notice if any of them were deleted.

## EVIDENCE
Environment: worktree `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j`, `.venv-gate1/bin/python` (pytest 8.3.3). All probes are read-only and live in `/tmp/l01/`; this lane wrote nothing in the repository except this memo. Write-surface check: `git status --porcelain --untracked-files=all | grep -v goals/root-j/lanes/` is empty for this lane. During the run the owning Root-J writer concurrently modified `src/gate1/verify.py` and `tests/gate1/unit/test_framework_verifier.py` (payload-closure repair for another lane, mtime 18:19:17); those are not this lane's changes, and `_LABEL_TERMS` there is unchanged, so the D3 cross-check still holds. `src/gate1/lineage.py`, `tests/gate1/unit/test_lineage.py`, `src/gate1/errors.py` and `src/gate1/descriptors.py` are unmodified versus the base SHA in both the commit and the working tree.
Base pin: `git rev-parse 187baad5:src/gate1/lineage.py` = `git rev-parse HEAD:src/gate1/lineage.py` = `79c35856884cacdbc18b74f1d5e054b86d2737a4`; `git diff --stat 187baad58939c7cfc961c31958d11f5dfd34f263..HEAD -- src/gate1/lineage.py tests/gate1/unit/test_lineage.py src/gate1/errors.py src/gate1/descriptors.py` is empty, so every probe below ran against the base revision even though HEAD advanced to `6afbbf24` (plan doc + unrelated determinism test).

Commands run (all from the worktree root, each exited 0 unless noted):
- Baseline: `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1/unit/test_lineage.py -q` → `38 passed in 0.03s`.
- `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l01/p1_preimage_ref.py` → D1 (dict control rejected; str/bytes preimage and key-position accepted).
- `... /tmp/l01/p2_sealed.py` → D2 (A rejected; B/C/D/E accepted).
- `... /tmp/l01/p3_depth.py` → D4 (`nested_list[500]/[2000]`, `nested_json_str[2000]`, `cyclic_list` → untyped `RecursionError`; `[50]`, `nested_dict[500]`, `nested_json_str[200]` fine; `sys.getrecursionlimit() = 1000`).
- `... /tmp/l01/p4_mut.py` → D5 (`bytearray is-same-object: True`; re-validation catches the mutation, so MINOR).
- `... /tmp/l01/p5_channels.py` → D1 channel sweep (10 preimage cells accepted, 10 dict/bare-id cells rejected, `sealed_bytes` preimage accepted).
- `... /tmp/l01/p6_spelling.py` → D3 + sibling-verifier divergence table.
- `... /tmp/l01/p7_binary.py` → D7 (4/4 binary cases `INVALID_ARTIFACT_CHANNEL`).
- `... /tmp/l01/p8_matrix.py` → stage × channel matrix (below).
- `... /tmp/l01/p9_efficacy.py` → E2 escaped-spelling re-parse evidence, E3/E4 validator-independent assertions, E1 name-vs-identity discrimination.
- `... /tmp/l01/p10_misc.py` → D6 (base64/hex/utf-16le accepted; bytes key accepted) and H4 (stage-order inversion accepted).
- `... /tmp/l01/p11_surrogate.py` → H2 (no crashes; undecodable bytes fail closed).
- `... /tmp/l01/p12_unpinned.py` → E5 coverage gaps behave correctly when probed.
- `.venv-gate1/bin/python /tmp/l01/mutate.py` (copies `src/gate1` to `/tmp/l01/mut/src/gate1`, mutates the copy, runs `tests/gate1/unit/test_lineage.py`):
  ```
  STUB_validate_lineage     38 failed
  NO_field_label_scan       21 failed, 17 passed
  NO_sealed_label_scan       1 failed, 37 passed
  NO_sealed_requirement      1 failed, 37 passed
  NO_depth_check             1 failed, 37 passed
  NO_freeze                  5 failed, 33 passed
  NO_reference_discovery     1 failed, 37 passed
  NO_json_reparse           38 passed            <-- E2
  ```
- `.venv-gate1/bin/python /tmp/l01/mutate2.py` (per-branch mutation of `lineage.py`, run against all of `tests/gate1`; number of tests that fail when the branch is deleted):
  ```
  DANGLING_ARTIFACT_REFERENCE 1 | LINEAGE_CYCLE 1 | DEPTH_EXCEEDED 1 | STAGE_FIREWALL 6 | UNSEALED_EVAL 1
  ARTIFACT_REGISTRY_ID_MISMATCH 0 | SEALED_DIGEST_MISMATCH 0 | SEALED_BYTES_MISSING 0 | EMPTY_ROOTS 0
  STAGE_MISMATCH_ROOT 0 | INVALID_CHANNEL 0 | DUPLICATE_ID 0 | INVALID_CHANNEL_BYTES 0   <-- E5 (8 unpinned)
  ```

Stage × channel matrix (`/tmp/l01/p8_matrix.py`; cell = outcome of `validate_lineage` for a root of that stage carrying that channel):

```
=== recognized label content ("gold_label_refs": [{"artifact_id": "ev-9"}]) ===
channel                    RANKING     CANDIDATE    ARM_OUTPUT    EVALUATION
payload             LABEL_FIREWALL   LABEL_FIREWALL  LABEL_FIREWALL   UNSEALED_EVALUATION
identity_material   LABEL_FIREWALL   LABEL_FIREWALL  LABEL_FIREWALL   UNSEALED_EVALUATION
digest_inputs       LABEL_FIREWALL   LABEL_FIREWALL  LABEL_FIREWALL   UNSEALED_EVALUATION
cache_identity      LABEL_FIREWALL   LABEL_FIREWALL  LABEL_FIREWALL   UNSEALED_EVALUATION
sealed_bytes        LABEL_FIREWALL   LABEL_FIREWALL  LABEL_FIREWALL   PASS (labels legal)
sealed_digest_only  SEALED_ARTIFACT_BYTES_MISSING (all four stages)

=== reference to a registered EVALUATION artifact through that channel ===
channel                     RANKING   CANDIDATE   ARM_OUTPUT   EVALUATION
payload/dict          LABEL_FIREWALL  LABEL_FIREWALL  LABEL_FIREWALL  UNSEALED_EVALUATION
payload/preimage             PASS        PASS          PASS      UNSEALED_EVALUATION   <-- D1
payload/key                  PASS        PASS          PASS      UNSEALED_EVALUATION   <-- D1
input_refs            LABEL_FIREWALL  LABEL_FIREWALL  LABEL_FIREWALL  UNSEALED_EVALUATION
identity_material/dict LABEL_FIREWALL LABEL_FIREWALL  LABEL_FIREWALL  UNSEALED_EVALUATION
digest_inputs/preimage       PASS        PASS          PASS      UNSEALED_EVALUATION   <-- D1
cache_identity/dict   LABEL_FIREWALL  LABEL_FIREWALL  LABEL_FIREWALL  UNSEALED_EVALUATION
sealed_bytes/preimage        PASS        PASS          PASS          PASS               <-- D1
```
Genuinely-exercised count from the mutation data: reference-discovery is pinned by 1 test (only `payload/{dict,bare}` with an alias id), sealed-content scanning by 1 test (RANKING only), the sealed-artifact requirement by 1 test, and the JSON re-parse path by 0 tests. The remaining cells listed above are enforced by code but are not pinned by any assertion.

Historical findings #1–#5 status: #1 (label-free alias to an EVALUATION artifact) is fixed for dict/bare-id values and **still broken for preimage and key-position values** (D1); #2 (envelope projection/freeze) is fixed for Mapping/list/set/envelope, residual for `bytearray` (D5); #3 (bytes/str digest preimages invisible) is fixed for label *names* in UTF-8 text, **not for artifact references (D1) nor for encoded preimages (D6)**; #4 (EVALUATION root without a sealed ranking input) is **reproducible verbatim** (D2); #5 (RecursionError on deep chains) is fixed for chain depth, **still broken for channel structure (D4)**.
