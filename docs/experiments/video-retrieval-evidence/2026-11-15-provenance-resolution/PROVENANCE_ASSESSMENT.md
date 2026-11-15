# Source/session provenance resolution

## Evidence basis

This addendum uses the pre-existing 130-file metadata inventory, its FFprobe-derived source/probe map, the 390-frame native-PTS inspection manifest, the local contact sheets, and a revised 18-item candidate montage. It did not repeat inventory, read or decode source videos, load a model, or create an index.

The repository's canonical contract defines a source revision as an immutable statement about a specifically read revision, with occurrence ID, byte/digest evidence and probe evidence. The existing records cross-check alias, byte count, SHA-256 and video codec for all 130 files; all 130 digests are unique. **The minimum of six archive source revisions is therefore met (`VERIFIED`).** This identifies the exact files in the authorized local archive. It does not reconstruct upstream camera-original lineage.

The Owner's assertion that all 130 are distinct recordings, without trims or re-exports of each other, is preserved separately. The prior exact-byte scan found zero identical pairs. No transformed/partial source-duplicate search was repeated because it would rediscover a relation the Owner has already ruled out without contrary evidence.

## Candidate relationships

| Candidate group/relation | Evidence | Status | Interpretation |
|---|---|---|---|
| Timestamped DJI capture series | 59 files have filename timestamps, a complete sequence-number range 1–59, and embedded timecode tags. Timestamps span about 4 hours 38 minutes, with several long gaps. | `PLAUSIBLE_BUT_UNVERIFIED` | Supports one capture-series family and ordering. It does not establish a single session or session boundaries; no device serial is available and the timecode-to-wall-clock relation is undocumented. |
| Fujifilm X-H2S sequence | 59 files share a model comment and unique consecutive DSCF sequence values; no capture date/time or serial is present. | `PLAUSIBLE_BUT_UNVERIFIED` | Supports a model-specific capture sequence, not a verified session/event. |
| Fujifilm X-H2 sequence | 12 files share a model comment and unique consecutive DSCF sequence values; no capture date/time or serial is present. | `PLAUSIBLE_BUT_UNVERIFIED` | Supports a separate model-specific sequence, not proof of a separate session/event. |
| Cross-camera event/session relationships | Sparse contact sheets show overlapping ballet/studio context. Fuji capture dates are unavailable. | `NOT_OBSERVED` | Context is a reason to ask for provenance, not proof of a shared session. |
| Upstream source lineage | All files contain common VideoProc/Lavf processing metadata; no parent revision ID or creation-time tag is recorded. | `NOT_OBSERVED` | Common processing does not establish a common source parent. |
| Contradictory session evidence | No session identifiers, camera serials, or authoritative event records contradict or verify the proposed groups. | `NOT_OBSERVED` | No session edge is classed `VERIFIED` or `CONTRADICTED`. |

The local-only human-adjudication worksheet contains seven bounded prompts: three camera-series questions, three cross-camera event links, and one optional filename/source-lineage question. It includes aliases for the grouped members and blank adjudication fields. It does not ask the Owner to classify 130 files one by one.

## Gate 0 decision

The full archive is a **conditional corpus candidate**: 107.7696 minutes and 130 verified current source revisions meet the frozen 60–120 minute and six-revision requirements. It is **not yet eligible or frozen** because the contract also requires at least three recording sessions, and this evidence establishes zero verified sessions. If grouped adjudication establishes three or more sessions, the full 130-file set can be proposed without a development/evaluation split; otherwise Gate 0 remains blocked or requires another justified corpus. The optional 10–15 minute development subset should be omitted unless configuration work needs it.

Gate 0 execution separately requires **two independent human reviewers** to inspect the full evaluation corpus, label relevance under the frozen rubric, and resolve disagreements. Neither sparse-frame inspection nor provenance adjudication satisfies this requirement.

## Gate 1 decision

The revised **18-item candidate pool** contains 10 timestamped DJI videos, five X-H2S videos, and three X-H2 videos. It preserves visually similar but distinct ballet-class scenes as hard-negative candidates and adds seated/solo and paired contexts. All per-video visual strata remain `EDITORIAL_INFERENCE` from at most three sparse frames. No per-file identifiers or visual evidence are published.

No 6/12 development/holdout partition is safe yet. Camera models, sequence numbers, different framing, or visual resemblance alone do not establish independent event/session families. After the grouped adjudication, allocate complete verified families: six development items from families disjoint from twelve holdout items. If the 18 candidates do not contain sufficient disjoint families, retain their nomination and source independent holdout items elsewhere in the archive.

## Smallest next step

Resolve worksheet prompts P1–P6 with exact recording-session/event IDs and evidence references. P7 may remain `NOT_OBSERVED` if upstream original-source lineage is unavailable. Once that confirms at least three Gate 0 sessions and gives a disjoint Gate 1 family allocation, prepare a separate freeze packet. Gate 0 still needs two independent full-corpus relevance reviewers. No benchmark, model execution, indexing, or Gate promotion is authorized by this report.
