# lane-t6-faultpaths — Root-F Task 6 revalidation against current Root-K

**Base SHA (verified):** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
**K substrate product SHA:** `ba4e0f84d957c048fd77f6b48e32506fd5975b73`
**K interface digest at start:** `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`
**Historical F frontier read:** `063de4075763193468c20e97bbcbac367aebb326` (plan blob `8f5a7c51…`, spec blob `90fe6979…`)
**Write mode:** read-only outside the two lane artifacts. No test file created, no product/test/schema edit, no git state mutation.

Machine-readable detail (14 rows, answers A–F, 9-node blueprint, 5 blockers, 8 probes) is in
[report.json](./report.json). This memo is the narrative + the decisions the parent needs.

---

## 1. Bottom line

All 14 historical Task-6 node ids were revalidated against the current K code.

| status | count | node ids |
|---|---|---|
| `VALID_AS_WRITTEN` | 2 | row/byte disagreement (writer reconciliation); SQLite-abort tail repair |
| `NEEDS_ADAPTATION` | 6 | lock refusal while a real writer holds the lock; partial-append at the real write seam; query-path manifest-ahead/short/unaligned; post-commit manifest-mirror failure; constructed-tail labelling; pre-`IN_PROGRESS` abort residue |
| `DUPLICATE_OF_EXISTING_K_TEST` | 5 | tail+lower-mirror repair; after-`IN_PROGRESS` retry; thumbnail defect; failed-source isolation/retry; lower-mirror tolerance |
| `NO_LONGER_VALID` | 1 | fault-record confirmed-injection + closed schema (the apparatus was never built, at the F frontier or at the L base) |

**Net new coverage L actually needs: 9 nodes, not 14.** Five of the historical ids re-test oracles that K's own suites and falsification lanes already pin, three of them with identical assertions.

---

## 2. Answers in one screen

**A — writer lock.** `storage.WriterLock` (`storage.py:297`), `flock` in `__enter__` (`:304–313`), refusal `RuntimeError("CONCURRENT_WRITER")` at `storage.py:311`. There is exactly **one** product acquisition site: `indexer.py:369` inside `index_inputs`. It is taken **after** `open_or_create_generation` at `indexer.py:368`, so **K DEF-4 is still open** at the L base. On the coordinator path the lock is acquired **per source** (`retrieval_adapter.py:220` → `index_inputs`), so `run_multi_source` has **no invocation-spanning lock**.

Yes, a test can pause a first writer deterministically. PROBE4: run the first `index_inputs` in a thread with `persistent_local_index.indexer.sample_one_pass` wrapped to set an event and block — at the pause `source_objects` has 0 rows (still before `_mark_in_progress` at `indexer.py:202`) and a second `index_inputs` raises `CONCURRENT_WRITER`. To pause *after* `IN_PROGRESS`, wrap `indexer.append_source_segment` (`indexer.py:204`). Seam inventory (all verified present): `probe_stream` `:176`, `sample_one_pass` `:177`, `make_thumbnail` `:185`, the `image_embedder` **callable parameter** `:198`, `append_source_segment` `:204`, `reconcile_vector_tail` `:203`/`:372`/`:157`, `_publish_thumbnails` `:227`, `storage._write_manifest_mirror_from_paths` `:390`/`:513`, and `pathlib.Path.open` on `generation.vectors` (`storage.py:450`).

**B — reconciliation vs mirroring.**
`reconcile_vector_tail(paths: GenerationPaths, conn: sqlite3.Connection, row_width_bytes: int) -> tuple[int, int]` at `storage.py:347`; resume call sites `indexer.py:372` (inside the lock, before any source), `:203`, `:157`.
`_write_manifest_mirror_from_paths(paths: GenerationPaths, conn: sqlite3.Connection, committed_rows: int) -> None` at `storage.py:517`; called post-commit from `storage.py:513` and from reconciliation at `storage.py:390`.

**C — the historical claim is still true.** Row/byte agreement is checked in **exactly one place**: `reconcile_vector_tail` `storage.py:366–369` (`COMMITTED_ROWS_BYTES_DISAGREE`). The **query opener** `search.py:486–581` checks alignment (`:540–543`), manifest-not-ahead (`:544–548`) and physical length (`:549–553`) and performs **no** row/byte comparison anywhere in `:519–555`. Writer reconciliation checks all four.

**D — codes.** `CONCURRENT_WRITER` `storage.py:311`. `MANIFEST_MISMATCH` `model_space.py:320`/`:332` only (immutable identity, inside `validate_manifest_compatibility`), **not** the mirror-ahead code — the mirror-ahead token is `MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE` at `storage.py:375` and `search.py:547`. `VECTOR_FILE_SHORTER_THAN_COMMITTED` `storage.py:381`, `:442`, `:545`, `search.py:552`. `GENERATION_MISMATCH` `storage.py:227`, `:254`, `:258`, `search.py:532`, `:537`, `:633`. `THUMBNAIL_PUBLICATION_FAILED` `indexer.py:231`.

