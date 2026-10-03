"""Root H source-authorization tests.

Stdlib only. Runnable as ``pytest tests/scripts/test_...py`` or directly as
``python3 tests/scripts/test_verify_workspace_source_authorization.py``.

Every test builds a temporary Git repository carrying the LITERAL canonical
bootstrap/admin ref. No alternate authority-ref seam exists, so tests exercise
the same fixed trust-root name used operationally.

No test may invoke a real ``gh``. Every temp-repo script execution prepends the
deterministic ``gh`` shim to ``PATH``.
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

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPT_PATH = os.path.join(REPO_ROOT, "scripts", "verify-workspace.sh")

CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"
MANIFEST_REL = ".orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json"
AUTH_DIR = ".orchestration/portfolios/execution-portfolio-20260924-v1/authority"
BASE_RECORD_NAME = "source-presence-and-g-test-ownership-normalization-20260925-v1.json"
AMENDMENT_NAME = "root-g-test-path-scope-amendment-20260925-v1.json"

BASE_SCHEMA = "portfolio-authority-normalization.v1"
BASE_TYPE = "OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION"
STATUS_OK = "OWNER_AUTHORIZED"
AMEND_SCHEMA = "portfolio-authority-normalization-amendment.v1"
AMEND_TYPE = "OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT"

H_ROOT = "root-workspace-verifier-authorization"
H_BRANCH = "execution/execution-portfolio-20260924-v1/workspace-verifier-authorization"
G0_ROOT = "root-g0-rev18"
G0_BRANCH = "execution/execution-portfolio-20260924-v1/g0-rev18"
D_ROOT = "root-editorial-pipeline-generalization"
D_BRANCH = "execution/execution-portfolio-20260924-v1/editorial-pipeline"

PACKET_SCHEMA = "execution-root-task-packet.v1"
EXPANSION_SCHEMA = "portfolio-root-expansion-authorization.v1"
EXPANSION_TYPE = "OWNER_AUTHORIZED_ROOT_EXPANSION"
EXPANSION_PORTFOLIO = "execution-portfolio-20260924-v1"

ORDINAL4_AUTHORITY_REF = "HEAD"
ORDINAL4_RECORD_PATH = (
    f"{AUTH_DIR}/accepted-source-historical-presence-amendment-20261003-v1.json"
)
ORDINAL4_EXACT_PATHS = {
    "src/vip_fvs/semantic_index.py": "e81fd15ee243b59b02bace14131c9d6b39b66701",
    "src/gate0/feasibility/macos_stage_b_evidence_anchor.py": "5e479ab5b3ebfed33562284db246181f6d483810",
    "src/gate0/feasibility/macos_stage_b_evidence_authority.py": "6d1346d08cfd7c4ca48a8301b4c41d1b5049371f",
    "src/gate0/feasibility/macos_stage_b_evidence_boundary.py": "bbf0f5b95bf6c21bda7cbda6850c222b67d68f83",
    "src/gate0/feasibility/macos_stage_b_evidence_git.py": "e1a41cb56ba26d21c50addb77b675179c70a9b6a",
    "src/gate0/feasibility/macos_stage_b_evidence_projection.py": "d7b9334b191291db20b525e069dce55702ee041f",
    "src/gate0/feasibility/macos_stage_b_evidence_snapshot.py": "2c7c9925d9a7a61f964b15cca86ba20d084d8ae8",
}
ORDINAL4_SOURCE_HEAD = "032ff5a01ba16fe73b76fec5ddda4c461c71d22c"
H3_B04_CANDIDATE = "73959e08ce962d9d21d294b29a703afc69e54009"
H3_B04_DOMAIN_BLOB = "8f47a4de6592180ab0af3dc5cb4324eca1a5f60e"

SANDBOX: list[str] = []


# --------------------------------------------------------------------------
# low-level git helpers
# --------------------------------------------------------------------------
def run(repo, *args, env=None, input=None, check=True):
    p = subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True,
        env=env, input=input,
    )
    if check and p.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {p.stderr}")
    return p


def must(repo, *args, env=None, input=None):
    return run(repo, *args, env=env, input=input).stdout.strip()


def git_env(extra_index=None):
    env = dict(os.environ)
    if extra_index:
        env["GIT_INDEX_FILE"] = extra_index
    return env


def temp_index():
    fd, path = tempfile.mkstemp(prefix="rootsrc-idx-")
    os.close(fd)
    os.unlink(path)
    return path


def empty_tree(repo):
    return must(repo, "hash-object", "-w", "-t", "tree", "/dev/null")


def write_tree_from_files(repo, files):
    """Build a nested tree object from {relpath: content}.

    Uses a temporary index so neither the repository index nor the working tree
    is touched. Handles nested paths recursively.

    The returned tree IS the tree of `files` at that nesting level. When the
    caller passes the contents of `src`, the result is the `src` SUBTREE object
    itself, which is exactly what `frozen_baseline.subtree_tree_sha` must hold.
    """
    index = temp_index()
    env = git_env(index)
    try:
        run(repo, "read-tree", empty_tree(repo), env=env)
        for path, content in files.items():
            # -w is REQUIRED. `hash-object` without -w only computes a SHA and
            # never writes the object, so a later `cat-file -e <sha>` fails.
            blob = run(repo, "hash-object", "-w", "--stdin", input=content,
                       env=env).stdout.strip()
            run(repo, "update-index", "--add", "--cacheinfo",
                f"100644,{blob},{path}", env=env)
        return must(repo, "write-tree", env=env)
    finally:
        if os.path.exists(index):
            os.unlink(index)


def tree_listing(repo, tree):
    """Return (tree_relative_names, repo_relative_names) from REAL ls-tree.

    `tree` must be the `src` SUBTREE object. Tree-relative names are therefore
    already `src`-relative (e.g. `gate0/a.py`), and prepending exactly one
    `src/` yields the repo-relative form (e.g. `src/gate0/a.py`).
    """
    rel, repo_rel = [], []
    for line in must(repo, "ls-tree", "-r", tree).splitlines():
        meta, name = line.split("\t", 1)
        if meta.split()[0] != "100644":
            continue
        rel.append(name)
        repo_rel.append("src/" + name)
    assert not any(n.startswith("src/") for n in rel), (
        "frozen baseline subtree must be the src SUBTREE, not a parent tree "
        f"containing an src entry: {rel}"
    )
    assert not any(n.startswith("src/src/") for n in repo_rel), repo_rel
    return rel, repo_rel


def listing_digest(lines):
    return hashlib.sha256("".join(n + "\n" for n in lines).encode()).hexdigest()


def commit_isolated(repo, paths, message):
    """Commit only `paths` from a temporary index; HEAD and the worktree index
    are untouched. Returns the created commit SHA."""
    index = temp_index()
    env = git_env(index)
    try:
        run(repo, "read-tree", empty_tree(repo), env=env)
        run(repo, "add", "--", *paths, env=env)
        tree = must(repo, "write-tree", env=env)
    finally:
        if os.path.exists(index):
            os.unlink(index)
    cenv = git_env()
    cenv.update({
        "GIT_AUTHOR_NAME": "Root H Tests", "GIT_AUTHOR_EMAIL": "root-h@example.invalid",
        "GIT_COMMITTER_NAME": "Root H Tests", "GIT_COMMITTER_EMAIL": "root-h@example.invalid",
    })
    return run(repo, "commit-tree", tree, "-m", message, env=cenv).stdout.strip()


def json_text(obj):
    """THE single JSON serialization contract for this harness.

    `write_json_file` and `write_json_blob` must both serialize through this
    function so that a file's bytes and its blob bytes are identical for the
    same object.
    """
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def write_blob(repo, content):
    """Write a text blob and return its SHA. `content` must be `str`."""
    return run(repo, "hash-object", "-w", "--stdin", input=content).stdout.strip()


def write_json_file(repo, relpath, obj):
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(json_text(obj))


def write_json_blob(repo, obj):
    """Serialize `obj` with `json_text` and write it as a real Git blob.

    Accepts a JSON-compatible Python object, never a pre-serialized string, and
    always writes with `-w` so the object is genuinely present in the object
    database.
    """
    return write_blob(repo, json_text(obj))


def _tmp():
    d = tempfile.mkdtemp(prefix="rootsrc-")
    SANDBOX.append(d)
    return d


def make_repo():
    repo = _tmp()
    run(repo, "init", "-q", "-b", "main", ".")
    must(repo, "config", "user.email", "root-h@example.invalid")
    must(repo, "config", "user.name", "Root H Tests")
    run(repo, "commit", "-q", "--allow-empty", "-m", "base")
    return repo


def track(repo, relpath, content="x\n"):
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(content)
    run(repo, "add", "--", relpath)


def untracked(repo, relpath, content="x\n"):
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(content)


def install_script(repo):
    dest = os.path.join(repo, "scripts", "verify-workspace.sh")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(SCRIPT_PATH, dest)
    os.chmod(dest, 0o755)
    return dest


def fake_gh_dir(repo):
    d = os.path.join(repo, ".fakebin")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "gh")
    with open(p, "w") as fh:
        fh.write(
            "#!/usr/bin/env bash\n"
            "case \"$*\" in\n"
            "  *\"repo view\"*) printf '%s\\n' "
            "'{\"isPrivate\":true,\"visibility\":\"PRIVATE\","
            "\"defaultBranchRef\":{\"name\":\"main\"},\"url\":\"https://example.invalid/r\"}' ;;\n"
            "  *) exit 1 ;;\n"
            "esac\n"
        )
    os.chmod(p, 0o755)
    return d


def run_script(repo, *args):
    script = install_script(repo)
    env = git_env()
    env["PATH"] = fake_gh_dir(repo) + os.pathsep + env.get("PATH", "")
    p = subprocess.run(["bash", script, *args], capture_output=True, text=True,
                       cwd=repo, env=env)
    return p.returncode, p.stdout, p.stderr


def parse_report(stdout):
    out = {"paths": {}}
    for line in stdout.splitlines():
        if not line.startswith("SOURCE-AUTH "):
            continue
        body = line[len("SOURCE-AUTH "):]
        if body.startswith("path="):
            m = re.match(r'^path=(".*") class=([A-Z_]+)$', body)
            if m:
                out["paths"][json.loads(m.group(1))] = m.group(2)
            continue
        key, _, value = body.partition("=")
        out[key] = value
    return out


def classes(stdout):
    return parse_report(stdout)["paths"]


def report_path_lines(stdout):
    """Yield (raw_path_text, decoded_path, classification) for each path line.

    Uses an anchored, greedy-exactly-once split so a decoded filename can never
    be mistaken for the class field, and so any extra structure on the line is
    a hard failure rather than silently ignored.
    """
    out = []
    for line in stdout.splitlines():
        if not line.startswith("SOURCE-AUTH path="):
            continue
        body = line[len("SOURCE-AUTH "):]
        m = re.match(r'^path=(".*") class=([A-Z_]+)$', body)
        assert m, f"malformed source-auth path line: {line!r}"
        out.append((m.group(1), json.loads(m.group(1)), m.group(2)))
    return out


def post_baseline_source(source_id, observed, domains, *, pointer="/values"):
    """One post-baseline source entry with a self-consistent citation."""
    return {
        "source_id": source_id,
        "observed_src_paths_beyond_baseline": list(observed),
        "_domains": list(domains),
        "_pointer": pointer,
    }


def positive_root_slot(root_id, branch, domains, *, witness_blob=None,
                       owner_on=None, authorization_ref=None):
    """A root slot mirroring a REAL positive-authority shape.

    Two supported archetypes exist in current authority data:
      * task-packet witness: slot carries `gate0_authority`
        `owner_implementation_authorization_blob` that must also appear in the
        process authority index;
      * task-packet marker: packet carries `authorized_by_owner_on` plus a
        resolvable `authorization_ref`.
    """
    slot = {"root_id": root_id, "root_branch": branch}
    if witness_blob is not None:
        slot["gate0_authority"] = {
            "owner_implementation_authorization_blob": witness_blob,
        }
    packet = {
        "schema_version": "execution-root-task-packet.v1",
        "root_id": root_id,
        "root_branch": branch,
        "exclusive_write_paths_or_domains": list(domains),
    }
    if owner_on is not None:
        packet["authorized_by_owner_on"] = owner_on
    if authorization_ref is not None:
        packet["authorization_ref"] = authorization_ref
    return slot, packet


def build_authority(
    repo,
    *,
    baseline_files=None,
    sources=None,
    root_slots=None,
    task_packets=None,
    amendments=0,
    amend_ordinals=None,
    base_schema=BASE_SCHEMA,
    base_type=BASE_TYPE,
    base_status=STATUS_OK,
    amend_schema=AMEND_SCHEMA,
    amend_type=AMEND_TYPE,
    amend_status=STATUS_OK,
    digest_mismatch_base=False,
    digest_mismatch_amendment=False,
    manifest_link_mismatch=False,
    record_link_mismatch=False,
    manifest_amend_schema_mismatch=False,
    manifest_amend_schema_override=None,
    record_amend_schema_override=None,
    manifest_amend_type_mismatch=False,
    manifest_amend_record_id_mismatch=False,
    manifest_amend_ordinal_mismatch=False,
    manifest_amend_missing_ordinal=False,
    manifest_amend_ordinal_override_index=None,
    manifest_amend_missing_ordinal_index=None,
    pointer_mismatch=False,
    citation_path_changed=False,
    citation_path_removed=False,
    citation_blob_missing=False,
    source_missing_citation=False,
    membership_semantics="EXACT_PATH_MEMBERSHIP_IN_FROZEN_GIT_TREE",
    wildcard_future_grant=False,
    path_count_delta=0,
    tree_missing=False,
    digest_corrupt=False,
    create_ref=True,
    denial_roots=None,
    process_index_blob=None,
    current_authority_roots=None,
    extra_files=None,
):
    """Build a synthetic authority tree mirroring real supported shapes.

    Returns the manifest dict.

    `extra_files` is a {relpath: obj} mapping of additional authority
    documents to write and commit with the same commit (for example an owner
    expansion authorization record referenced by a task packet).
    `amend_ordinals` overrides the synthetic amendment ordinals so that
    duplicate and non-monotonic cases can be built.
    """
    baseline_files = baseline_files or {}
    sources = sources or []
    root_slots = list(root_slots or [])
    task_packets = dict(task_packets or {})
    extra_files = dict(extra_files or {})

    # --- authority files (written to disk; committed via a temp index) ------
    auth_paths = []
    for relpath, obj in extra_files.items():
        write_json_file(repo, relpath, obj)
        auth_paths.append(relpath)

    # H-P2-1: the frozen baseline field holds the `src` SUBTREE object, i.e.
    # the tree OF the src contents, never a parent tree containing an `src`
    # entry. `tree_listing` asserts this, so an `src/src/...` regression fails
    # the test run immediately.
    if tree_missing:
        tree = "0" * 40
        rel, repo_rel = [], []
    else:
        tree = write_tree_from_files(repo, baseline_files)
        rel, repo_rel = tree_listing(repo, tree)
    rel_dg = listing_digest(rel)
    repo_dg = listing_digest(repo_rel)
    if digest_corrupt:
        repo_dg = "0" * 64

    # process authority index (only when a task-packet-witness chain is used)
    index_path = f"{AUTH_DIR}/process-authority-refs.json"
    if process_index_blob is not None:
        write_json_file(repo, index_path, process_index_blob)
        auth_paths.append(index_path)

    # post-baseline sources
    source_entries = []
    for spec in sources:
        observed = list(spec["observed_src_paths_beyond_baseline"])
        domains = list(spec.get("_domains", []))
        if source_missing_citation:
            source_entries.append({
                "source_id": spec["source_id"],
                "observed_src_paths_beyond_baseline": observed,
            })
            continue
        domain_doc = {"values": domains if not pointer_mismatch else ["src/__mismatch__/"]}
        dom_path = f"{AUTH_DIR}/domain-{spec['source_id']}.json"

        # H-P3-2: `citation_blob_missing` simulates an EXACT OBJECT that is
        # absent. The provenance path still exists and commits normally; it is
        # not authority, so it must not rescue the missing blob.
        if citation_blob_missing:
            cited_blob = "f" * 40
            # check=False is REQUIRED: `run` raises on a non-zero git exit by
            # default, so an absent object must be probed with check=False.
            assert run(repo, "cat-file", "-e", cited_blob + "^{blob}",
                       check=False).returncode != 0, (
                "the missing-blob fixture must choose an object id that is absent"
            )
            write_json_file(repo, dom_path, domain_doc)
            auth_paths.append(dom_path)
        else:
            # H-P2-2: create the ORIGINAL document and freeze its blob SHA as
            # the citation identity. `write_json_blob` writes with -w, so the
            # object is genuinely present in the object database.
            cited_blob = write_json_blob(repo, domain_doc)
            write_json_file(repo, dom_path, domain_doc)
            auth_paths.append(dom_path)

            if citation_path_changed:
                # POSITIVE GUARD: the branch-relative path advances to DIFFERENT
                # content while the citation keeps the ORIGINAL blob.
                changed_doc = {"values": ["src/__changed__/"]}
                current_path_blob = write_json_blob(repo, changed_doc)
                write_json_file(repo, dom_path, changed_doc)
                assert current_path_blob != cited_blob, (
                    "path-change fixture must produce a different blob than the "
                    "cited blob, otherwise it does not exercise exact-blob identity"
                )
            if citation_path_removed:
                # POSITIVE GUARD: the provenance path disappears entirely while
                # the exact cited blob remains available. The path must also be
                # dropped from auth_paths or `commit_isolated` would fail on a
                # deleted path before the resolver ever runs.
                os.unlink(os.path.join(repo, dom_path))
                auth_paths = [p for p in auth_paths if p != dom_path]
                assert not os.path.exists(os.path.join(repo, dom_path))
                assert run(repo, "cat-file", "-e", cited_blob + "^{blob}",
                           check=False).returncode == 0

        source_entries.append({
            "source_id": spec["source_id"],
            "observed_src_paths_beyond_baseline": observed,
            "recorded_write_domain_citation": {
                "path": dom_path,
                "blob_sha": cited_blob,
                "json_pointer": spec.get("_pointer", "/values"),
                "values_verbatim": domains,
                "role": "POSITIVE_RECORDED_WRITE_DOMAIN",
            },
        })

    base_record = {
        "schema_version": base_schema,
        "record_type": base_type,
        "status": base_status,
        "portfolio_id": "execution-portfolio-20260924-v1",
        "historical_source_presence": {
            "frozen_baseline": {
                "anchor_commit": "d3b477db97541d7cd2775e7c42381eb4875de519",
                "subtree_path": "src",
                "subtree_tree_sha": tree,
                "membership_semantics": membership_semantics,
                "wildcard_future_grant": wildcard_future_grant,
                "path_count": len(rel) + path_count_delta,
                "path_list_canonicalization": {
                    "tree_relative_form": {"sha256": rel_dg},
                    "repo_relative_form": {"sha256": repo_dg},
                },
            },
            "post_baseline_authority_sources": source_entries,
        },
        "current_implementation_write_authority": {
            "rule": "CURRENT_WRITE_REQUIRES_POSITIVE_CURRENT_AUTHORIZATION_CHAIN",
            "historical_presence_confers_write_authority": False,
            "roots": current_authority_roots or [
                {"root_id": r, "implementation_authorized": False,
                 "denial_class": "HARD_DENIAL"}
                for r in (denial_roots or [])
            ],
        },
        "reservation_semantics": {"reservation_grants_write_authority": False},
    }
    base_path = f"{AUTH_DIR}/{BASE_RECORD_NAME}"
    write_json_file(repo, base_path, base_record)
    base_sha = write_json_blob(repo, base_record)
    auth_paths.append(base_path)
    declared_base = ("1" * 40) if digest_mismatch_base else base_sha

    # H-P2-3: manifest amendment entries carry the SAME identity metadata as the
    # real manifest: record_schema_version, record_type, status, record_id,
    # amendment_ordinal, amends_record_blob_sha. None of these is optional.
    ordinals = list(amend_ordinals) if amend_ordinals is not None else [
        i + 1 for i in range(amendments)
    ]
    assert len(ordinals) == amendments, "amend_ordinals must cover every amendment"

    amendments_entries = []
    for i in range(amendments):
        ordinal = ordinals[i]
        name = AMENDMENT_NAME if i == 0 else f"amendment-{i}.json"
        apath = f"{AUTH_DIR}/{name}"
        link_manifest = ("2" * 40) if manifest_link_mismatch else base_sha
        link_record = ("3" * 40) if record_link_mismatch else base_sha
        record = {
            "schema_version": record_amend_schema_override or amend_schema,
            "record_type": amend_type,
            "status": amend_status,
            "record_id": f"amendment-{i}",
            "amendment_ordinal": ordinal,
            "amends": {"amended_record_blob_sha": link_record},
        }
        write_json_file(repo, apath, record)
        asha = write_json_blob(repo, record)
        auth_paths.append(apath)

        entry = {
            "record_path": apath,
            "record_blob_sha": ("4" * 40) if digest_mismatch_amendment else asha,
            "record_schema_version": (
                "future.amend.v99" if manifest_amend_schema_mismatch
                else (manifest_amend_schema_override or amend_schema)
            ),
            "record_type": (
                "NOT_SUPPORTED_AMEND" if manifest_amend_type_mismatch else amend_type
            ),
            "status": amend_status,
            "record_id": f"amendment-{i}",
            "amendment_ordinal": ordinal,
            "amends_record_blob_sha": link_manifest,
        }
        if manifest_amend_record_id_mismatch and i == 0:
            entry["record_id"] = "some-other-amendment-id"
        if manifest_amend_ordinal_mismatch and i == 0:
            entry["amendment_ordinal"] = ordinal + 7
        if manifest_amend_missing_ordinal and i == 0:
            del entry["amendment_ordinal"]
        if manifest_amend_ordinal_override_index == i:
            entry["amendment_ordinal"] = "4"
        if manifest_amend_missing_ordinal_index == i:
            del entry["amendment_ordinal"]
        amendments_entries.append(entry)

    manifest = {
        "schema_version": "portfolio-manifest.v1",
        "portfolio_id": "execution-portfolio-20260924-v1",
        "root_slots": root_slots,
        "authority_normalization_20260925": {
            "record_path": base_path,
            "record_blob_sha": declared_base,
            "record_schema_version": base_schema,
            "record_type": base_type,
            "status": base_status,
        },
        "authority_normalization_amendments_20260925": amendments_entries,
    }
    for root_id, packet in task_packets.items():
        rel_packet = (
            ".orchestration/portfolios/execution-portfolio-20260924-v1/"
            f"goals/{packet['goal_dir']}/task-packet.json"
        )
        write_json_file(repo, rel_packet, packet)
        auth_paths.append(rel_packet)
        task_packets[root_id]["_rel"] = rel_packet
        # The root slot must point at its task packet, exactly as the real
        # manifest does. The resolver derives write domains and the
        # task-packet witness through this field.
        for slot in root_slots:
            if slot.get("root_id") == root_id:
                slot["task_packet"] = rel_packet
    write_json_file(repo, MANIFEST_REL, manifest)
    auth_paths.append(MANIFEST_REL)

    commit = commit_isolated(repo, auth_paths, "authority")
    if create_ref:
        run(repo, "update-ref", "refs/heads/" + CANONICAL_REF, commit)
    return manifest


def goal_dir_for(root_id):
    return {
        H_ROOT: "goal-20260925-workspace-verifier-authorization",
        G0_ROOT: "goal-20260924-g0-rev18",
        D_ROOT: "goal-20260924-editorial-pipeline",
    }.get(root_id, "goal-" + root_id)


def load_authority_for_test(repo):
    """Test-side reader for the synthetic authority. Harness assertions only;
    the product resolver under test is the embedded one in the script."""
    commit = must(repo, "rev-parse", CANONICAL_REF)
    manifest = json.loads(run(repo, "cat-file", "blob",
                              f"{commit}:{MANIFEST_REL}").stdout)
    base_path = manifest["authority_normalization_20260925"]["record_path"]
    record = json.loads(run(repo, "cat-file", "blob",
                            f"{commit}:{base_path}").stdout)
    return manifest, record, commit


def cleanup():
    while SANDBOX:
        shutil.rmtree(SANDBOX.pop(), ignore_errors=True)


# --------------------------------------------------------------------------
# Task 1 tests - authority integrity / trust root
# --------------------------------------------------------------------------
def test_json_blob_helper_matches_file_bytes():
    """H-P3-1: `write_json_blob` and `write_json_file` must produce identical
    bytes for the same object, and the blob must really exist."""
    repo = make_repo()
    obj = {"a": 1, "b": ["x"], "c": {"nested": True}}
    sha = write_json_blob(repo, obj)
    rel = f"{AUTH_DIR}/same.json"
    write_json_file(repo, rel, obj)
    file_sha = must(repo, "hash-object", "-w", "--", rel)
    assert file_sha == sha
    assert run(repo, "cat-file", "-e", sha + "^{blob}", check=False).returncode == 0
    assert run(repo, "cat-file", "blob", sha).stdout == json_text(obj)


def test_guard_unknown_cli_flag_is_rejected():
    """GUARD: pre-existing behavior, not a RED contract.

    The unchanged script already rejects unknown flags with usage and exit 2,
    so this test passes before any implementation and must be labelled GUARD.
    """
    repo = make_repo()
    rc, out, err = run_script(repo, "--authority-ref", "refs/heads/x")
    assert rc == 2
    assert "usage:" in err


def test_canonical_ref_missing_fails_closed():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, create_ref=False)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "SOURCE-AUTH" not in out or "admin-commit=" not in out
    assert "canonical admin ref" in (out + err)


def test_environment_cannot_redirect_authority():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    forged = {
        "AUTHORITY_REF": "refs/heads/forged",
        "ROOT_ID": "root-forged",
        "AUTHORITY_MANIFEST": "/forged/manifest.json",
        "AUTHORITY_RECORD": "/forged/record.json",
        "REMOTE_FRESHNESS": "FRESH",
    }
    os.environ.update(forged)
    try:
        rc, out, err = run_script(repo)
    finally:
        for var in forged:
            os.environ.pop(var, None)
    rep = parse_report(out)
    # Authority is resolved from the temporary repo's own canonical ref, and
    # freshness is never taken from the environment.
    assert rep.get("admin-commit") == must(repo, "rev-parse", CANONICAL_REF)
    assert rep.get("remote-freshness") == "NOT_OBSERVED"
    assert "root-forged" not in out


def test_admin_commit_and_freshness_reported():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("admin-commit") == must(repo, "rev-parse", CANONICAL_REF)
    assert rep.get("remote-freshness") == "NOT_OBSERVED"
    assert rep.get("base-record")


def test_base_record_digest_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    digest_mismatch_base=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "base-record digest mismatch" in (out + err).lower()


def test_amendment_digest_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    digest_mismatch_amendment=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment digest mismatch" in (out + err).lower()


def test_manifest_amendment_link_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    manifest_link_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment base link mismatch" in (out + err).lower()


def test_amendment_record_internal_base_link_mismatch_denies():
    """H-P1-3: the loaded RECORD's own /amends link must match the base."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    record_link_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment record base link mismatch" in (out + err).lower()


