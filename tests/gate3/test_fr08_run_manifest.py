"""FR-08 RED — run-manifest identity, load-bearing digest inventory, atomic persistence,
durable evidence staging.

Authority (verbatim, `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:96-100`):

    ### FR-08 — Run-manifest identity, digest inventory, persistence/staging
    **Severity:** MAJOR
    **Required result:** unique attempt identity, separate idempotency, complete load-bearing
    digest inventory, atomic persistence and durable evidence staging.
    **Acceptance:** repeated runs have distinct attempts; any load-bearing mutation changes/fails
    inventory; fresh process recomputes persisted manifest and resolves artifacts.

Authority (verbatim, contract §5 adoption matrix, DIRECT rows):

    | atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
    | durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |

`R-02.e` names the DIRECT-adopted primitives as `persist_run_manifest` and
`durable_artifact_paths`; `docs/.../lanes/L11-candidate-b-extraction.md` §5 supplies their
verbatim bodies. This module therefore asserts those adopted names as the intended interface.

Observed pre-fix defects at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:
  * `src/gate3/runmanifest.py:4` takes `attempt_id`/`idempotency_key` as caller constants and
    generates nothing, so two runs are byte-identical;
  * `src/gate3/runmanifest.py:5` copies `output_artifact_digests` verbatim and never recomputes;
  * `src/gate3/runmanifest.py:7` persists with a plain truncating `write_text` on the final path;
  * `scripts/run-gate3-suite.sh:33` globs `src/gate3`/`tests/gate3`/`schemas/gate3` top-level
    only, so `scripts/**` and `tests/gate3/fixtures/**` are unhashed;
  * no atomic-persistence primitive, no durable staging resolver and no runner consumption of a
    staging set exist anywhere in `src/gate3` or `scripts/`.

INTERFACE_ASSUMED (recorded for GREEN; see lane memo §9):
  1. `build_run_manifest(attempt_id=None, ...)` generates a unique per-execution attempt
     identity; a caller-supplied string is honoured verbatim.  `idempotency_key` stays
     caller-supplied and stable across attempts of the same logical run.
  2. `build_run_manifest(...)` always carries a *complete* load-bearing digest inventory derived
     from its declared load-bearing surface (code/tests/schemas/scripts/fixture metadata)
     resolved relative to the process working directory (the repository root); a partial or empty
     caller-declared `output_artifact_digests` is completed, and any caller-supplied digest for a
     real file is recompute-verified.  Entries are `"<posix-relpath>:<sha256-hex>"`.
  3. `gate3.runmanifest.persist_run_manifest(manifest, path) -> str` (DIRECT, Candidate B):
     atomic temp-file + fsync + `os.replace`; returns the sha256 of the persisted bytes.
  4. `gate3.runmanifest.durable_artifact_paths(run_manifest_path, evidence_paths) -> list[str]`
     (DIRECT, Candidate B): explicit, deduplicated staging set with the run manifest first; the
     authoritative runner must consume it.
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from unittest import mock

from gate3 import runmanifest
from gate3.runmanifest import build_run_manifest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The declared load-bearing surface FR-08 must inventory recursively.  Mirrors the reconciliation
#: remedy "digest all load-bearing code/tests/schemas/scripts/fixture metadata/config" plus the
#: surfaces observed unhashed by L06 (`scripts/**`, `tests/gate3/fixtures/**`).
SYNTHETIC_LOAD_BEARING_FILES = (
    "src/gate3/runmanifest.py",
    "src/gate3/nested/deep_module.py",
    "tests/gate3/test_synthetic.py",
    "tests/gate3/fixtures/catalog.json",
    "schemas/gate3/run_manifest.json",
    "scripts/run-gate3-suite.sh",
    "scripts/make-gate3-receipt.py",
)

RECEIPT_EVIDENCE_NAMES = (
    "lease-evidence.json",
    "verification-report.json",
    "container-measurement.json",
    "discriminating-vfr-report.json",
    "receipt.json",
)

_PERSIST_MISSING = (
    "FR-08 / contract §5 DIRECT row 'atomic run-manifest persistence | DIRECT | add "
    "digest-recompute coverage' requires gate3.runmanifest.persist_run_manifest "
    "(Candidate-B DIRECT primitive, see L11 §5 D1); no equivalent atomic persistence "
    "primitive is present at the base SHA"
)
_STAGING_MISSING = (
    "FR-08 / contract §5 DIRECT row 'durable-artifact-path helper | DIRECT | evidence only after "
    "authoritative runner consumes it' requires gate3.runmanifest.durable_artifact_paths "
    "(Candidate-B DIRECT primitive, see L11 §5 D2); no equivalent staging resolver is present at "
    "the base SHA"
)


def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _kwargs(**overrides):
    """Minimal honest FR-08 manifest arguments; no filesystem access is required by default."""
    kwargs = dict(
        run_id="run-fr08",
        attempt_id=None,
        idempotency_key="logical-fr08-run",
        input_revision_refs=[],
        policy_decision_refs=[],
        profile_config_digests=[],
        tool_runtime_observations={"python": sys.version.split()[0], "platform": sys.platform},
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref="docs/gate3/evidence/lease-evidence.json",
    )
    kwargs.update(overrides)
    return kwargs


def _inventory_map(manifest):
    """Parse `output_artifact_digests` into {relative path: digest}."""
    out = {}
    for entry in manifest.get("output_artifact_digests", []):
        if not isinstance(entry, str) or ":" not in entry:
            continue
        rel, digest = entry.rsplit(":", 1)
        out[rel] = digest
    return out


@contextmanager
def _cwd(path):
    previous = os.getcwd()
    os.chdir(str(path))
    try:
        yield
    finally:
        os.chdir(previous)


def _make_synthetic_repo(root):
    for rel in SYNTHETIC_LOAD_BEARING_FILES:
        p = pathlib.Path(root, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("synthetic load-bearing bytes for %s\n" % rel)


def _digest_of(rel, root):
    return _sha(pathlib.Path(root, rel))


class TIdentity(unittest.TestCase):
    """FR-08 acceptance: 'repeated runs have distinct attempts' + 'separate idempotency'."""

    def test_repeated_runs_have_distinct_attempts_with_stable_idempotency(self):
        common = dict(run_id="run-fr08", idempotency_key="logical-fr08-run")
        first = build_run_manifest(**_kwargs(**common))
        second = build_run_manifest(**_kwargs(**common))
        self.assertIsNotNone(
            first["attempt_id"],
            "FR-08: build_run_manifest produced no attempt identity; unique attempt identity "
            "per execution is required and a caller-supplied None must be generated",
        )
        self.assertNotEqual(
            first["attempt_id"],
            second["attempt_id"],
            "FR-08 acceptance 'repeated runs have distinct attempts': two successive runs share "
            "attempt_id %r; attempt identity is neither generated nor per-execution"
            % (first["attempt_id"],),
        )
        self.assertEqual(
            first["idempotency_key"],
            "logical-fr08-run",
            "FR-08: a genuine retry must remain recognisable as the same logical run, so the "
            "caller-supplied idempotency_key must survive verbatim",
        )
        self.assertEqual(second["idempotency_key"], "logical-fr08-run")
        self.assertEqual(first["run_id"], second["run_id"])

    def test_attempt_and_idempotency_identities_are_independently_settable_and_observable(self):
        explicit = build_run_manifest(
            **_kwargs(attempt_id="attempt-explicit-01", idempotency_key="logical-key-01")
        )
        self.assertEqual(explicit["attempt_id"], "attempt-explicit-01")
        self.assertEqual(explicit["idempotency_key"], "logical-key-01")
        self.assertNotEqual(
            explicit["attempt_id"],
            explicit["idempotency_key"],
            "FR-08: attempt identity and idempotency identity must be separate observable fields, "
            "not aliases of one constant",
        )

        same_attempt_other_key = build_run_manifest(
            **_kwargs(attempt_id="attempt-explicit-01", idempotency_key="logical-key-02")
        )
        self.assertEqual(
            same_attempt_other_key["attempt_id"],
            "attempt-explicit-01",
            "FR-08: attempt identity must be independently settable",
        )
        self.assertEqual(
            same_attempt_other_key["idempotency_key"],
            "logical-key-02",
            "FR-08: idempotency identity must be independently settable of attempt identity",
        )

        auto_first = build_run_manifest(**_kwargs(idempotency_key="logical-key-01"))
        auto_second = build_run_manifest(**_kwargs(idempotency_key="logical-key-01"))
        self.assertNotIn(
            auto_first["attempt_id"],
            (None, ""),
            "FR-08: an omitted attempt identity must be generated, not left empty",
        )
        self.assertNotEqual(
            auto_first["attempt_id"],
            auto_first["idempotency_key"],
            "FR-08: generated attempt identity must not equal the idempotency key; the two "
            "identities are separate",
        )
        self.assertNotEqual(
            auto_first["attempt_id"],
            auto_second["attempt_id"],
            "FR-08: the same idempotency key retried in a new execution must still yield a "
            "distinct attempt identity",
        )

    def test_repeated_runs_persist_distinct_manifest_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_a = pathlib.Path(tmp, "attempt-a")
            out_b = pathlib.Path(tmp, "attempt-b")
            build_run_manifest(out_dir=str(out_a), **_kwargs(idempotency_key="logical-fr08-run"))
            build_run_manifest(out_dir=str(out_b), **_kwargs(idempotency_key="logical-fr08-run"))
            bytes_a = (out_a / "run-manifest.json").read_bytes()
            bytes_b = (out_b / "run-manifest.json").read_bytes()
        self.assertNotEqual(
            bytes_a,
            bytes_b,
            "FR-08 acceptance 'repeated runs have distinct attempts': two runs sharing an "
            "idempotency key produced byte-identical persisted manifests, so attempt identity is "
            "not carried into durable evidence",
        )
        self.assertEqual(
            json.loads(bytes_a.decode())["idempotency_key"],
            json.loads(bytes_b.decode())["idempotency_key"],
            "FR-08: the byte difference must not come from the stable logical idempotency key",
        )


class TDigestInventory(unittest.TestCase):
    """FR-08 acceptance: complete load-bearing digest inventory; mutations change/fail it."""

    def test_inventory_covers_nested_and_script_surfaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            _make_synthetic_repo(tmp)
            with _cwd(tmp):
                manifest = build_run_manifest(**_kwargs(output_artifact_digests=[]))
            entries = _inventory_map(manifest)
            missing = sorted(rel for rel in SYNTHETIC_LOAD_BEARING_FILES if rel not in entries)
        self.assertEqual(
            missing,
            [],
            "FR-08 required result 'complete load-bearing digest inventory': the manifest "
            "inventory omits %r; nested subdirectories, scripts/ and tests/gate3/fixtures/ must "
            "be covered recursively (the base runner globs only top-level src/gate3, tests/gate3, "
            "schemas/gate3)" % (missing,),
        )
        for rel in SYNTHETIC_LOAD_BEARING_FILES:
            path = pathlib.Path(tmp, rel)
            digest = entries[rel]
            if path.is_file():
                self.assertEqual(
                    digest,
                    _sha(path),
                    "FR-08: inventory digest for %s is not the sha256 of its bytes" % rel,
                )

    def test_repository_inventory_covers_runner_receipt_and_nested_fixture(self):
        required = (
            "scripts/run-gate3-suite.sh",
            "scripts/make-gate3-receipt.py",
            "tests/gate3/fixtures/catalog.json",
            "src/gate3/runmanifest.py",
            "schemas/gate3/run_manifest.json",
        )
        with _cwd(REPO_ROOT):
            manifest = build_run_manifest(**_kwargs(output_artifact_digests=[]))
        entries = _inventory_map(manifest)
        missing = sorted(rel for rel in required if rel not in entries)
        self.assertEqual(
            missing,
            [],
            "FR-08 required result 'complete load-bearing digest inventory': the real repository "
            "inventory omits %r; the runner and receipt scripts and the fixture catalog are "
            "load-bearing and must be hashed" % (missing,),
        )
        for rel in required:
            self.assertEqual(entries[rel], _sha(REPO_ROOT / rel))

    def test_load_bearing_byte_mutation_changes_inventory(self):
        target_rel = "tests/gate3/fixtures/catalog.json"
        script_rel = "scripts/run-gate3-suite.sh"
        with tempfile.TemporaryDirectory() as tmp:
            _make_synthetic_repo(tmp)
            with _cwd(tmp):
                before = _inventory_map(build_run_manifest(**_kwargs()))
                pathlib.Path(target_rel).write_text('{"fixtures": ["mutated"], "v": 2}\n')
                pathlib.Path(script_rel).write_text("#!/usr/bin/env bash\necho mutated\n")
                after = _inventory_map(build_run_manifest(**_kwargs()))
        self.assertNotEqual(
            before,
            after,
            "FR-08 acceptance 'any load-bearing mutation changes/fails inventory': mutating a "
            "nested fixture and the runner script left the inventory unchanged (%r)" % (before,),
        )
        self.assertNotEqual(
            before.get(target_rel),
            after.get(target_rel),
            "FR-08: mutation of %s did not change its inventory digest" % target_rel,
        )
        self.assertNotEqual(
            before.get(script_rel),
            after.get(script_rel),
            "FR-08: mutation of %s did not change its inventory digest" % script_rel,
        )

    def test_forged_digest_for_a_real_file_is_recomputed_or_rejected(self):
        rel = "src/gate3/runmanifest.py"
        with tempfile.TemporaryDirectory() as tmp:
            _make_synthetic_repo(tmp)
            actual = _digest_of(rel, tmp)
            forged = "%s:%s" % (rel, "0" * 64)
            self.assertNotEqual(forged, "%s:%s" % (rel, actual))
            with _cwd(tmp):
                try:
                    manifest = build_run_manifest(
                        **_kwargs(output_artifact_digests=[forged])
                    )
                    entries = list(manifest["output_artifact_digests"])
                    failures = list(manifest["failures"])
                except Exception as exc:  # fail-closed is an acceptable detection
                    entries = []
                    failures = ["RAISED:%s" % type(exc).__name__]
        survived = forged in entries
        corrected = ("%s:%s" % (rel, actual)) in entries
        self.assertFalse(
            survived,
            "FR-08 acceptance 'any load-bearing mutation changes/fails inventory': a "
            "caller-forged digest for the real file %s was accepted verbatim; digests must be "
            "recomputed from named bytes (recompute-and-compare), not trusted from the caller"
            % rel,
        )
        self.assertTrue(
            corrected or failures,
            "FR-08: forged digest for %s was neither corrected to the real digest nor recorded "
            "as a failure" % rel,
        )

    def test_honest_digests_are_preserved_without_digest_failures(self):
        """Positive control: an honest build with complete real digests succeeds."""
        with tempfile.TemporaryDirectory() as tmp:
            _make_synthetic_repo(tmp)
            honest = sorted(
                "%s:%s" % (rel, _digest_of(rel, tmp)) for rel in SYNTHETIC_LOAD_BEARING_FILES
            )
            with _cwd(tmp):
                manifest = build_run_manifest(**_kwargs(output_artifact_digests=honest))
            entries = _inventory_map(manifest)
            for rel in SYNTHETIC_LOAD_BEARING_FILES:
                self.assertEqual(entries.get(rel), _digest_of(rel, tmp))
            digest_failures = [
                f for f in manifest["failures"] if "DIGEST" in str(f).upper()
            ]
        self.assertEqual(digest_failures, [])


class TAtomicPersistence(unittest.TestCase):
    """FR-08 required result: atomic persistence; fresh process recomputes the manifest."""

    def test_torn_write_leaves_no_unparseable_manifest_at_final_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp, "evidence")
            out.mkdir(parents=True)
            target = out / "run-manifest.json"
            prior = {
                "run_id": "prior-run",
                "attempt_id": "prior-attempt",
                "idempotency_key": "prior-key",
            }
            target.write_text(json.dumps(prior, indent=2, sort_keys=True))

            def torn_write_text(self, data, *args, **kwargs):
                # Emulate an OS-level partial write against the destination path: the target is
                # truncated and only half the payload reaches disk before the crash.
                payload = data if isinstance(data, str) else str(data)
                with open(self, "w", encoding=kwargs.get("encoding") or "utf-8") as handle:
                    handle.write(payload[: max(1, len(payload) // 2)])
                    handle.flush()
                raise OSError("simulated crash during run-manifest persistence")

            crashed = False
            with mock.patch.object(pathlib.Path, "write_text", torn_write_text):
                try:
                    build_run_manifest(out_dir=str(out), **_kwargs())
                except OSError:
                    crashed = True

            if target.exists():
                raw = target.read_bytes()
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                except Exception as exc:
                    self.fail(
                        "FR-08 required result 'atomic persistence': an incomplete write left "
                        "unparseable manifest bytes at the final path %s (%s); raw head=%r. "
                        "Persistence must be atomic (temp + fsync + os.replace) so no partial "
                        "manifest is ever visible at the authoritative path"
                        % (target, type(exc).__name__, raw[:80])
                    )
                if crashed:
                    self.assertEqual(
                        parsed,
                        prior,
                        "FR-08: a failed persist must not damage the previously persisted "
                        "manifest at the final path",
                    )

    def test_persist_run_manifest_returns_digest_bound_to_persisted_bytes(self):
        persist = getattr(runmanifest, "persist_run_manifest", None)
        self.assertIsNotNone(persist, _PERSIST_MISSING)
        manifest = {
            "run_id": "run-fr08",
            "attempt_id": "attempt-fr08-01",
            "idempotency_key": "logical-fr08-run",
            "output_artifact_digests": [],
            "failures": [],
            "NOT_OBSERVED": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp, "docs/gate3/evidence/run-manifest.json")
            digest = persist(manifest, path)
            self.assertIsInstance(digest, str, "persist_run_manifest must return the digest")
            self.assertEqual(len(digest), 64, "persisted digest must be a sha256 hex digest")
            self.assertEqual(
                digest,
                _sha(path),
                "FR-08 / contract §5 'atomic run-manifest persistence ... add digest-recompute "
                "coverage': the returned digest must equal sha256 of the persisted bytes",
            )
            self.assertEqual(json.loads(path.read_text()), manifest)
            raw = bytearray(path.read_bytes())
            raw[10] = raw[10] ^ 0x01
            path.write_bytes(bytes(raw))
            self.assertNotEqual(
                _sha(path),
                digest,
                "FR-08: after mutating one persisted byte the recomputed digest must differ, "
                "proving the published digest is bound to the manifest bytes",
            )

    def test_fresh_process_recomputes_persisted_manifest(self):
        persist = getattr(runmanifest, "persist_run_manifest", None)
        self.assertIsNotNone(persist, _PERSIST_MISSING)
        manifest = {
            "run_id": "run-fr08",
            "attempt_id": "attempt-fr08-02",
            "idempotency_key": "logical-fr08-run",
            "output_artifact_digests": [],
            "failures": [],
            "NOT_OBSERVED": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp, "docs/gate3/evidence/run-manifest.json")
            digest = persist(manifest, path)
            code = (
                "import hashlib,json,pathlib,sys\n"
                "raw=pathlib.Path(sys.argv[1]).read_bytes()\n"
                "print(json.dumps({'digest':hashlib.sha256(raw).hexdigest(),"
                "'manifest':json.loads(raw.decode('utf-8'))},sort_keys=True))\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code, str(path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            observed = json.loads(proc.stdout)
        self.assertEqual(
            observed["digest"],
            digest,
            "FR-08 acceptance 'fresh process recomputes persisted manifest': the fresh process "
            "recomputed a different digest than the one published at persist time",
        )
        self.assertEqual(observed["manifest"], manifest)

    def test_honest_manifest_roundtrips_through_fresh_process(self):
        """Positive control: a live honest manifest round-trips through a fresh process."""
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp, "evidence")
            manifest = build_run_manifest(
                out_dir=str(out), **_kwargs(attempt_id="attempt-honest-01")
            )
            path = out / "run-manifest.json"
            self.assertTrue(path.is_file(), "build_run_manifest(out_dir=...) must persist")
            raw = path.read_bytes()
            code = (
                "import json,pathlib,sys\n"
                "print(json.dumps(json.loads(pathlib.Path(sys.argv[1]).read_text()),"
                "sort_keys=True))\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code, str(path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout), manifest)
            self.assertEqual(json.loads(raw.decode()), manifest)


class TDurableStaging(unittest.TestCase):
    """FR-08 required result: durable evidence staging resolvable by a fresh process."""

    def _staging_fixture(self, tmp):
        evidence = pathlib.Path(tmp, "docs/gate3/evidence")
        evidence.mkdir(parents=True, exist_ok=True)
        paths = []
        for name in RECEIPT_EVIDENCE_NAMES:
            p = evidence / name
            p.write_text(json.dumps({"artifact": name}))
            paths.append(p)
        manifest_path = pathlib.Path(tmp, "docs/gate3/run-manifest.json")
        manifest_path.write_text(
            json.dumps(
                {
                    "run_id": "run-fr08",
                    "attempt_id": "attempt-fr08-03",
                    "idempotency_key": "logical-fr08-run",
                    "resource_evidence_ref": str(evidence / "lease-evidence.json"),
                }
            )
        )
        return manifest_path, paths

    def test_staging_set_is_explicit_deduplicated_and_manifest_first(self):
        staging_fn = getattr(runmanifest, "durable_artifact_paths", None)
        self.assertIsNotNone(staging_fn, _STAGING_MISSING)
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path, paths = self._staging_fixture(tmp)
            evidence_strings = [str(p) for p in paths]
            staging = staging_fn(
                manifest_path,
                evidence_strings + [evidence_strings[1], str(manifest_path)],
            )
            self.assertEqual(
                str(manifest_path),
                staging[0],
                "FR-08 required result 'durable evidence staging': the run manifest is "
                "load-bearing and must be first in the staging set",
            )
            self.assertEqual(
                len(staging),
                len(set(staging)),
                "FR-08: the staging set must be deduplicated; observed %r" % (staging,),
            )
            for path in evidence_strings:
                self.assertIn(path, staging, "FR-08: staging set omits %s" % path)
            for path in staging:
                self.assertTrue(
                    pathlib.Path(path).is_file(),
                    "FR-08: staged evidence path %s does not resolve to a file" % path,
                )

    def test_fresh_process_resolves_every_staged_evidence_path(self):
        staging_fn = getattr(runmanifest, "durable_artifact_paths", None)
        self.assertIsNotNone(staging_fn, _STAGING_MISSING)
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path, paths = self._staging_fixture(tmp)
            staging = staging_fn(manifest_path, [str(p) for p in paths])
            code = (
                "import json,pathlib,sys\n"
                "manifest=json.loads(pathlib.Path(sys.argv[1]).read_text())\n"
                "print(json.dumps({"
                "'resource_evidence_ref':"
                "pathlib.Path(manifest['resource_evidence_ref']).is_file(),"
                "'staged':[pathlib.Path(p).is_file() for p in sys.argv[2:]]}))\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code, str(manifest_path)] + [str(p) for p in staging],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            observed = json.loads(proc.stdout)
        self.assertTrue(
            observed["resource_evidence_ref"],
            "FR-08 acceptance 'fresh process ... resolves artifacts': resource_evidence_ref is "
            "unresolvable from a fresh process",
        )
        self.assertEqual(
            observed["staged"],
            [True] * len(staging),
            "FR-08 acceptance 'fresh process ... resolves artifacts': not every staged evidence "
            "path resolves (staging set was %r)" % (staging,),
        )

    def test_authoritative_runner_consumes_durable_staging_helper(self):
        """Contract §5 DIRECT constraint: 'evidence only after authoritative runner consumes it'."""
        text = (REPO_ROOT / "scripts/run-gate3-suite.sh").read_text()
        self.assertIn(
            "durable_artifact_paths",
            text,
            "FR-08 / contract §5 DIRECT constraint 'evidence only after authoritative runner "
            "consumes it': scripts/run-gate3-suite.sh does not consume durable_artifact_paths, so "
            "the staging helper produces no authority and the manifest's non-resource evidence "
            "paths remain unstaged",
        )
        for needle in (
            "verification-report.json",
            "container-measurement.json",
            "receipt.json",
        ):
            self.assertIn(
                needle,
                text,
                "FR-08 required result 'durable evidence staging': the authoritative runner does "
                "not stage %s for receipt consumption" % needle,
            )
        self.assertIn(
            "discriminating",
            text,
            "FR-08: the authoritative runner does not stage the discriminating report",
        )


if __name__ == "__main__":
    unittest.main()
