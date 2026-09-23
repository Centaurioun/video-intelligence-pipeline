# Authorization digest preimages

This companion is part of the owner-review package only. It does not grant
authorization and is not consumed by the prepare CLI.

`query_digest` and `index_digest` use the exact current implementation in
`src/vip_fvs/pilot_authorization.py`:

```text
sha256(json.dumps(value, separators=(",", ":")).encode())
```

`policy_digest` and `scope_digest` use the repository canonical JSON rule from
`src/gate0/canonical_json.py`: UTF-8, sorted keys, compact separators,
`ensure_ascii=false`, finite-number rejection, and no trailing LF.

The exact policy preimage is:

```json
{"allowed_stages":["decode","embed","index","probe","retrieve","refine"],"authorization_id":"auth-real-source-fvs-acceptance-20260921-v1","excluded_operations":["human_decision","real_plan","preview","render","export","production","gate_promotion","sibling_directory_traversal"],"local_only":true,"model_download_allowed":false,"provider_network_allowed":false,"purpose":"REAL_SOURCE_FVS_PREPARE_ACCEPTANCE","revoked":false,"terminal_state":"AWAITING_EDITORIAL_DECISION"}
```

Its digest is:

```text
6d0f613a4668b08ad331f90016ed02410dd4556998b98df66a25274fb7e461de
```

The exact scope preimage is:

```json
{"device":"mps","index_root":"/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/index","model_identity":"google/siglip-base-patch16-224","model_revision":"7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed","output_root":"/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/output","query_digest":"432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d","run_dir":"/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/run","selected_stream_index":0,"semantic_space_id":"3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a","source_revision_id":"real-source-acceptance:kolaj-1-uzun:3834a376ecdb0358","source_sha256":"3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139","weights_sha256":"2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"}
```

Its digest is:

```text
dd542434577647418e27f77162c35145aab90c1a7a1dd107a9935cefc778b3a3
```

`record_digest` uses the current loader rule: the complete flat authorization
object with only `record_digest` removed, compact sorted-key JSON,
`ensure_ascii=false`, UTF-8, SHA-256. The resulting digest is:

```text
275144d5f49a3efd4cd2b24dbac5bbe04e6fd8074ce6e3a6c875fc0be2931e73
```