def test_unsupported_amendment_schema_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    amend_schema="future.amend.v99")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment schema" in (out + err).lower()


def test_unsupported_amendment_record_type_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    amend_type="NOT_SUPPORTED_AMEND")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment record type" in (out + err).lower()


def test_manifest_record_amendment_schema_disagreement_denies():
    """A supported manifest declaration that the loaded RECORD contradicts is
    denied.

    Note on ordering: when the manifest itself declares an unsupported schema
    the manifest gate fires first (covered by
    `test_unsupported_manifest_amendment_declaration_denies`). The reachable
    disagreement is therefore a manifest-valid declaration contradicted by the
    record, which must also be denied.
    """
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    record_amend_schema_override="portfolio-authority-normalization.v1")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment" in (out + err).lower()
    assert "unsupported amendment schema" in (out + err).lower() \
        or "disagreement" in (out + err).lower()


def test_unsupported_manifest_amendment_declaration_denies():
    """An unsupported schema declared in the MANIFEST is denied."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    manifest_amend_schema_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "unsupported amendment schema in manifest" in (out + err).lower()


def test_unsupported_base_schema_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    base_schema="future.v99")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "unsupported authority schema" in (out + err).lower()


def test_unsupported_base_record_type_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    base_type="NOT_SUPPORTED")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "record type" in (out + err).lower()

def test_exact_frozen_baseline_path_is_historical():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n", "gate0/a.py": "a\n"})
    track(repo, "src/gate0/a.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/a.py"] == "AUTHORIZED_HISTORICAL"

def test_nested_baseline_path_works():
    """H-P2-1: nested baseline members must build and classify.

    Also asserts the frozen `src` subtree identity is the SUBTREE, so the
    repo-relative form is `src/gate0/...` and never `src/src/...`.
    """
    repo = make_repo()
    build_authority(repo, baseline_files={
        "README.md": "r\n", "gate0/a.py": "a\n", "gate0/nested/deep.py": "d\n",
    })
    manifest, record, commit = load_authority_for_test(repo)
    tree = record["historical_source_presence"]["frozen_baseline"]["subtree_tree_sha"]
    rel, repo_rel = tree_listing(repo, tree)
    # harness assertions on the frozen baseline identity itself
    assert "gate0/a.py" in rel, rel
    assert "src/gate0/a.py" in repo_rel, repo_rel
    assert not any(p.startswith("src/src/") for p in repo_rel), repo_rel
    # product classification through the same tree
    track(repo, "src/gate0/nested/deep.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/nested/deep.py"] == "AUTHORIZED_HISTORICAL"
    assert parse_report(out)["baseline-paths"] == "3"

def test_baseline_member_untracked_now_is_unauthorized():
    """H-P2-1: baseline membership must not rescue a currently untracked path."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n", "gate0/a.py": "a\n"})
    untracked(repo, "src/gate0/a.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/a.py"] == "UNAUTHORIZED"

