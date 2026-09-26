# Root-O R1 / PROB-ROOT-O-012

- Root: `root-o-remediation-vipfvs-012`
- Goal: `goal-20260926-root-o-remediation-vipfvs-012`
- Frozen base: `458960a855800ff915a7ab26f7f511f6dcfbf557`
- Product terminal: `a091e2997b70a23e04bde3b460b08e9f0c43c922`
- Current canonical main observed: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Current admin authority: `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`

The repair adds one shared frame-record projection in `src/vip_fvs/real_source_service.py`. Legacy top-level `frames` takes precedence; otherwise combined `packets_and_frames` rows contribute only when they are mappings with `type == "frame"`. Both frame-authority and diagnostic frame reading use this projection. Selected-stream filtering, exact integer/string-integer timestamp handling, timestamp alias order, packet separation, source-native PTS/timebase authority, and semantic timestamp non-authority remain in place.

Product and test changes are limited to the two authorized paths. `real_source_probe.py` and `source_adapter.py` were not modified. The final state is `BLOCKED_VERIFICATION`: the SOURCE-AUTH contract suite has one pre-existing stale assertion (`[1, 2]` versus current admin ordinals `[1, 2, 3]`). The current admin runtime proof itself resolves this root and reports zero unauthorized paths and no `DENY`.
