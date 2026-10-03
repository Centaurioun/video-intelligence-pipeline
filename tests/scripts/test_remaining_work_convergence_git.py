"""Tests for immutable candidate and evidence bindings."""

from __future__ import annotations

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path


def git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def init_repo(path: Path, object_format: str | None = None) -> None:
    args = ["init", "-q"]
    if object_format:
        args.append(f"--object-format={object_format}")
    subprocess.run(["git", *args, str(path)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    git(path, "config", "user.name", "Test User")
    git(path, "config", "user.email", "test@example.invalid")


def commit_file(repo: Path, name: str, value: bytes, message: str) -> str:
    file_path = repo / name
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(value)
    git(repo, "add", "--", name)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


class CandidateIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)
        init_repo(self.repo)
        self.commit = commit_file(self.repo, "candidate.txt", b"candidate v1\n", "candidate")
        self.tree = git(self.repo, "rev-parse", f"{self.commit}^{{tree}}")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def resolve(self, candidate_sha: str | None = None, tree_sha: str | None = None):
        from scripts.remaining_work_convergence_git import resolve_candidate_identity

        return resolve_candidate_identity(
            self.repo,
            {
                "task_id": "H3-A07",
                "candidate_sha": candidate_sha or self.commit,
                "tree_sha": tree_sha or self.tree,
            },
        )

    def test_exact_commit_and_tree_are_accepted(self) -> None:
        identity = self.resolve()
        self.assertEqual(identity.candidate_sha, self.commit)
        self.assertEqual(identity.tree_sha, self.tree)
        self.assertEqual(identity.task_id, "H3-A07")

    def test_nonexistent_commit_is_rejected(self) -> None:
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve("0" * len(self.commit))

    def test_blob_supplied_as_commit_is_rejected(self) -> None:
        blob = git(self.repo, "rev-parse", f"{self.commit}:candidate.txt")
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve(blob)

    def test_tag_object_supplied_as_commit_is_rejected(self) -> None:
        git(self.repo, "tag", "-a", "candidate-tag", "-m", "tag")
        tag_object = git(self.repo, "rev-parse", "refs/tags/candidate-tag")
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve(tag_object)

    def test_wrong_tree_is_rejected(self) -> None:
        other_commit = commit_file(self.repo, "other.txt", b"other\n", "other")
        other_tree = git(self.repo, "rev-parse", f"{other_commit}^{{tree}}")
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve(tree_sha=other_tree)

    def test_branch_only_identity_is_rejected(self) -> None:
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve("HEAD")

    def test_amended_commit_cannot_be_paired_with_old_claimed_tree(self) -> None:
        amended = commit_file(self.repo, "candidate.txt", b"candidate v2\n", "amended")
        self.assertNotEqual(amended, self.commit)
        with self.assertRaises((ValueError, RuntimeError)):
            self.resolve(candidate_sha=amended, tree_sha=self.tree)

    def test_full_40_hex_ids_are_used(self) -> None:
        self.assertEqual(len(self.commit), 40)
        self.assertEqual(self.resolve().candidate_sha, self.commit)

    def test_candidate_identity_ignores_replace_refs(self) -> None:
        replacement = commit_file(self.repo, "candidate.txt", b"replacement tree\n", "replacement")
        git(self.repo, "replace", self.commit, replacement)
        identity = self.resolve(candidate_sha=self.commit, tree_sha=self.tree)
        self.assertEqual(identity.candidate_sha, self.commit)
        self.assertEqual(identity.tree_sha, self.tree)

    def test_64_hex_object_ids_when_supported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            result = subprocess.run(
                ["git", "init", "-q", "--object-format=sha256", str(repo)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if result.returncode:
                self.skipTest("installed Git does not support SHA-256 repositories")
            git(repo, "config", "user.name", "Test User")
            git(repo, "config", "user.email", "test@example.invalid")
            commit = commit_file(repo, "candidate.txt", b"candidate\n", "candidate")
            tree = git(repo, "rev-parse", f"{commit}^{{tree}}")
            self.assertEqual(len(commit), 64)
            from scripts.remaining_work_convergence_git import resolve_candidate_identity

            identity = resolve_candidate_identity(
                repo,
                {"task_id": "H3-A07", "candidate_sha": commit, "tree_sha": tree},
            )
            self.assertEqual(identity.candidate_sha, commit)
            self.assertEqual(identity.tree_sha, tree)


class EvidenceBindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)
        init_repo(self.repo)
        commit_file(self.repo, "baseline.txt", b"baseline\n", "baseline")
        self.commit = commit_file(self.repo, "evidence/receipt.json", b'{"receipt":1}\n', "receipt")
        self.blob = git(self.repo, "rev-parse", f"{self.commit}:evidence/receipt.json")
        self.bytes = b'{"receipt":1}\n'

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def evidence_ref(self, **overrides):
        ref = {
            "locator": {
                "type": "git_blob",
                "path": "evidence/receipt.json",
                "blob_sha": self.blob,
            },
            "source_revision": self.commit,
            "sha256": hashlib.sha256(self.bytes).hexdigest(),
        }
        ref.update(overrides)
        return ref

    def verify(self, ref) -> None:
        from scripts.remaining_work_convergence_evidence import verify_evidence_ref

        verify_evidence_ref(self.repo, ref)

    def test_exact_committed_blob_path_object_and_digest_are_accepted(self) -> None:
        self.assertIsNone(self.verify(self.evidence_ref()))

    def test_absent_path_is_rejected(self) -> None:
        ref = self.evidence_ref()
        ref["locator"] = {**ref["locator"], "path": "missing.json"}
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_missing_blob_is_rejected_without_current_path_fallback(self) -> None:
        ref = self.evidence_ref()
        ref["locator"] = {**ref["locator"], "blob_sha": "0" * len(self.blob)}
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_wrong_source_revision_is_rejected(self) -> None:
        previous = git(self.repo, "rev-parse", "HEAD^")
        ref = self.evidence_ref()
        ref["source_revision"] = previous
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_stale_sha256_is_rejected(self) -> None:
        ref = self.evidence_ref(sha256="0" * 64)
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_mutable_current_path_only_reference_is_rejected(self) -> None:
        ref = {"path": "evidence/receipt.json", "sha256": hashlib.sha256(self.bytes).hexdigest()}
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_unsupported_locator_type_is_rejected(self) -> None:
        ref = self.evidence_ref()
        ref["locator"] = {**ref["locator"], "type": "branch_path"}
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_unavailable_bound_blob_does_not_fall_back_to_head_or_path(self) -> None:
        commit_file(self.repo, "evidence/receipt.json", b'{"receipt":2}\n', "replace current evidence")
        ref = self.evidence_ref()
        ref["locator"] = {**ref["locator"], "blob_sha": "f" * len(self.blob)}
        with self.assertRaises((ValueError, RuntimeError)):
            self.verify(ref)

    def test_evidence_resolution_ignores_commit_replace_refs(self) -> None:
        replacement = commit_file(
            self.repo, "evidence/receipt.json", b'{"receipt":"replacement"}\n', "replacement receipt"
        )
        git(self.repo, "replace", self.commit, replacement)
        self.assertIsNone(self.verify(self.evidence_ref()))


if __name__ == "__main__":
    unittest.main()