**E — not reproducible without a K hook** (full list + required labels in report.json): true SIGKILL at the fsync→transaction boundary (`append_source_segment` is one function with no failpoint); power-loss/journal durability; hard-kill staging residue (`indexer.py:240` always cleans); and *invocation-level* writer exclusion on the multi-source path, which **does not exist** — asserting it would assert a behaviour the code lacks. All of those must be `CONSTRUCTED STATE` with `injection_confirmed=False` → `NOT_OBSERVED` plus a reason, never "observed crash". Everything else in the historical fault list **is** reachable through a public seam (PROBE1–PROBE8).

**F — coexistence.** The Task-6 file must not re-pin oracles owned by `test_k_resume_determinism.py`, `test_k_multisource_falsify.py`, `test_k_cli_falsify.py`, `test_storage.py`, `test_search.py`, `test_source_lifecycle.py` or `test_multisource_operational_path.py`; the exact node ids are listed per row and in `answers.F`.

---

## 3. Two NEW defects this lane found (not in the K defect register)

**BLOCK-1 (MAJOR) — a silent short vector append permanently wedges the generation.**
PROBE5/PROBE7: intercepting `pathlib.Path.open` on `generation.vectors` and writing only half the payload **with no exception** yields `index_one_source` → disposition `INDEXED`, error `None`, while SQLite authority says `(rows=2, bytes=6144)` and the file is 3072 bytes. After that **both** paths refuse forever: `search.py:549–553` and `storage.py:378–382` raise `VECTOR_FILE_SHORTER_THAN_COMMITTED:3072<6144`, and the only repair branch (`storage.py:383–387`) removes *excess* bytes — nothing can extend a short file. Root cause: `storage.py:449–457` commits `committed_bytes + len(payload)` without ever verifying the achieved file size.

**BLOCK-2 (MAJOR) — a post-commit manifest-mirror failure is reported `FAILED` while its rows are durably `COMPLETE`.**
PROBE3: with `storage._write_manifest_mirror_from_paths` raising after the commit, `index_one_source` returns `FAILED / OSError:TEST_MANIFEST_MIRROR_FAILURE` while `(2, 6144)` rows are committed and `source_objects = (COMPLETE, 1, 0, 2)`. K repaired exactly this asymmetry for thumbnails (`indexer.py:226–232`, DELTA-K-5) but not for the mirror (`storage.py:513` → broad handler `indexer.py:234–238`). The state is repairable (PROBE2), so it is the *disposition* that lies.

Both are reproducible through public seams. They need a Root-L product decision; BLOCK-1 in particular converts a silent success into a permanent wedge, so "detect before committing counts" looks like the minimal correct repair.

---

## 4. Sequencing constraints for whoever writes the test file

1. **Do not write `tests/gate2/integration/test_fault_recovery.py` yet.** `tests/gate2/` does not exist at the L base; `rootc_fixtures.py`, `conftest.py`, `rootc_observe.py`, `contracts.py`, `measurement.py` all arrive with F15-SALVAGE T1/T3/T5, and the DAG makes T6 depend on them plus K-DEF4.
2. **Watch the observer's availability filter.** The salvaged F observer (`git show 063de407:src/gate2/rootc_observe.py`, `_AVAILABILITY_REASONS`) turns `MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE`, `VECTOR_FILE_SHORTER_THAN_COMMITTED` and `COMMITTED_BYTES_NOT_ROW_ALIGNED` into `not_observed` **entries instead of exceptions**. Query-path fault nodes must call `search.query_generation` / `open_generation_for_query` directly and assert `pytest.raises`, or deliberately assert the `not_observed` label — mixing the two silently converts a fail-closed refusal into an "unavailable" observation.
3. **Fixture drift when T5 is salvaged:** `rootc_fixtures.install_media_seams`'s inner `sample(path, _stream: StreamInfo, staging)` no longer matches `media.sample_one_pass(video, every_seconds: float, staging_dir)` (`media.py:120–122`, called `indexer.py:177`). It survives only because the fake ignores that argument; fix the annotation/semantics before any node asserts the declared sampling interval. `probe`/`thumbnail` fakes and the `StreamInfo`/`SampledFrame` field order are still correct.
4. **Lock node vs K DEF-4.** Write it for post-K-DEF4 semantics; until K-DEF4 lands, the "refused writer created no generation state" leg must carry the identical `xfail(strict=True)` reason as `test_k_resume_determinism.py:527`.
5. **Read-path change to remember:** `open_generation_for_query` gained `generation_state` re-validation (`search.py:526–539`), which the historical reader did not have — a tampered `generation_state` now raises `GENERATION_MISMATCH` on the read path.
6. **Labelling rule for every fault record:** `injection_confirmed is True` for real injections; `constructed-state` for pre-built on-disk states; `NOT_OBSERVED` (+ reason) whenever the injection point cannot be proven — `NOT_OBSERVED` is an availability condition, never an evidence class and never a zero.
