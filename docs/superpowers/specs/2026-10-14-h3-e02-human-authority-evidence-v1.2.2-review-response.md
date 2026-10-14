# H3-E02 v1.2.2 Review Response and Design

**Status:** Owner-authorized design/review only. No implementation, provider selection, or activation is authorized.

## v1.2.1 independent review

The read-only architecture/security review of candidate `a83d5088c155df4c98594d83ff5eea0b965617cf` (tree `128eab85d42eac023f699996a8986a3022f7d01d`) returned `REVISE`; tests run: `NONE`. The reviewer accepted the direction of atomic single-use evidence, locked freshness checks, bootstrap-only trust, explicit owner/provider boundary, and exact v1.1.1 source provenance. Findings were: (1) restricted ASCII and nested target-plan serialization were not fully specified, including canonical base64url pad-bit handling; (2) the response incorrectly described timestamps as part of the decision context; and (3) single-record atomicity was a logical invariant, without a selected storage primitive, lock ownership, or verified crash durability.

The exact v1.2.1 core.md SHA-256 was `692e86db2ab2ef7458a914546df0896a487773391350b8249dbb03ac0787d4e7`, core.json SHA-256 was `67d6ff852b4beb4db559d0fe696bcb81ac46919624e179b18cbc2addfa39de5c`; their exact Git blobs are recorded by candidate commit/tree and can be recomputed from those immutable objects.

## v1.2.2 corrections

- Define a byte-exact context grammar: ASCII token syntax and length bounds for every identifier; fixed nested `target_plan` key order; no string escaping is possible in accepted values; exact unpadded base64url nonce decode/re-encode rule; and exact context digest framing.
- Keep issue/expiry/freshness times out of the editorial decision context. Define them separately as non-negative unsigned 64-bit Unix epoch seconds with canonical decimal encoding in signed evidence/verifier output. The verifier/provider clock, skew and freshness thresholds remain provider-profile decisions and require owner approval.
- State that append/consumption atomicity is a contract-level linearization requirement, not a claim of storage crash safety. Any later implementation design must name and validate its lock identity/ownership, no-clobber atomic publication primitive, and durability/recovery semantics against the actual storage backend. If those semantics cannot be proved for that backend, publication is refused. This review does not authorize source work or select a backend.

The exact immutable v1.2.2 core pair is presented for another independent documentary review. All provider, trust bootstrap, clock, key/credential lifecycle, revocation source, operational grant, controller admission, production authentication, source implementation, and activation boundaries remain unchanged and unauthorized.
