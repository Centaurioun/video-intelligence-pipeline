#!/usr/bin/env python3
"""Probe matrix: identity and determinism of the Stage-B S7 Git anchor.

Read-only with respect to the repository. Every product `create_s7_anchor` call
runs against a throw-away repository created under the OS temp directory; the
real worktree Git state is never written. The script prints sanitized
`[MEASURED]` records to stdout (redirect to evidence/probe-raw/probe-run.log).

Run from the design worktree root:

    PYTHONPATH=.:src "$HOME/Repos/video-intelligence-pipeline/.venv-gate0/bin/python" \
        docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-script.py

The host-derived Git identity (name/email) is deliberately never printed: commit
objects created with host auto-detection are sanitized to
`<host-derived-name> <host-derived-email>` before any output. Filesystem paths under
 the host home directory are rendered with `$HOME` for the same reason.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gate0.feasibility import macos_stage_b_evidence_anchor as anchor_mod  # noqa: E402
from gate0.feasibility import macos_stage_b_evidence_git as git_mod  # noqa: E402
from gate0.feasibility import macos_stage_b_evidence_snapshot as snapshot_mod  # noqa: E402
from gate0.feasibility.macos_stage_b_evidence_constants import (  # noqa: E402
    EvidenceDagError,
    FrozenArtifact,
)

_ROOT_NAMES = (
    "worktree", "worktree_src", "python", "python_runtime", "model",
    "synthetic", "ffmpeg", "ffprobe", "output",
)
_DEFAULT_ROOTS = {f"roots.{name}": f"/synthetic/{name}" for name in _ROOT_NAMES}
_BASE_IDENT_ENV = {
    "GIT_AUTHOR_NAME": "probe-base", "GIT_AUTHOR_EMAIL": "probe-base@example.invalid",
    "GIT_COMMITTER_NAME": "probe-base", "GIT_COMMITTER_EMAIL": "probe-base@example.invalid",
}
_IDENT_LINE = re.compile(r"^(author|committer) .* <.*> (\d+) ([+-]\d{4})$", re.MULTILINE)
_GIT_VAR_IDENT = re.compile(r"^(?P<name>.*) <(?P<email>.*)> (?P<epoch>\d+) (?P<tz>[+-]\d{4})$")
_HEX40 = re.compile(r"[0-9a-f]{40}")
WORK = Path(tempfile.mkdtemp(prefix="g0-s7-anchor-probe-")).resolve()
_ORIGINAL_DISCOVER = git_mod._discover_repository_root_from_module_location


# ---------------------------------------------------------------- output / env
def out(tag: str, label: str, **fields) -> None:
    rendered = " ".join(f"{key}={value!r}" for key, value in fields.items())
    print(f"[{tag}] {label}: {rendered}", flush=True)


def section(title: str) -> None:
    print(f"\n=== {title} ===", flush=True)


def product_env() -> dict:
    """Exact env dict built by macos_stage_b_evidence_anchor._git_input."""
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(Path.home()),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "LC_ALL": "C",
    }


def run_git(root: Path, *args: str, env: dict | None = None, input_bytes: bytes | None = None):
    return subprocess.run(
        ("git", *args), cwd=root, env=product_env() if env is None else env,
        input=input_bytes, stdin=None if input_bytes is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )


def sanitize(text: str, host_ident: tuple[str, str] | None = None) -> str:
    """Replace every non-synthetic Git identity value before it reaches evidence.

    Only the probe's own synthetic ``*@example.invalid`` identities are allowed
    through verbatim; any host-derived identity line is replaced with
    placeholders, and the raw host name/email strings are additionally scrubbed
    from the remainder of the text when known.
    """
    def mask(match: re.Match) -> str:
        if host_ident is None and "@example.invalid" in match.group(0):
            return match.group(0)
        return (f"{match.group(1)} <host-derived-name> <host-derived-email> "
                f"{match.group(2)} {match.group(3)}")

    text = _IDENT_LINE.sub(mask, text)
    if host_ident is not None:
        for value in host_ident:
            if value:
                text = text.replace(value, "<host-derived>")
    return text


def display_path(path: Path) -> str:
    """Render a path with the host home directory folded to `$HOME`."""
    return str(path).replace(str(Path.home()), "$HOME")


# ------------------------------------------------------------------ repo setup
def make_repo(name: str, *, identity: tuple[str, str] | None = None,
              config: tuple[tuple[str, str], ...] = (), ordinal: int = 0) -> tuple[Path, str]:
    """Fresh temp repo, one base commit; returns (canonical_root, base_sha)."""
    root = (WORK / name).resolve()
    root.mkdir(parents=True, exist_ok=False)
    assert run_git(root, "init", "-q").returncode == 0
    if identity is not None:
        assert run_git(root, "config", "user.name", identity[0]).returncode == 0
        assert run_git(root, "config", "user.email", identity[1]).returncode == 0
    for key, value in config:
        assert run_git(root, "config", key, value).returncode == 0
    (root / "controller.json").write_bytes(b"{}")
    base_setup_env = {**product_env(), **_BASE_IDENT_ENV}
    assert run_git(root, "add", "controller.json", env=base_setup_env).returncode == 0
    commit = run_git(root, "commit", "-q", "-m", f"base {root.name} {ordinal}", env=base_setup_env)
    assert commit.returncode == 0, commit.stderr
    return root, rev_parse(root, "HEAD")


def rev_parse(root: Path, spec: str) -> str:
    result = run_git(root, "rev-parse", spec)
    assert result.returncode == 0, result.stderr
    return result.stdout.decode().strip()


def add_empty_commit(root: Path, message: str) -> str:
    env = {**product_env(), **_BASE_IDENT_ENV}
    result = run_git(root, "commit", "--allow-empty", "-q", "-m", message, env=env)
    assert result.returncode == 0, result.stderr
    return rev_parse(root, "HEAD")


def build_artifacts() -> tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact]:
    """Exact S1/S2/S3/S4 construction used by tests/gate0/unit/test_evidence_s8.py::_build_lineage."""
    s1data = json.dumps({"roots": _DEFAULT_ROOTS, "tool_dependency_roots": [],
                         "python_dependency_roots": []},
                        sort_keys=True, separators=(",", ":")).encode()
    s1 = FrozenArtifact("S1", "S1.json", s1data, hashlib.sha256(s1data).hexdigest(), len(s1data))
    s2 = snapshot_mod.render_s2_from_s1(s1)
    empty = b"{}"
    s3 = FrozenArtifact("S3", "S3.json", empty, hashlib.sha256(empty).hexdigest(), len(empty))
    s4 = FrozenArtifact("S4", "S4.json", empty, hashlib.sha256(empty).hexdigest(), len(empty))
    return (s1, s2, s3, s4)


def create(root: Path, base: str, artifacts):
    """Call the real product entry point with only root discovery redirected."""
    git_mod._discover_repository_root_from_module_location = lambda: root
    return anchor_mod.create_s7_anchor(base, artifacts)


def commit_facts(root: Path, sha: str, host_ident: tuple[str, str] | None = None) -> dict:
    raw = run_git(root, "cat-file", "-p", sha)
    assert raw.returncode == 0, raw.stderr
    body = raw.stdout.decode("utf-8", "replace")
    size = int(run_git(root, "cat-file", "-s", sha).stdout.decode().strip())
    clean = sanitize(body, host_ident)
    author = next((line for line in clean.splitlines() if line.startswith("author ")), "")
    committer = next((line for line in clean.splitlines() if line.startswith("committer ")), "")
    encoding = next((line for line in clean.splitlines() if line.startswith("encoding ")), "")
    raw_author = next((line for line in body.splitlines() if line.startswith("author ")), "")
    epoch = None
    match = re.match(r"^author .* (\d+) ([+-]\d{4})$", raw_author)
    if match:
        epoch = int(match.group(1))
    return {"sha": sha, "size": size, "body": clean, "author_line": author,
            "committer_line": committer, "encoding_header": encoding, "author_epoch": epoch,
            "raw_body": body}


def header_map(raw_body: str) -> dict[str, list[str]]:
    headers: dict[str, list[str]] = {}
    for line in raw_body.splitlines():
        if not line:
            break
        key, _, value = line.partition(" ")
        headers.setdefault(key, []).append(value)
    return headers


def differing_header_keys(first: str, second: str) -> list[str]:
    a, b = header_map(first), header_map(second)
    return sorted(key for key in set(a) | set(b) if a.get(key) != b.get(key))


def align_to_second_start() -> None:
    """Start a probe pair just after a second boundary so both calls share the epoch."""
    fraction = time.time() % 1.0
    if fraction > 0.08:
        time.sleep(1.0 - fraction + 0.02)


def same_second_pair(root: Path, base: str, artifacts, *, identity=None, prepare_b=None,
                     attempts: int = 3):
    """Create two anchors inside one wall-clock second (retry on boundary crossing)."""
    last = None
    for attempt in range(1, attempts + 1):
        align_to_second_start()
        if identity is not None:
            assert run_git(root, "config", "user.name", identity[0]).returncode == 0
            assert run_git(root, "config", "user.email", identity[1]).returncode == 0
        first = create(root, base, artifacts)
        facts_first = commit_facts(root, first.commit_sha)
        if prepare_b is not None:
            prepare_b()
        second = create(root, base, artifacts)
        facts_second = commit_facts(root, second.commit_sha)
        last = (attempt, first, facts_first, second, facts_second)
        if facts_first["author_epoch"] == facts_second["author_epoch"]:
            return last
    out("MEASURED", "same_second_pair.attempts_exhausted", attempts=attempts,
        reason="epoch boundary crossed on every attempt")
    return last


def print_anchor(label: str, root: Path, anchor, host_ident=None) -> dict:
    facts = commit_facts(root, anchor.commit_sha, host_ident)
    out("MEASURED", label, commit_sha=anchor.commit_sha, tree_sha=anchor.tree_sha,
        parent=anchor.parent_commit_sha, commit_size=facts["size"],
        author_line=facts["author_line"], committer_line=facts["committer_line"],
        author_epoch=facts["author_epoch"],
        encoding_header=facts["encoding_header"] or None)
    return facts


# ------------------------------------------------------------------- scenarios
def scenario_a(artifacts) -> None:
    section("a. repo-local identity set: success, identity-sensitive SHA, repeat determinism")
    root, base = make_repo("a", identity=("probe-a", "probe-a@example.invalid"))
    attempt, a1, f1, a2, f2 = same_second_pair(
        root, base, artifacts, identity=("probe-a", "probe-a@example.invalid"))
    print_anchor("a.anchor_a", root, a1)
    print_anchor("a.anchor_a_repeat", root, a2)
    out("MEASURED", "a.identical_identity_twice",
        same_second=f1["author_epoch"] == f2["author_epoch"], attempt=attempt,
        same_sha=a1.commit_sha == a2.commit_sha)
    _, a3, f3, b_anchor, fb = same_second_pair(
        root, base, artifacts, identity=("probe-a", "probe-a@example.invalid"),
        prepare_b=lambda: (run_git(root, "config", "user.name", "probe-b"),
                           run_git(root, "config", "user.email", "probe-b@example.invalid")))
    print_anchor("a.identity_a", root, a3)
    print_anchor("a.identity_b", root, b_anchor)
    out("MEASURED", "a.distinct_identities",
        same_second=f3["author_epoch"] == fb["author_epoch"],
        same_sha=a3.commit_sha == b_anchor.commit_sha,
        differing_header_keys=differing_header_keys(f3["raw_body"], fb["raw_body"]))


def scenario_b(artifacts) -> None:
    section("b. no repo-local identity: host auto-detection")
    root, base = make_repo("b")
    name_rc = run_git(root, "config", "--get", "user.name").returncode
    email_rc = run_git(root, "config", "--get", "user.email").returncode
    var = run_git(root, "var", "GIT_AUTHOR_IDENT")
    host_ident = None
    if var.returncode == 0:
        match = _GIT_VAR_IDENT.match(var.stdout.decode().strip())
        if match:
            host_ident = (match.group("name"), match.group("email"))
    out("MEASURED", "b.repo_local_identity_presence",
        user_name_config_rc=name_rc, user_email_config_rc=email_rc,
        host_auto_detect_rc=var.returncode,
        host_auto_detected=host_ident is not None)
    try:
        anchor = create(root, base, artifacts)
    except EvidenceDagError as exc:
        out("MEASURED", "b.create_s7_anchor_failed", code=exc.code, reason=exc.reason)
        return
    facts = print_anchor("b.anchor", root, anchor, host_ident)
    author_value = facts["author_line"].split(" ", 1)[-1]
    committer_value = facts["committer_line"].split(" ", 1)[-1]
    out("MEASURED", "b.ident_sanitized",
        author_and_committer_identical=author_value == committer_value,
        sanitized_name_present="<host-derived-name>" in author_value)
    out("MEASURED", "b.body_after_sanitize", body=facts["body"])


def scenario_c(artifacts) -> None:
    section("c. repo-local useConfigOnly=true without name/email (and supplementary empty-value config)")
    root, base = make_repo("c", config=(("user.useConfigOnly", "true"),))
    tree = rev_parse(root, f"{base}^{{tree}}")
    out("MEASURED", "c.precondition",
        user_name_config_rc=run_git(root, "config", "--get", "user.name").returncode,
        user_useConfigOnly=run_git(root, "config", "--get", "user.useConfigOnly").stdout.decode().strip())
    try:
        create(root, base, artifacts)
        out("MEASURED", "c.product_result", outcome="unexpected success")
    except EvidenceDagError as exc:
        out("MEASURED", "c.product_result", outcome="EvidenceDagError", code=str(exc.code),
            reason=exc.reason,
            stderr_present_in_product_error=("empty ident" in str(exc.reason)
                                             or "no email" in str(exc.reason)
                                             or "fatal" in str(exc.reason)))
    manual = run_git(root, "commit-tree", tree, "-p", base, "-m", "Gate-0 S7 evidence anchor")
    out("MEASURED", "c.manual_commit_tree_repro", rc=manual.returncode,
        stderr=sanitize(manual.stderr.decode("utf-8", "replace").strip()))

    root2, base2 = make_repo("c2", config=(("user.name", ""), ("user.email", "")))
    tree2 = rev_parse(root2, f"{base2}^{{tree}}")
    try:
        create(root2, base2, artifacts)
        out("MEASURED", "c2.product_result", outcome="unexpected success")
    except EvidenceDagError as exc:
        out("MEASURED", "c2.product_result", outcome="EvidenceDagError", code=str(exc.code),
            reason=exc.reason)
    manual2 = run_git(root2, "commit-tree", tree2, "-p", base2, "-m", "Gate-0 S7 evidence anchor")
    out("MEASURED", "c2.manual_commit_tree_repro", rc=manual2.returncode,
        stderr=sanitize(manual2.stderr.decode("utf-8", "replace").strip()))


def scenario_d(artifacts) -> None:
    section("d. identity A vs identity B: same parent/tree/message/artifacts")
    root, base = make_repo("d", identity=("probe-a", "probe-a@example.invalid"))
    _, a_anchor, fa, b_anchor, fb = same_second_pair(
        root, base, artifacts, identity=("probe-a", "probe-a@example.invalid"),
        prepare_b=lambda: (run_git(root, "config", "user.name", "probe-b"),
                           run_git(root, "config", "user.email", "probe-b@example.invalid")))
    print_anchor("d.identity_a", root, a_anchor)
    print_anchor("d.identity_b", root, b_anchor)
    out("MEASURED", "d.comparison",
        same_parent=a_anchor.parent_commit_sha == b_anchor.parent_commit_sha,
        same_tree=a_anchor.tree_sha == b_anchor.tree_sha,
        same_second=fa["author_epoch"] == fb["author_epoch"],
        anchor_sha_differs=a_anchor.commit_sha != b_anchor.commit_sha,
        differing_header_keys=differing_header_keys(fa["raw_body"], fb["raw_body"]))

    # Controlled supplement: manual commit-tree, fixed timestamps, identity is the only variable.
    fixed = "1792940400 +0000"
    controlled_env = {**product_env(), "GIT_AUTHOR_DATE": fixed, "GIT_COMMITTER_DATE": fixed}
    tree = rev_parse(root, f"{base}^{{tree}}")
    run_git(root, "config", "user.name", "probe-a")
    run_git(root, "config", "user.email", "probe-a@example.invalid")
    first = run_git(root, "commit-tree", tree, "-p", base, "-m", "Gate-0 S7 evidence anchor",
                    env=controlled_env)
    run_git(root, "config", "user.name", "probe-b")
    run_git(root, "config", "user.email", "probe-b@example.invalid")
    second = run_git(root, "commit-tree", tree, "-p", base, "-m", "Gate-0 S7 evidence anchor",
                     env=controlled_env)
    sha_a, sha_b = first.stdout.decode().strip(), second.stdout.decode().strip()
    body_a = run_git(root, "cat-file", "-p", sha_a).stdout.decode()
    body_b = run_git(root, "cat-file", "-p", sha_b).stdout.decode()
    out("MEASURED", "d.controlled_fixed_timestamps", sha_identity_a=sha_a,
        sha_identity_b=sha_b, sha_differs=sha_a != sha_b,
        differing_header_keys=differing_header_keys(body_a, body_b),
        same_second=True, interpretation="identity alone changes commit bytes and S7 sha",
        identity_a_line=sanitize(next(line for line in body_a.splitlines()
                                      if line.startswith("author "))),
        identity_b_line=sanitize(next(line for line in body_b.splitlines()
                                      if line.startswith("author "))))


def scenario_e(artifacts) -> None:
    section("e. same-second repeated creation and parent sensitivity")
    root, base = make_repo("e", identity=("probe-e", "probe-e@example.invalid"))
    align_to_second_start()
    start = time.monotonic()
    e1 = create(root, base, artifacts)
    elapsed_first = time.monotonic() - start
    start = time.monotonic()
    e2 = create(root, base, artifacts)
    elapsed_second = time.monotonic() - start
    f1, f2 = commit_facts(root, e1.commit_sha), commit_facts(root, e2.commit_sha)
    print_anchor("e.anchor_first", root, e1)
    print_anchor("e.anchor_second", root, e2)
    out("MEASURED", "e.repeat_same_parent_artifacts",
        same_second=f1["author_epoch"] == f2["author_epoch"],
        same_sha=e1.commit_sha == e2.commit_sha,
        elapsed_first_s=round(elapsed_first, 4), elapsed_second_s=round(elapsed_second, 4))
    base2 = add_empty_commit(root, "second base for different parent")
    e3 = create(root, base2, artifacts)
    print_anchor("e.anchor_different_parent", root, e3)
    out("MEASURED", "e.different_parent", parent=base2,
        sha_differs_from_first=e3.commit_sha != e1.commit_sha)

    # Controlled supplement: fixed timestamps make repeated commit-tree byte-identical.
    fixed_env = {**product_env(), "GIT_AUTHOR_DATE": "1792940400 +0000",
                 "GIT_COMMITTER_DATE": "1792940400 +0000"}
    controlled = [run_git(root, "commit-tree", e1.tree_sha, "-p", base, "-m",
                          "Gate-0 S7 evidence anchor", env=fixed_env).stdout.decode().strip()
                  for _ in range(2)]
    out("MEASURED", "e.controlled_fixed_timestamp_repeat",
        same_sha=controlled[0] == controlled[1], sha=controlled[0])


def scenario_f(artifacts) -> None:
    section("f. wall-clock sensitivity")
    root, base = make_repo("f", identity=("probe-f", "probe-f@example.invalid"))
    f1 = create(root, base, artifacts)
    facts1 = commit_facts(root, f1.commit_sha)
    time.sleep(1.2)
    f2 = create(root, base, artifacts)
    facts2 = commit_facts(root, f2.commit_sha)
    print_anchor("f.anchor_before_sleep", root, f1)
    print_anchor("f.anchor_after_sleep", root, f2)
    out("MEASURED", "f.wall_clock",
        epoch_delta=(facts2["author_epoch"] or 0) - (facts1["author_epoch"] or 0),
        same_sha=f1.commit_sha == f2.commit_sha,
        differing_header_keys=differing_header_keys(facts1["raw_body"], facts2["raw_body"]))


def scenario_g(artifacts) -> None:
    section("g. repo-local i18n.commitEncoding leakage")
    root, base = make_repo("g", identity=("probe-g", "probe-g@example.invalid"))
    default_anchor = create(root, base, artifacts)
    default_facts = commit_facts(root, default_anchor.commit_sha)
    out("MEASURED", "g.default_encoding",
        sha=default_anchor.commit_sha, size=default_facts["size"],
        encoding_header=default_facts["encoding_header"] or None)

    # Controlled same-second pair: encoding config is the only independent variable.
    pair = None
    for attempt in range(1, 4):
        assert run_git(root, "config", "i18n.commitEncoding", "ISO-8859-1").returncode == 0
        align_to_second_start()
        encoded_anchor = create(root, base, artifacts)
        encoded_facts = commit_facts(root, encoded_anchor.commit_sha)
        assert run_git(root, "config", "--unset", "i18n.commitEncoding").returncode == 0
        plain_anchor = create(root, base, artifacts)
        plain_facts = commit_facts(root, plain_anchor.commit_sha)
        pair = (attempt, encoded_facts, plain_facts)
        if encoded_facts["author_epoch"] == plain_facts["author_epoch"]:
            break
    attempt, encoded_facts, plain_facts = pair
    out("MEASURED", "g.encoded", sha=encoded_facts["sha"], size=encoded_facts["size"],
        encoding_header=encoded_facts["encoding_header"] or None)
    out("MEASURED", "g.plain_same_second", sha=plain_facts["sha"], size=plain_facts["size"],
        encoding_header=plain_facts["encoding_header"] or None)
    out("MEASURED", "g.controlled_encoding_vs_default",
        attempt=attempt, same_second=encoded_facts["author_epoch"] == plain_facts["author_epoch"],
        sha_differs=encoded_facts["sha"] != plain_facts["sha"],
        size_delta=encoded_facts["size"] - plain_facts["size"],
        encoded_has_encoding_header=bool(encoded_facts["encoding_header"]),
        plain_has_encoding_header=bool(plain_facts["encoding_header"]),
        differing_header_keys=differing_header_keys(plain_facts["raw_body"],
                                                    encoded_facts["raw_body"]))
    out("MEASURED", "g.encoding_effect_vs_default_object",
        sha_differs=encoded_facts["sha"] != default_facts["sha"],
        size_delta=encoded_facts["size"] - default_facts["size"],
        default_encoding_header=default_facts["encoding_header"] or None)


def scenario_h() -> None:
    section("h. repository grep: is any real S7/anchor commit SHA persisted?")
    terms = r"create_s7_anchor|S7AnchorCreateResult|s7_commit_sha|evaluation_commit"
    tracked = run_git(REPO_ROOT, "grep", "-n", "-E", terms, "--", ".")
    lines = [line for line in tracked.stdout.decode("utf-8", "replace").splitlines() if line]
    by_file: dict[str, int] = {}
    for line in lines:
        by_file[line.split(":", 1)[0]] = by_file.get(line.split(":", 1)[0], 0) + 1
    out("MEASURED", "h.term_hits", total=len(lines), files=len(by_file),
        by_file=dict(sorted(by_file.items())))
    evidence_hits = [line for line in lines if line.startswith("docs/agent-runs/")]
    out("MEASURED", "h.hits_in_agent_run_evidence", count=len(evidence_hits),
        samples=[line[:160] for line in evidence_hits[:5]])

    docs_tokens = sorted(set(_HEX40.findall(
        run_git(REPO_ROOT, "grep", "-h", "-o", "-E", "[0-9a-f]{40}", "--", "docs").stdout.decode())))
    test_tokens = sorted(set(_HEX40.findall(
        run_git(REPO_ROOT, "grep", "-h", "-o", "-E", "[0-9a-f]{40}", "--", "tests").stdout.decode())))
    out("MEASURED", "h.hex40_tokens", docs_unique=len(docs_tokens), tests_unique=len(test_tokens))

    def classify(tokens: list[str]) -> dict:
        if not tokens:
            return {"existing": 0, "missing": 0, "anchor_commits": 0}
        batch = subprocess.run(("git", "cat-file", "--batch-check=%(objectname) %(objecttype)"),
                               cwd=REPO_ROOT, env=product_env(), input=("\n".join(tokens) + "\n").encode(),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        existing, missing, commits = 0, 0, []
        for row in batch.stdout.decode().splitlines():
            parts = row.split()
            if len(parts) == 2 and parts[1] != "missing":
                existing += 1
                if parts[1] == "commit":
                    commits.append(parts[0])
            else:
                missing += 1
        anchor_count = 0
        if commits:
            content = subprocess.run(("git", "cat-file", "--batch"), cwd=REPO_ROOT,
                                     env=product_env(), input=("\n".join(commits) + "\n").encode(),
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
            anchor_count = content.stdout.count(b"Gate-0 S7 evidence anchor")
        return {"existing": existing, "missing": missing, "anchor_commits": anchor_count,
                "commit_tokens": len(commits)}

    out("MEASURED", "h.docs_token_classification", **classify(docs_tokens))
    out("MEASURED", "h.tests_token_classification", **classify(test_tokens))
    out("MEASURED", "h.tests_token_samples", samples=test_tokens[:6])

    anchor_lines = [line for line in run_git(
        REPO_ROOT, "grep", "-n", "-E", r"[0-9a-f]{40}", "--", "docs").stdout.decode(
            "utf-8", "replace").splitlines()
                    if re.search(r"(?i)s7|anchor|commit_sha|evaluation_commit", line)]
    out("MEASURED", "h.docs_hex40_lines_near_anchor_language", count=len(anchor_lines),
        samples=[line[:200] for line in anchor_lines[:8]])

    # Decisive scan: does any object in this worktree's object database carry the
    # product anchor message? Reachable or dangling, a real anchor commit would show up.
    listing = subprocess.run(
        ("git", "cat-file", "--batch-all-objects",
         "--batch-check=%(objectname) %(objecttype)"), cwd=REPO_ROOT, env=product_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    rows = listing.stdout.decode().splitlines()
    commits = [row.split()[0] for row in rows if row.endswith(" commit")]
    anchor_objects = 0
    for offset in range(0, len(commits), 1000):
        chunk = commits[offset:offset + 1000]
        content = subprocess.run(("git", "cat-file", "--batch"), cwd=REPO_ROOT,
                                 env=product_env(), input=("\n".join(chunk) + "\n").encode(),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        anchor_objects += content.stdout.count(b"Gate-0 S7 evidence anchor")
    out("MEASURED", "h.worktree_object_db_scan",
        total_objects=len(rows), commit_objects=len(commits),
        anchor_message_commits=anchor_objects,
        note="0 means no real S7 anchor commit object exists in the worktree object database")


def main() -> int:
    print("=== environment ===", flush=True)
    out("MEASURED", "env.worktree_root", path=display_path(REPO_ROOT))
    out("MEASURED", "env.python", version=sys.version.split()[0],
        implementation=sys.implementation.name)
    out("MEASURED", "env.git", version=run_git(REPO_ROOT, "--version").stdout.decode().strip())
    out("MEASURED", "env.platform", system=os.uname().sysname, release=os.uname().release,
        machine=os.uname().machine, note="hostname intentionally omitted")
    out("MEASURED", "env.temp_workdir", path=display_path(WORK))
    artifacts = build_artifacts()
    out("MEASURED", "artifacts", sha256_s1=artifacts[0].sha256, sha256_s2=artifacts[1].sha256,
        bytes_s1=artifacts[0].octets, bytes_s2=artifacts[1].octets)
    try:
        scenario_a(artifacts)
        scenario_b(artifacts)
        scenario_c(artifacts)
        scenario_d(artifacts)
        scenario_e(artifacts)
        scenario_f(artifacts)
        scenario_g(artifacts)
        scenario_h()
    finally:
        git_mod._discover_repository_root_from_module_location = _ORIGINAL_DISCOVER
        shutil.rmtree(WORK, ignore_errors=True)
    print("\n=== probe matrix complete ===", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
