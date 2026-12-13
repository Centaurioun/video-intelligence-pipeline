# C03 Independent Review F04: Transport and Protocol Integrity

**Review status:** `FINDING — strict JSON number decoding is incomplete`
**Review baseline:** `0b05a9447904116b407142be100eb3bec0abfb23`
**Scope:** source-only review of the frozen Python JSON Lines bridge; no product or test edits, runtime/media/provider activity, or operational activity.

## Finding F04-1 — Non-finite JSON numbers pass request decoding

**Severity:** Low (protocol correctness; potentially medium if a downstream operation interprets non-finite values as meaningful input).
**Validity:** Valid finding, with bounded impact established from source.
**Root cause:** `json.loads` uses Python's permissive default `parse_constant`, which accepts the non-standard tokens `NaN`, `Infinity`, and `-Infinity`. `_unique_object` rejects duplicate keys but does not reject these tokens or recursively validate finite numeric values. The bridge subsequently permits nested dictionaries for `inspect_visual_evidence` candidates and passes them to the visual evidence handler without checking nested values.

Evidence:

- `src/vip_fvs/bridge.py:52-58` rejects duplicate object keys only.
- `src/vip_fvs/bridge.py:192-198` decodes UTF-8 and calls `json.loads(..., object_pairs_hook=_unique_object)` without `parse_constant` or a post-parse finite-number walk.
- `src/vip_fvs/bridge.py:451-468` accepts candidate dictionaries and forwards them to `_inspect_visual_evidence`; no recursive finite-value check is present at this transport boundary.
- `src/vip_fvs/bridge.py:546-560` correctly sets `allow_nan=False` when encoding responses. That protects emitted JSON, but does not make request decoding strict.

Counterexample: an otherwise valid `inspect_visual_evidence` request can contain `{"candidates":[{"score":NaN}]}`. Python's JSON decoder materializes `NaN` as a float; it is not rejected by the candidate container checks and reaches the handler. This is invalid JSON under RFC 8259, so accepting it violates strict JSON protocol decoding. Whether the current visual handler uses such a nested value is not established by this review; no downstream exploitation or externally visible incorrect result is claimed.

**Minimal alternative:** supply a `parse_constant` callback that raises `ValueError` (mapped to `BRIDGE_REQUEST_INVALID`) for all three tokens. Add one bounded regression case for each token, including nested candidate data. A recursive finite-number validation pass is another option, but is broader than needed if the only non-standard number forms to reject are the decoder's constants. Python's default decoder also maps a syntactically valid exponent such as `1e999` to positive infinity; if the contract requires every decoded number to remain finite, separately validate parsed floats recursively (or use a bounded `parse_float` implementation).

## Checks that passed by source inspection

- **Envelope/data shape:** exact top-level key set, exact `dict` checks, ASCII request-ID allowlist, exact integer protocol-version check (rejects `true`), operation allowlist, per-operation argument allowlists, required fields, and operation-specific strict type/bounds checks are present (`bridge.py:197-210`, `:275-320`, `:327-468`). Duplicate keys at every JSON object depth are rejected by the object-pairs hook.
- **Input framing/size:** direct `handle_line` rejects byte strings over 65,536 bytes (`bridge.py:25`, `:195-196`). `run_stdio` reads at most `MAX_LINE_BYTES + 2`, accepts newline-terminated bounded payloads (including CRLF stripping), rejects unterminated records, and drains an oversized record through its newline before parsing the next record (`bridge.py:793-817`). This source structure resynchronizes on LF after overlong input; the existing unit test covers valid plus unterminated input, but not an overlong record followed by a valid record.
- **Response framing/size:** `_encode` uses compact UTF-8 JSON with `allow_nan=False`, enforces `len(encoded)+1 <= max_bytes`, and replaces oversize output with a bounded error envelope (`bridge.py:546-561`). Visual-evidence responses use their configured byte limit; other operations use `MAX_LINE_BYTES` (`:241-246`). The minimum allowed visual budget is not independently established here.
- **Malformed/error payloads:** malformed UTF-8 and JSON become `BRIDGE_REQUEST_INVALID`; transport-coded `ValueError`s are allowlisted and unknown codes collapse to that generic error; unexpected exceptions become `BRIDGE_INTERNAL_ERROR` (`bridge.py:228-240`). Errors omit untrusted payload text.
- **Quarantine/resynchronization:** no persistent parser buffer or partial JSON state exists in Python; each request is one line. Overlong input is discarded to LF. At EOF without LF, the process emits one error then exits. A producer that never supplies LF after an oversized record can keep the reader blocked while it drains; this is a local stdio peer availability limitation, not a parser desynchronization. An explicit read deadline is outside the current API.
- **Request identity:** syntactically valid request IDs are echoed (`bridge.py:202-205`, `:222-227`); the Swift caller also checks protocol version and exact request-ID equality (`VIPDesktopApp.swift:820-834`). The Python server does not maintain a replay/idempotency cache. I found no contract establishing request IDs as deduplication keys, so repeated IDs are not classified as a finding. Mutating operations can therefore execute again if a caller resubmits a request; callers must treat the ID as correlation only unless a separate idempotency contract is adopted.

## Verification and limits

- Frozen HEAD and tree were verified before review: `0b05a9447904116b407142be100eb3bec0abfb23` / `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5`.
- Attempted focused command: `python -m pytest -q tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_bridge_personal_local_search.py tests/vip_fvs/integration/test_personal_local_bridge.py`. It could not collect because the active Python 3.14 environment has no `pytest` (`No module named pytest`). No environment recovery/install was attempted. Direct import also could not resolve the project package without `PYTHONPATH`; with `PYTHONPATH=src`, import stopped at missing `persistent_local_index`. Thus no tests or executable counterexample were run.
- Conclusion is a static source finding. No downstream handler impact, production behavior, timing, resource-exhaustion resistance, or live bridge operation was verified.
