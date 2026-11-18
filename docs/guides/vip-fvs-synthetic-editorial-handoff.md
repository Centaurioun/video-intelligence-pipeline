# Generated fixture editorial handoff

This local-only path demonstrates a non-production handoff using generated media and a persistent synthetic index. It creates a non-binding retrieval `POINT`, separately measures the integer source-PTS interval supplied by the operator, writes and reopens ReviewBundle v4, then requires a separate caller-supplied `SYNTHETIC_HUMAN` fixture decision before producing a preview, QC result, and receipt. All outputs remain ineligible for production/export.

Use the same `--model-profile-json` and `--fake-embedder` settings when indexing and preparing. The query step inside `fixture_editorial_cli prepare` resolves the runtime from that profile and checks the persisted generation with the existing index engine.

```sh
export PYTHONPATH=src:experiments:scripts:.
PY=.venv-gate0/bin/python
FFMPEG=/opt/homebrew/bin/ffmpeg
FFPROBE=/opt/homebrew/bin/ffprobe
WORK=/tmp/vip-fvs-generated-demo
mkdir -p "$WORK/source"
"$FFMPEG" -v error -y -f lavfi -i 'testsrc=size=160x90:rate=25' -frames:v 5 \
  -c:v mpeg4 -pix_fmt yuv420p -video_track_timescale 1000 "$WORK/source/generated.mp4"
```

Create the canonical provenance sidecar:

```sh
"$PY" - "$WORK/source/generated.mp4" "$WORK/source/provenance.json" <<'PY'
import hashlib, json, pathlib, sys
source, sidecar = map(pathlib.Path, sys.argv[1:])
sidecar.write_text(json.dumps({"source_kind":"synthetic", "sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                               "generator":"local-lavfi-testsrc"}, sort_keys=True, separators=(",", ":")) + "\n")
PY
```

Use the normal synthetic `index-local --fake-embedder` flow to index `generated.mp4` into a fresh index root. This example uses the default fake runtime; `prepare` uses that same runtime by default.

```sh
"$PY" -m vip_fvs.cli index-local --source "$WORK/source/generated.mp4" \
  --index-root "$WORK/index" --fake-embedder
```

Write the separately requested interval as integer source PTS, for example:

```json
{"start_pts":40,"end_pts":80}
```

Prepare a v4 bundle. The command performs a fresh query of the existing index; it does not use a handwritten or test-internal hit:

```sh
"$PY" -m vip_fvs.fixture_editorial_cli prepare \
  --source "$WORK/source/generated.mp4" --provenance "$WORK/source/provenance.json" \
  --index-root "$WORK/index" \
  --source-revision-id generated-revision-1 --query 'synthetic generated frame' \
  --interval "$WORK/interval.json" --output "$WORK/prepared" \
  --run-id fixture-run-1 --attempt-id fixture-attempt-1 --ffprobe "$FFPROBE"
```

Inspect the saved `prepared/review-bundle.json`; the retrieval assertion remains `MATCHED`, `POINT`, and nonbinding, while refinement separately carries measured PTS and timebase evidence. Write a separate decision JSON using the exact `refinement_id` in that bundle, `principal_kind: SYNTHETIC_HUMAN`, `fixture_scope: SYNTHETIC_FIXTURE`, `decision_class: ACCEPT`, a caller-chosen decision ID/principal reference, and a non-empty rationale. Run the finish step:

```sh
"$PY" -m vip_fvs.fixture_editorial_cli preview \
  --bundle "$WORK/prepared/review-bundle.json" --provenance "$WORK/source/provenance.json" \
  --decision "$WORK/decision.json" --output-root "$WORK/preview" \
  --ffprobe "$FFPROBE" --ffmpeg "$FFMPEG" --run-id fixture-run-1 \
  --attempt-id fixture-preview-1
```

Tampered bundle/refinement pins, missing or non-fixture decisions, and invalid PTS intervals are refused. `preview-receipt.json` reports both `production_eligible: false` and `export_eligible: false`. This example does not assess authentic retrieval quality or human editorial suitability.
