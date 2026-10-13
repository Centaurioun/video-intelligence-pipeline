"""Local bare-Git ref store for the journal's expected-content-head API.

Each publication writes one commit containing the complete canonical journal
snapshot, then conditionally moves one ref with ``git update-ref``. The public
head remains SHA256(content); the private CAS expectation is the Git commit OID
observed by this store's preceding ``read`` call. Because the existing journal
API passes only the content hash to ``publish``, callers cannot bind their read
to a commit OID across a ref ABA/reset. This implementation does not claim to
close that API limitation.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess

from .journal import RefSnapshot


_HEX = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_JOURNAL_PATH = "journal.jsonl"


class GitRefStoreError(RuntimeError):
    """The repository or Git operation violated the local ref-store contract."""


class GitRefStore:
    """Publish complete journal snapshots through an atomic expected-OID ref CAS."""

    supports_atomic_expected_head = True

    def __init__(self, repository: str | Path):
        path = Path(repository).expanduser().resolve()
        if not path.is_dir():
            raise ValueError("repository must be an existing local bare Git directory")
        self._repository = path
        if self._git("rev-parse", "--is-bare-repository").decode().strip() != "true":
            raise ValueError("repository must be bare")
        self._oid_length = 64 if self._git("rev-parse", "--show-object-format").decode().strip() == "sha256" else 40
        self._observed: dict[str, tuple[str | None, str | None]] = {}

    def _git(self, *args: str, input: bytes | None = None, check: bool = True) -> bytes:
        result = subprocess.run(
            ["git", "-C", str(self._repository), *args],
            input=input,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if check and result.returncode != 0:
            message = result.stderr.decode("utf-8", errors="replace").strip()
            raise GitRefStoreError(f"git {' '.join(args[:2])} failed: {message}")
        if not check and result.returncode not in (0, 1):
            message = result.stderr.decode("utf-8", errors="replace").strip()
            raise GitRefStoreError(f"git {' '.join(args[:2])} failed: {message}")
        return result.stdout

    def _validate_ref(self, ref: str) -> None:
        if not isinstance(ref, str) or not ref.startswith("refs/"):
            raise ValueError("ref must be a fully qualified refs/... name")
        self._git("check-ref-format", ref)

    def _read_oid(self, ref: str) -> str | None:
        exists = subprocess.run(
            ["git", "-C", str(self._repository), "show-ref", "--exists", ref],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if exists.returncode == 2:
            return None
        if exists.returncode != 0:
            message = exists.stderr.decode("utf-8", errors="replace").strip()
            raise GitRefStoreError(f"git show-ref --exists failed: {message}")
        oid = self._git("rev-parse", "--verify", f"{ref}^{{commit}}").decode("ascii").strip()
        if _HEX.fullmatch(oid) is None:
            raise GitRefStoreError("ref resolved to an invalid object ID")
        commit_type = self._git("cat-file", "-t", oid).decode("ascii").strip()
        if commit_type != "commit":
            raise GitRefStoreError("journal ref must point to a commit")
        return oid

    def read(self, ref: str) -> RefSnapshot:
        self._validate_ref(ref)
        oid = self._read_oid(ref)
        if oid is None:
            snapshot = RefSnapshot(head=None, content=b"")
            self._observed[ref] = (None, None)
            return snapshot
        content = self._git("show", f"{oid}:{_JOURNAL_PATH}")
        head = hashlib.sha256(content).hexdigest()
        self._observed[ref] = (head, oid)
        return RefSnapshot(head=head, content=content)

    def _write_commit(self, content: bytes, parent: str | None) -> str:
        blob = self._git("hash-object", "-w", "--stdin", input=content).decode("ascii").strip()
        tree = self._git(
            "mktree",
            input=f"100644 blob {blob}\t{_JOURNAL_PATH}\n".encode("ascii"),
        ).decode("ascii").strip()
        args = ["commit-tree", tree]
        if parent is not None:
            args.extend(("-p", parent))
        args.extend(("-m", "VIP V2 journal and lease state transition"))
        oid = self._git(*args).decode("ascii").strip()
        if _HEX.fullmatch(oid) is None:
            raise GitRefStoreError("commit-tree returned an invalid object ID")
        return oid

    def publish(
        self,
        ref: str,
        *,
        expected_head: str | None,
        new_head: str,
        content: bytes,
    ) -> bool:
        self._validate_ref(ref)
        observed = self._observed.get(ref)
        if observed is None or observed[0] != expected_head:
            return False
        if not isinstance(content, bytes) or hashlib.sha256(content).hexdigest() != new_head:
            return False

        old_oid = observed[1]
        commit_oid = self._write_commit(content, old_oid)
        zero_oid = "0" * self._oid_length
        old_value = old_oid if old_oid is not None else zero_oid
        try:
            self._git("update-ref", ref, commit_oid, old_value)
        except GitRefStoreError:
            # A concurrent writer may have won. No retry or compensating
            # rollback is attempted; unreachable objects are harmless.
            if self._read_oid(ref) != old_oid:
                return False
            raise
        self._observed[ref] = (new_head, commit_oid)
        return True