def test_tracked_path_absent_from_all_preimages_is_unauthorized():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    track(repo, "src/new/thing.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/new/thing.py"] == "UNAUTHORIZED"

def test_exact_observed_post_baseline_path_is_historical():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])])
    track(repo, "src/gate1/__init__.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL"

def test_new_tracked_path_in_old_broad_domain_is_unauthorized():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])])
    track(repo, "src/gate1/__init__.py")
    track(repo, "src/gate1/forged.py")
    rc, out, err = run_script(repo)
    result = classes(out)
    assert result["src/gate1/forged.py"] == "UNAUTHORIZED"
    assert result["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL"

def test_cross_source_pairing_is_not_a_cross_product():
    """H-P1-2: an observed path must be authorized only by its OWN source."""
    repo = make_repo()
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        sources=[
            post_baseline_source("A", ["src/gate2/x.py"], ["src/gate1/**"]),
            post_baseline_source("B", [], ["src/gate2/**"]),
        ],
    )
    track(repo, "src/gate2/x.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate2/x.py"] == "UNAUTHORIZED"

def test_source_claiming_observed_paths_without_citation_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])],
                    source_missing_citation=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "citation" in (out + err).lower()

def test_exact_cited_blob_consumed_after_path_changed():
    """H-P2-2 / spec case 11: exact blob identity, not the mutable path.

    Mechanically proves both halves of the invariant:
      * the current branch-relative path blob DIFFERS from the cited blob;
      * the original cited blob is still present and is what classification uses.
    """
    repo = make_repo()
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        sources=[post_baseline_source(
            "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])],
        citation_path_changed=True,
    )
    manifest, record, commit = load_authority_for_test(repo)
    citation = record["historical_source_presence"][
        "post_baseline_authority_sources"][0]["recorded_write_domain_citation"]
    cited_blob = citation["blob_sha"]

    # invariant 1: the path now holds a DIFFERENT blob
    current_path_blob = must(repo, "hash-object", "-w", "--stdin",
                             input=json.dumps({"values": ["src/__changed__/"]},
                                              indent=2, sort_keys=True) + "\n")
    assert current_path_blob != cited_blob
    committed_path_blob = must(repo, "rev-parse", f"{commit}:{citation['path']}")
    assert committed_path_blob != cited_blob, (
        "the canonical admin commit must point at the later, changed path blob"
    )

    # invariant 2: the ORIGINAL cited blob still resolves
    assert run(repo, "cat-file", "-e", cited_blob + "^{blob}").returncode == 0

    # product classification still succeeds from the original cited blob
    track(repo, "src/gate1/__init__.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL"

def test_amendment_manifest_record_id_mismatch_denies():
    """H-P2-3: manifest and loaded record must agree on record_id."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    manifest_amend_record_id_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "record_id mismatch" in (out + err).lower()

def test_amendment_manifest_ordinal_mismatch_denies():
    """H-P2-3: manifest and loaded record must agree on amendment_ordinal."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    manifest_amend_ordinal_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "ordinal mismatch" in (out + err).lower()

def test_amendment_missing_manifest_ordinal_denies():
    """H-P2-3: manifest ordinal is REQUIRED, never optional."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=1,
                    manifest_amend_missing_ordinal=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "ordinal" in (out + err).lower()

def test_amendment_duplicate_ordinal_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=2,
                    amend_ordinals=[1, 1])
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "ordinal" in (out + err).lower()

def test_amendment_non_monotonic_ordinal_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=2,
                    amend_ordinals=[2, 1])
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "increasing" in (out + err).lower()

def test_amendment_ordinals_one_then_two_accepted():
    """The synthetic two-amendment history remains valid."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=2,
                    amend_ordinals=[1, 2])
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("amendment1") and rep.get("amendment2")

def test_amendment_ordinals_one_through_four_accepted():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=4,
                    amend_ordinals=[1, 2, 3, 4])
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep["unauthorized-count"] == "0", (out, err)
    assert all(rep.get(f"amendment{i}") for i in range(1, 5))

