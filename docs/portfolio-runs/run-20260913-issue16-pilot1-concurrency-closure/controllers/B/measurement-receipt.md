# Controller-B measurement receipt

- command: `python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode two`
- command target: checked-in candidate path above; no inline script or `/tmp` copy
- repeated modes: `single`, `two`, each run twice
- output: one JSON object on stdout; structured failure JSON on stderr with non-zero exit
- observed two-controller accounting: exactly six unique useful children, all `completed`
- observed IDs: `A-B-01`, `A-B-02`, `A-B-03`, `B-B-01`, `B-B-02`, `B-B-03`
- observed evidence: explicit `start_ns`/`end_ns`, interval-derived `overlap_pairs`, `overlap_observed=true`
- recovery: stable checkpoint event, recovered true, non-negative duration
- evidence class: `MEASURED`
- supplemental timing: `start_span_seconds`, `end_span_seconds`, and recovery duration; timing alone is not the claim