def test_amendment_ordinal_four_missing_fails_closed():
    repo = make_repo()
    build_authority(
        repo, baseline_files={"README.md": "r\n"}, amendments=4,
        amend_ordinals=[1, 2, 3, 4], manifest_amend_missing_ordinal_index=3,
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "ordinal" in (out + err).lower()

def test_amendment_ordinal_four_malformed_fails_closed():
    repo = make_repo()
    build_authority(
        repo, baseline_files={"README.md": "r\n"}, amendments=4,
        amend_ordinals=[1, 2, 3, 4], manifest_amend_ordinal_override_index=3,
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "ordinal" in (out + err).lower()

def test_exact_seven_historical_paths_allowlisted_and_nearby_paths_denied():
    repo = make_repo()
    good = list(ORDINAL4_EXACT_PATHS)
    denied = [
        "src/vip_fvs/multi_source_index.py",
        "src/vip_fvs/semantic_index_extra.py",
        "src/anything/unlisted.py",
    ]
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        sources=[post_baseline_source("ORDINAL4", good, good)],
    )
    for path in good + denied:
        track(repo, path)
    rc, out, err = run_script(repo)
    got = classes(out)
    assert all(got[path] == "AUTHORIZED_HISTORICAL" for path in good), got
    assert all(got[path] == "UNAUTHORIZED" for path in denied), got
    assert parse_report(out)["unauthorized-count"] == str(len(denied))

def _real_text(ref, path):
    return run(REPO_ROOT, "show", f"{ref}:{path}").stdout

def _real_blob(ref, path):
    return must(REPO_ROOT, "rev-parse", f"{ref}:{path}")

def _real_json(ref, path):
    return json.loads(_real_text(ref, path))

def test_real_manifest_has_exact_ordinal_sequence_and_consistent_links():
    manifest = _real_json(ORDINAL4_AUTHORITY_REF, MANIFEST_REL)
    base_decl = manifest["authority_normalization_20260925"]
    base_blob = base_decl["record_blob_sha"]
    base_record = _real_json(ORDINAL4_AUTHORITY_REF, base_decl["record_path"])
    entries = manifest["authority_normalization_amendments_20260925"]
    assert [entry["amendment_ordinal"] for entry in entries] == [1, 2, 3, 4]
    assert [entry["record_path"].rsplit("/", 1)[-1] for entry in entries] == [
        "root-g-test-path-scope-amendment-20260925-v1.json",
        "root-h-test-path-allocation-20260925-v1.json",
        "root-o-post-baseline-source-presence-amendment-20260926-v1.json",
        "accepted-source-historical-presence-amendment-20261003-v1.json",
    ]
    assert _real_blob(ORDINAL4_AUTHORITY_REF, base_decl["record_path"]) == base_blob
    for entry in entries:
        assert _real_blob(ORDINAL4_AUTHORITY_REF, entry["record_path"]) == entry["record_blob_sha"]
        assert entry["amends_record_blob_sha"] == base_blob
        record = _real_json(ORDINAL4_AUTHORITY_REF, entry["record_path"])
        assert record["amendment_ordinal"] == entry["amendment_ordinal"]
        assert record["record_id"] == entry["record_id"]
        assert record["amends"]["amended_record_blob_sha"] == base_blob
    assert base_record["record_id"] == "source-presence-and-g-test-ownership-normalization-20260925-v1"

def test_ordinal4_paths_are_exactly_seven_and_blob_bound():
    amendment = _real_json(ORDINAL4_AUTHORITY_REF, ORDINAL4_RECORD_PATH)
    base_record = _real_json(
        ORDINAL4_AUTHORITY_REF,
        f"{AUTH_DIR}/{BASE_RECORD_NAME}",
    )
    expected = [{"path": path, "accepted_blob_sha": blob}
                for path, blob in ORDINAL4_EXACT_PATHS.items()]
    added = amendment["exact_historical_presence_added"]
    base_scope = base_record["ordinal4_exact_path_scope"]
    assert added["extent"] == "ONLY_THESE_SEVEN_EXACT_PATHS"
    assert added["list_is_closed"] is True
    assert added["wildcard_future_grant"] is False
    assert added["paths"] == expected
    assert base_scope["exact_paths"] == expected
    assert base_scope["list_is_closed"] is True
    assert "src/vip_fvs/multi_source_index.py" not in {
        entry["path"] for entry in added["paths"]
    }
    source = next(
        item for item in base_record["historical_source_presence"][
            "post_baseline_authority_sources"
        ] if item["source_id"] == "H3_B04_ACCEPTED_VERIFIED_SEMANTIC_INDEX_HISTORICAL_PRESENCE"
    )
    assert source["observed_src_paths_beyond_baseline"] == [
        "src/vip_fvs/semantic_index.py"
    ]
    assert source["recorded_write_domain_citation"] == {
        "path": ".orchestration/remaining-work/prompts/H3-B04/core.json",
        "blob_sha": H3_B04_DOMAIN_BLOB,
        "json_pointer": "/prompt_core/write_domain",
        "values_verbatim": [
            "src/vip_fvs/semantic_index.py",
            "src/vip_fvs/local_semantic.py",
            "src/vip_fvs/retrieval_adapter.py",
            "tests/vip_fvs/unit/test_local_semantic.py",
            "tests/vip_fvs/unit/test_retrieval_adapter.py",
            ".orchestration/remaining-work/runs/H3-B04/",
            "tests/vip_fvs/unit/test_semantic_index.py",
        ],
        "role": "POSITIVE_EXACT_H3_B04_FROZEN_WRITE_DOMAIN_MEMBER",
    }
    h3 = added["lineage_evidence"]["h3_b04"]
    assert h3["candidate_sha"] == H3_B04_CANDIDATE
    assert h3["candidate_path"] == "src/vip_fvs/semantic_index.py"
    assert h3["candidate_path_blob_sha"] == ORDINAL4_EXACT_PATHS[h3["candidate_path"]]
    assert _real_blob(H3_B04_CANDIDATE, h3["candidate_path"]) == h3["candidate_path_blob_sha"]
    assert run(REPO_ROOT, "cat-file", "-t", H3_B04_DOMAIN_BLOB).stdout.strip() == "blob"
    domain_bytes = run(REPO_ROOT, "cat-file", "blob", H3_B04_DOMAIN_BLOB).stdout
    domain = json.loads(domain_bytes)
    assert _resolve_test_pointer(domain, "/prompt_core/write_domain") == source[
        "recorded_write_domain_citation"]["values_verbatim"]

def _resolve_test_pointer(value, pointer):
    current = value
    for token in pointer.lstrip("/").split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current

def test_historical_presence_is_not_current_write_authority():
    amendment = _real_json(ORDINAL4_AUTHORITY_REF, ORDINAL4_RECORD_PATH)
    base_record = _real_json(
        ORDINAL4_AUTHORITY_REF, f"{AUTH_DIR}/{BASE_RECORD_NAME}"
    )
    assert amendment["historical_presence_only"] is True
    assert amendment["grants_current_write_authority"] is False
    assert amendment["current_write_authority_effect"][
        "historical_presence_confers_write_authority"
    ] is False
    assert base_record["historical_source_presence"]["is_not_a_write_grant"] is True
    assert base_record["current_implementation_write_authority"]["rule"] == \
        "CURRENT_WRITE_REQUIRES_POSITIVE_CURRENT_AUTHORIZATION_CHAIN"

def test_cited_blob_object_missing_denies():
    """H-P3-2: a genuinely ABSENT exact cited object must DENY.

    The fixture must build successfully; the refusal must come from the
    resolver observing that the cited blob does not exist, not from a Git add
    failure while constructing the fixture.
    """
    repo = make_repo()
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        sources=[post_baseline_source(
            "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])],
        citation_blob_missing=True,
    )
    # fixture construction succeeded and the canonical ref resolves
    assert must(repo, "rev-parse", CANONICAL_REF)
    rc, out, err = run_script(repo)
    assert rc != 0
    combined = (out + err).lower()
    assert "cited" in combined or "preimage" in combined or "resolvable" in combined
    # the denial is a resolver report, not a harness crash
    assert "SOURCE-AUTH DENY" in out or "FAIL  source authorization" in (out + err)

def test_cited_blob_survives_provenance_path_removal_or_change():
    """POSITIVE exact-blob GUARD: path removal/change never invalidates an
    existing exact cited blob, and the fixture still builds."""
    for kwargs in ({"citation_path_changed": True},
                   {"citation_path_removed": True}):
        repo = make_repo()
        build_authority(
            repo, baseline_files={"README.md": "r\n"},
            sources=[post_baseline_source(
                "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])],
            **kwargs,
        )
        assert must(repo, "rev-parse", CANONICAL_REF)
        manifest, record, commit = load_authority_for_test(repo)
        citation = record["historical_source_presence"][
            "post_baseline_authority_sources"][0]["recorded_write_domain_citation"]
        # the original cited blob is still present and resolvable
        assert run(repo, "cat-file", "-e",
                   citation["blob_sha"] + "^{blob}").returncode == 0
        track(repo, "src/gate1/__init__.py")
        rc, out, err = run_script(repo)
        assert classes(out)["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL", kwargs

def test_cited_pointer_value_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_E", ["src/gate1/__init__.py"], ["src/gate1/**"])],
                    pointer_mismatch=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "pointer" in (out + err).lower()

def test_baseline_tree_missing_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, tree_missing=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "baseline" in (out + err).lower()

def test_baseline_path_count_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, path_count_delta=5)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "path count" in (out + err).lower()

def test_baseline_repo_listing_digest_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, digest_corrupt=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "digest mismatch" in (out + err).lower()

def test_wildcard_future_grant_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    wildcard_future_grant=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "wildcard" in (out + err).lower()

def test_unsupported_membership_semantics_denies():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    membership_semantics="PREFIX")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "membership semantics" in (out + err).lower()

def test_empty_derived_authority_denies():
    """Spec 11.3 / H-P1-7: no admissible derived authority must DENY, not PASS."""
    repo = make_repo()
    build_authority(
        repo,
        baseline_files={},
        sources=[],
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "empty" in (out + err).lower()

def test_two_unauthorized_paths_both_reported_in_order():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    track(repo, "src/zzz/b.py")
    track(repo, "src/aaa/a.py")
    rc, out, err = run_script(repo)
    unauthorized = [p for p, c in classes(out).items() if c == "UNAUTHORIZED"]
    assert unauthorized == ["src/aaa/a.py", "src/zzz/b.py"]
    assert parse_report(out)["unauthorized-count"] == "2"

def test_no_first_hit_truncation():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    for i in range(5):
        track(repo, f"src/junk/file{i}.py")
    rc, out, err = run_script(repo)
    assert parse_report(out)["unauthorized-count"] == "5"

def test_hostile_filenames_do_not_bypass_or_corrupt():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    hostile = ["src/has space.py", "src/star*.py", "src/-dash.py", "src/nl\nname.py"]
    for name in hostile:
        track(repo, name)
    rc, out, err = run_script(repo)
    result = classes(out)
    for name in hostile:
        assert result[name] == "UNAUTHORIZED"
    assert parse_report(out)["unauthorized-count"] == str(len(hostile))
    # Every path line must parse into exactly one path and one class. This
    # proves both structure preservation and that a hostile name cannot be
    # mistaken for report syntax.
    parsed = report_path_lines(out)
    assert len(parsed) == len(classes(out))
    decoded_paths = {d for _, d, _ in parsed}
    assert set(hostile) <= decoded_paths
    for raw, decoded, cls in parsed:
        assert cls in ("AUTHORIZED_HISTORICAL", "AUTHORIZED_CURRENT",
                       "UNAUTHORIZED")
        assert decoded == json.loads(raw)

def test_current_root_identity_unique_match():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[{"root_id": H_ROOT, "root_branch": H_BRANCH}])
    run(repo, "checkout", "-q", "-b", H_BRANCH)
    rc, out, err = run_script(repo)
    assert parse_report(out)["current-root-identity"] == f"RESOLVED:{H_ROOT}"

def test_zero_root_match_yields_not_observed():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[{"root_id": H_ROOT, "root_branch": H_BRANCH}])
    run(repo, "checkout", "-q", "-b", "unmapped-branch")
    rc, out, err = run_script(repo)
    assert parse_report(out)["current-root-identity"] == "NOT_OBSERVED"

def test_ambiguous_root_match_yields_ambiguous():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[{"root_id": H_ROOT, "root_branch": H_BRANCH},
                                {"root_id": "root-duplicate", "root_branch": H_BRANCH}])
    run(repo, "checkout", "-q", "-b", H_BRANCH)
    rc, out, err = run_script(repo)
    assert parse_report(out)["current-root-identity"] == "AMBIGUOUS"

def test_canonical_main_has_no_current_root_identity():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[{"root_id": H_ROOT, "root_branch": H_BRANCH}])
    run(repo, "checkout", "-q", "main")
    rc, out, err = run_script(repo)
    assert parse_report(out)["current-root-identity"] == "NOT_OBSERVED"

def test_positive_current_chain_authorizes_exact_domain_path():
    """A REAL-shaped chain reaches AUTHORIZED_CURRENT (H-P1-4)."""
    repo = make_repo()
    witness = write_blob(repo, "owner implementation authorization\n")
    index = {"gate0_rev18_authority": [
        {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness},
    ]}
    slot, packet = positive_root_slot(
        G0_ROOT, G0_BRANCH, ["src/gate0/"], witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob=index,
    )
    track(repo, "src/gate0/new_module.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/new_module.py"] == "AUTHORIZED_CURRENT"
    assert parse_report(out)["current-write-root"] == G0_ROOT

def test_positive_chain_via_owner_marker_authorizes():
    """The second supported archetype: authorized_by_owner_on + ref.

    The referenced expansion record must be COMMITTED with the authority tree,
    so it is passed through `extra_files` rather than written and left
    uncommitted.
    """
    repo = make_repo()
    ref = f"{AUTH_DIR}/root-expansion-authorization-20260924-v1.json"
    expansion = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": H_ROOT, "branch": H_BRANCH}],
    }
    slot, packet = positive_root_slot(
        H_ROOT, H_BRANCH, ["src/vip_fvs/**"],
        owner_on="2026-09-24", authorization_ref=ref)
    packet["goal_dir"] = goal_dir_for(H_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={H_ROOT: packet},
        extra_files={ref: expansion},
    )
    track(repo, "src/vip_fvs/example.py")
    run(repo, "checkout", "-q", "-b", H_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/example.py"] == "AUTHORIZED_CURRENT"

def test_explicit_false_denies_current_write():
    repo = make_repo()
    witness = write_blob(repo, "w\n")
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
        denial_roots=[G0_ROOT],
    )
    track(repo, "src/gate0/new_module.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/new_module.py"] == "UNAUTHORIZED"

def test_absent_positive_witness_denies_current_write():
    """Absence is NOT TRUE: domains alone never grant a current write."""
    repo = make_repo()
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"])
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
    )
    track(repo, "src/gate0/new_module.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/new_module.py"] == "UNAUTHORIZED"

def test_reservation_only_never_grants_current_write():
    repo = make_repo()
    slot = {"root_id": H_ROOT, "root_branch": H_BRANCH,
            "reserved_future_product_paths": ["scripts/verify-workspace.sh"]}
    packet = {"goal_dir": goal_dir_for(H_ROOT),
              "schema_version": "execution-root-task-packet.v1",
              "root_id": H_ROOT, "root_branch": H_BRANCH,
              "implementation_authorized": False}
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={H_ROOT: packet})
    track(repo, "src/vip_fvs/x.py")
    run(repo, "checkout", "-q", "-b", H_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/x.py"] == "UNAUTHORIZED"

def test_path_outside_positive_domain_is_unauthorized():
    repo = make_repo()
    witness = write_blob(repo, "w\n")
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    track(repo, "src/gate0/in_domain.py")
    track(repo, "src/outside/not_in_domain.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    result = classes(out)
    assert result["src/gate0/in_domain.py"] == "AUTHORIZED_CURRENT"
    assert result["src/outside/not_in_domain.py"] == "UNAUTHORIZED"

def test_owner_expansion_with_unrelated_root_denies():
    """H-P2-4: a record authorizing only another root grants nothing."""
    repo = make_repo()
    ref = f"{AUTH_DIR}/root-expansion-authorization-20260924-v1.json"
    expansion = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": "root-someone-else", "branch": D_BRANCH}],
    }
    slot, packet = positive_root_slot(
        D_ROOT, D_BRANCH, ["src/gate3/"],
        owner_on="2026-09-24", authorization_ref=ref)
    packet["goal_dir"] = goal_dir_for(D_ROOT)
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={D_ROOT: packet},
                    extra_files={ref: expansion})
    track(repo, "src/gate3/x.py")
    run(repo, "checkout", "-q", "-b", D_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate3/x.py"] == "UNAUTHORIZED"

def _expansion_fixture(expansion, *, packet_overrides=None):
    repo = make_repo()
    ref = f"{AUTH_DIR}/root-expansion-authorization-20260924-v1.json"
    slot, packet = positive_root_slot(
        D_ROOT, D_BRANCH, ["src/gate3/"],
        owner_on="2026-09-24", authorization_ref=ref)
    packet["goal_dir"] = goal_dir_for(D_ROOT)
    packet.update(packet_overrides or {})
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={D_ROOT: packet},
                    extra_files={ref: expansion})
    track(repo, "src/gate3/x.py")
    run(repo, "checkout", "-q", "-b", D_BRANCH)
    return repo

def test_valid_owner_expansion_reaches_current():
    """The real Root-D-shaped archetype still reaches AUTHORIZED_CURRENT."""
    repo = _expansion_fixture({
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": D_ROOT, "branch": D_BRANCH}],
    })
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate3/x.py"] == "AUTHORIZED_CURRENT"

def test_owner_expansion_wrong_schema_denies():
    repo = _expansion_fixture({
        "schema_version": "wrong.v9",
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": D_ROOT, "branch": D_BRANCH}],
    })
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate3/x.py"] == "UNAUTHORIZED"

def test_owner_expansion_wrong_record_type_denies():
    repo = _expansion_fixture({
        "schema_version": EXPANSION_SCHEMA,
        "record_type": "NOT_AN_OWNER_EXPANSION",
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": D_ROOT, "branch": D_BRANCH}],
    })
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate3/x.py"] == "UNAUTHORIZED"

def test_owner_expansion_wrong_branch_denies():
    repo = _expansion_fixture({
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": D_ROOT, "branch": "refs/heads/somewhere-else"}],
    })
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate3/x.py"] == "UNAUTHORIZED"

def test_task_packet_root_id_mismatch_denies_current():
    repo = make_repo()
    witness = run(repo, "hash-object", "-w", "--stdin", input="w\n").stdout.strip()
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    packet["root_id"] = "root-someone-else"
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={G0_ROOT: packet},
                    process_index_blob={"gate0_rev18_authority": [
                        {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION",
                         "blob_sha": witness}]})
    track(repo, "src/gate0/x.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/x.py"] == "UNAUTHORIZED"

def test_task_packet_root_branch_mismatch_denies_current():
    repo = make_repo()
    witness = run(repo, "hash-object", "-w", "--stdin", input="w\n").stdout.strip()
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    packet["root_branch"] = "refs/heads/somewhere-else"
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={G0_ROOT: packet},
                    process_index_blob={"gate0_rev18_authority": [
                        {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION",
                         "blob_sha": witness}]})
    track(repo, "src/gate0/x.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/x.py"] == "UNAUTHORIZED"

def test_task_packet_unsupported_schema_denies_current():
    repo = make_repo()
    witness = run(repo, "hash-object", "-w", "--stdin", input="w\n").stdout.strip()
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    packet["schema_version"] = "execution-root-task-packet.v99"
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={G0_ROOT: packet},
                    process_index_blob={"gate0_rev18_authority": [
                        {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION",
                         "blob_sha": witness}]})
    track(repo, "src/gate0/x.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/x.py"] == "UNAUTHORIZED"

def test_untracked_in_current_domain_is_unauthorized():
    repo = make_repo()
    witness = write_blob(repo, "w\n")
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    untracked(repo, "src/gate0/untracked.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/untracked.py"] == "UNAUTHORIZED"

def test_real_gate0_chain_shape_is_traversable():
    """Read the REAL admin authority and prove the chain shape exists."""
    import subprocess as sp

    def real(*args):
        p = sp.run(["git", "-C", REPO_ROOT, *args], capture_output=True, text=True)
        if p.returncode != 0:
            raise AssertionError(f"git {' '.join(args)}: {p.stderr}")
        return p.stdout

    manifest = json.loads(real(
        "show",
        "origin/execution/execution-portfolio-20260924-v1/bootstrap:"
        ".orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json",
    ))
    slot = next(s for s in manifest["root_slots"] if s["root_id"] == G0_ROOT)
    assert slot["root_branch"] == G0_BRANCH
    packet = json.loads(real(
        "show",
        "origin/execution/execution-portfolio-20260924-v1/bootstrap:" + slot["task_packet"],
    ))
    assert packet["exclusive_write_paths_or_domains"]
    witness = slot["gate0_authority"]["owner_implementation_authorization_blob"]
    assert real("cat-file", "-t", witness).strip() == "blob"
    index = json.loads(real(
        "show",
        "origin/execution/execution-portfolio-20260924-v1/bootstrap:"
        ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
        "process-authority-refs.json",
    ))
    roles = {e["role"]: e["blob_sha"] for e in index["gate0_rev18_authority"]}
    assert roles["OWNER_IMPLEMENTATION_AUTHORIZATION"] == witness

def test_real_root_d_expansion_shape_is_traversable():
    """H-P2-4: prove the second archetype exists in REAL admin authority.

    The Root-D-style witness must be a supported owner-expansion record naming
    the resolved root AND branch, not merely any document with a `roots` list.
    """
    import subprocess as sp

    ADMIN = "origin/execution/execution-portfolio-20260924-v1/bootstrap:"

    def real(*args):
        p = sp.run(["git", "-C", REPO_ROOT, *args], capture_output=True, text=True)
        if p.returncode != 0:
            raise AssertionError(f"git {' '.join(args)}: {p.stderr}")
        return p.stdout

    manifest = json.loads(real("show", ADMIN + MANIFEST_REL))
    slot = next(s for s in manifest["root_slots"] if s["root_id"] == D_ROOT)
    assert slot["root_branch"] == D_BRANCH

    packet = json.loads(real("show", ADMIN + slot["task_packet"]))
    assert packet["root_id"] == slot["root_id"]
    assert packet["root_branch"] == slot["root_branch"]
    assert packet["authorized_by_owner_on"]
    assert packet["exclusive_write_paths_or_domains"]

    expansion = json.loads(real("show", ADMIN + packet["authorization_ref"]))
    assert expansion["schema_version"] == EXPANSION_SCHEMA
    assert expansion["record_type"] == EXPANSION_TYPE
    assert expansion["portfolio_id"] == EXPANSION_PORTFOLIO
    matching = [e for e in expansion["roots"]
                if e.get("root_id") == slot["root_id"]
                and e.get("branch") == slot["root_branch"]]
    assert matching, "the real expansion record must name the resolved root+branch"

def test_real_amendment_records_match_manifest_identity():
    """H-P2-3: the combined real manifest and amendment records agree."""
    manifest = _real_json(ORDINAL4_AUTHORITY_REF, MANIFEST_REL)
    entries = manifest["authority_normalization_amendments_20260925"]
    assert entries, "the real manifest must list amendments"
    seen = []
    for entry in entries:
        assert entry["record_schema_version"] == AMEND_SCHEMA
        assert entry["record_type"] == AMEND_TYPE
        assert entry["status"] == STATUS_OK
        assert isinstance(entry["record_id"], str) and entry["record_id"]
        assert type(entry["amendment_ordinal"]) is int
        assert entry["amendment_ordinal"] >= 1
        if seen:
            assert entry["amendment_ordinal"] > seen[-1]
        seen.append(entry["amendment_ordinal"])
        record = _real_json(ORDINAL4_AUTHORITY_REF, entry["record_path"])
        assert record["record_id"] == entry["record_id"]
        assert record["amendment_ordinal"] == entry["amendment_ordinal"]
        assert (record.get("amends") or {}).get("amended_record_blob_sha") == \
            entry["amends_record_blob_sha"]
    assert seen == [1, 2, 3, 4], seen

def test_guard_cli_accepts_only_documented_forms():
    """GUARD: operational CLI is unchanged."""
    repo = make_repo()
    witness = write_blob(repo, "w\n")
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH, ["src/gate0/"],
                                      witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    root_slots=[slot], task_packets={G0_ROOT: packet},
                    process_index_blob={"gate0_rev18_authority": [
                        {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION",
                         "blob_sha": witness}]})
    rc, out, err = run_script(repo, "--require-pushed")
    assert "usage:" not in err
    for bad in ("--authority-ref", "--root-id", "--manifest",
                "--authority-file", "--authority-record", "--freshness"):
        rc, out, err = run_script(repo, bad)
        assert rc == 2, bad
        assert "usage:" in err

def test_guard_unrelated_checks_still_execute():
    """GUARD: unrelated verifier checks remain present and independent."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    rc, out, err = run_script(repo)
    combined = out + err
    # Each assertion below names a check that must SURVIVE. A generic substring
    # shared by pass and fail text is not acceptable evidence, so every string
    # here is specific to one unrelated check.
    for marker in (
        "local branch is",                      # branch/main check
        "valid local Git repository",           # git-repository check
        "origin is unexpected or missing",      # origin URL check
        "authoritative v1.0 report hash mismatch",   # report-integrity hash
        "GitHub repository visibility is private",   # gh/network check
        "high-confidence secret scan",          # secret scan
        "Phase-0.5 first-wave memo count",      # memo counts
        "D28 threshold lifecycle",              # decision register
        "Gate-0 sampling schedule",             # sampling arithmetic
    ):
        assert marker in combined, marker
    assert "not a valid local Git repository" not in combined

def test_guard_resolver_uses_no_network_and_fake_gh_is_used():
    """GUARD: the resolver is local-only; the fake gh shim satisfies the
    unrelated gh check. Never invoke a real gh."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"})
    rc, out, err = run_script(repo)
    assert "SOURCE-AUTH admin-commit=" in out
    assert "remote-freshness=NOT_OBSERVED" in out
    combined = out + err
    assert "GitHub repository visibility is private" in combined
    embedded = open(SCRIPT_PATH).read()
    for forbidden in ("ls-remote", "fetch", "gh repo"):
        assert forbidden not in embedded.split("SOURCE-AUTH-PYTHON BEGIN")[1].split(
            "SOURCE-AUTH-PYTHON END")[0], forbidden


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {fn.__name__}: {exc}")
    cleanup()
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
