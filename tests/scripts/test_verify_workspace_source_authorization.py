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
from pathlib import Path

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
MUTATION_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-mutation-task-packet.v1.schema.json"
)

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


def mutation_path_lines(stdout):
    out = []
    for line in stdout.splitlines():
        if not line.startswith("SOURCE-MUTATION-AUTH path="):
            continue
        body = line[len("SOURCE-MUTATION-AUTH "):]
        m = re.match(r'^path=(".*") status=([A-Z_]+)$', body)
        assert m, f"malformed source-mutation path line: {line!r}"
        out.append((json.loads(m.group(1)), m.group(2)))
    return out


def load_embedded_resolver():
    embedded = open(SCRIPT_PATH).read()
    start_marker = "python3 - \"$@\" <<'SOURCE_AUTH_PY'\n"
    start = embedded.index(start_marker) + len(start_marker)
    end = embedded.index("\nSOURCE_AUTH_PY\n", start)
    namespace = {"__name__": "root_h_test_resolver"}
    exec(embedded[start:end], namespace)
    return namespace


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
    amendment_entry_overrides=None,
    manifest_link_mismatch=False,
    record_link_mismatch=False,
    manifest_amend_schema_mismatch=False,
    manifest_amend_schema_override=None,
    record_amend_schema_override=None,
    manifest_amend_type_mismatch=False,
    manifest_amend_record_id_mismatch=False,
    manifest_amend_ordinal_mismatch=False,
    manifest_amend_missing_ordinal=False,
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
    current_write_transfers=None,
    extra_files=None,
    extra_manifest_fields=None,
    canonical_main_pin=True,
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

    # P1/SNAP-04: the synthetic admin corpus carries a pinned canonical-main
    # observation by default, mirroring the real v2 trust index. Tests that
    # need a missing or stale pin pass canonical_main_pin=False/dict.
    pin_entry = None
    if canonical_main_pin and "root_h_mutation_base_v2" not in (extra_manifest_fields or {}):
        pin_commit = must(repo, "rev-parse", "HEAD")
        pin_tree = must(repo, "rev-parse", "HEAD^{tree}")
        if isinstance(canonical_main_pin, dict):
            pin_commit = canonical_main_pin.get("commit_sha", pin_commit)
            pin_tree = canonical_main_pin.get("tree_sha", pin_tree)
        observation_path = (
            f"{AUTH_DIR}/root-h-mutation-base-observation-canonical-main-fixture.json"
        )
        observation = {
            "schema_version": "root-h-mutation-base-observation.v1",
            "record_type": "ROOT_H_MUTATION_BASE_OBSERVATION",
            "record_id": "root-h-mutation-base-observation-canonical-main-fixture",
            "observation_id": "obs-root-h-mutation-base-observation-canonical-main-fixture",
            "observation_type": "CANONICAL_REF_SNAPSHOT",
            "observed_at": "2026-10-23T16:28:58Z",
            "source_ref": "refs/remotes/origin/main",
            "commit_sha": pin_commit,
            "tree_sha": pin_tree,
            "issuer_id": "portfolio-worktree-admin",
            "root_id": "root-h-mutation-base-observation-fixture",
            "goal_id": "goal-root-h-mutation-base-observation-fixture",
            "branch": "execution/root-h-mutation-base-observation-fixture",
        }
        observation_blob = write_json_blob(repo, observation)
        write_json_file(repo, observation_path, observation)
        auth_paths.append(observation_path)
        pin_entry = {
            "observation_id": observation["observation_id"],
            "record_path": observation_path,
            "record_blob_sha": observation_blob,
            "record_type": "CANONICAL_REF_SNAPSHOT",
            "commit_sha": pin_commit,
            "tree_sha": pin_tree,
        }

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
    entry_overrides = dict(amendment_entry_overrides or {})
    previous_transfer_blob = None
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
        if current_write_transfers and i < len(current_write_transfers):
            transfer = dict(current_write_transfers[i])
            if transfer.get("previous_transfer_record_blob_sha") == "__PREVIOUS_TRANSFER_BLOB__":
                transfer["previous_transfer_record_blob_sha"] = previous_transfer_blob
            record["current_write_transfer"] = transfer
        write_json_file(repo, apath, record)
        asha = write_json_blob(repo, record)
        if "current_write_transfer" in record:
            previous_transfer_blob = asha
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
        for key, value in entry_overrides.get(i, {}).items():
            entry[key] = value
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
    manifest.update(extra_manifest_fields or {})
    if pin_entry is not None:
        manifest["root_h_mutation_base_v2"] = {"observations": [pin_entry]}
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

    comparison_base = must(repo, "rev-parse", "HEAD")
    commit = commit_isolated(repo, auth_paths, "authority")
    if create_ref:
        run(repo, "update-ref", "refs/heads/" + CANONICAL_REF, commit)
        run(repo, "update-ref", "refs/remotes/origin/main", comparison_base)
    return manifest


def mutation_fixture(repo_path="src/gate0/example.py", domain=None,
                     mutation_base_override=None, slot_base_override=None,
                     implementation_base_override=None, non_ancestor_base=False,
                     unpinned_assigned_writer_field=False,
                     null_assigned_writer_thread=False, product_paths=None,
                     test_paths=None):
    """Build a synthetic exact current-write task with an immutable base."""
    domain = domain or repo_path
    domains = list(domain) if isinstance(domain, (list, tuple)) else [domain]
    repo = make_repo()
    track(repo, repo_path, "before\n")
    run(repo, "commit", "-q", "-m", "source base")
    base = must(repo, "rev-parse", "HEAD")
    tree = must(repo, "rev-parse", base + "^{tree}")
    if non_ancestor_base:
        empty = run(repo, "mktree", input="").stdout.strip()
        env = dict(os.environ)
        env.update({
            "GIT_AUTHOR_NAME": "Root H Tests",
            "GIT_AUTHOR_EMAIL": "root-h@example.invalid",
            "GIT_COMMITTER_NAME": "Root H Tests",
            "GIT_COMMITTER_EMAIL": "root-h@example.invalid",
        })
        mutation_base_override = run(
            repo, "commit-tree", empty, "-m", "orphan mutation base", env=env
        ).stdout.strip()
        slot_base_override = mutation_base_override
        implementation_base_override = mutation_base_override
        tree = empty
    slot_base = slot_base_override or base
    implementation_base = implementation_base_override or base
    mutation_base = mutation_base_override or base
    if mutation_base_override is not None:
        tree = run(repo, "rev-parse", mutation_base + "^{tree}", check=False).stdout.strip() or tree
    root_id = "root-mutation-fixture"
    goal_id = "goal-mutation-fixture"
    branch = "execution/mutation-fixture"
    expansion_path = f"{AUTH_DIR}/root-expansion-mutation-fixture.json"
    schema_path = (
        f"{AUTH_DIR}/schemas/root-h-mutation-task-packet.v1.schema.json"
    )
    slot, packet = positive_root_slot(
        root_id, branch, domains, owner_on="2026-10-23",
        authorization_ref=expansion_path)
    slot.update({
        "goal_id": goal_id,
        "base_sha": slot_base,
        "mutation_base_sha": mutation_base,
        "exclusive_write_paths_or_domains": domains,
        "current_implementation_write_authorized": True,
        "historical_source_presence_authorized": False,
        "canonical_main_integration_authorized": False,
        "gate_promotion_authorized": False,
        "wildcard_source_grants_authorized": False,
    })
    packet.update({
        "goal_dir": "goal-mutation-fixture",
        "goal_id": goal_id,
        "task_id": "ROOT-H-MUTATION-ADMISSION",
        "portfolio_id": "execution-portfolio-20260924-v1",
        "branch": branch,
        "base_sha": implementation_base,
        "root_base_sha": base,
        "implementation_base_sha": implementation_base,
        "mutation_base_sha": mutation_base,
        "mutation_base_schema": "root-h-mutation-base.v1",
        "mutation_base_schema_path": MUTATION_SCHEMA_PATH,
        "mutation_base_selection": {
            "source_ref": "refs/remotes/origin/main",
            "commit_sha": mutation_base,
            "tree_sha": tree,
            "policy": "VERIFIED_CANONICAL_MAIN_ONLY_NO_UNACCEPTED_PR",
            "observed_after_fresh_fetch": True,
            "selected_at": "2026-10-23",
        },
        "authorized_by_owner_on": "2026-10-23",
        "current_implementation_write_authorized": True,
        "implementation_authorized": True,
        "direct_product_mutation_authorized": True,
        "historical_source_presence_authorized": False,
        "canonical_main_integration_authorized": False,
        "gate_promotion_authorized": False,
        "wildcard_source_grants_authorized": False,
        "exclusive_write_paths_or_domains_state": "EXACT_PATHS_ONLY",
        "exclusive_write_paths_or_domains": domains,
        "product_paths": sorted({repo_path, *domains}),
        "test_paths": [],
        "source_mutation_scope": "SYNTHETIC_TEST_FIXTURE_ONLY",
        "authorization_ref": expansion_path,
        "assigned_writer": {
            "thread_id": "synthetic-test-writer",
            "host_id": "local",
            "worktree_path": repo,
            "branch": branch,
            "base_sha": implementation_base,
        },
    })
    if product_paths is not None:
        packet["product_paths"] = list(product_paths)
    if test_paths is not None:
        packet["test_paths"] = list(test_paths)
    if null_assigned_writer_thread:
        packet["assigned_writer"]["thread_id"] = None
    if mutation_base_override is not None:
        packet["mutation_base_sha"] = mutation_base_override
        packet["mutation_base_selection"]["commit_sha"] = mutation_base_override
    schema_properties = {}
    for key, value in packet.items():
        if key == "mutation_base_selection":
            schema_properties[key] = {
                "type": "object",
                "required": list(value),
                "properties": {name: {"const": item} for name, item in value.items()},
                "additionalProperties": False,
            }
        elif key == "assigned_writer":
            writer_properties = {
                name: {"const": item} for name, item in value.items()
            }
            if unpinned_assigned_writer_field:
                writer_properties["thread_id"] = {"type": "string"}
            schema_properties[key] = {
                "type": "object",
                "required": list(value),
                "properties": writer_properties,
                "additionalProperties": False,
            }
        else:
            schema_properties[key] = {"const": value}
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "root-h-mutation-task-packet.v1",
        "type": "object",
        "required": list(packet),
        "properties": schema_properties,
        "additionalProperties": False,
    }
    expansion = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": root_id, "goal_id": goal_id, "branch": branch}],
    }
    build_authority(
        repo,
        baseline_files={Path(repo_path).relative_to("src").as_posix(): "before\n"},
        root_slots=[slot],
        task_packets={root_id: packet},
        extra_files={expansion_path: expansion, schema_path: schema},
    )
    run(repo, "checkout", "-q", "-b", branch)
    return repo, repo_path, root_id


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



# --------------------------------------------------------------------------
# P6 - strict JSON admission for authority input (WIT-05 / FAIL-06)
# --------------------------------------------------------------------------
def _json_denial(payload, what="synthetic authority input"):
    resolver = load_embedded_resolver()
    try:
        resolver["load_json"](payload, what)
    except resolver["Deny"] as exc:
        return str(exc)
    raise AssertionError("strict JSON admission accepted %r" % (payload,))


def test_strict_json_rejects_duplicate_object_keys():
    """P6: last-key-wins JSON would let different parsers disagree."""
    message = _json_denial('{"a": 1, "a": 2}')
    assert "duplicate JSON object key" in message


def test_strict_json_rejects_non_finite_constants():
    """P6: NaN/Infinity are not canonical JSON."""
    for token in ("NaN", "Infinity", "-Infinity"):
        message = _json_denial('{"a": ' + token + '}')
        assert "non-finite" in message


def test_strict_json_rejects_numeric_overflow():
    """P6/F3: 1e999 overflows to inf, which is not canonical JSON either."""
    message = _json_denial('{"a": 1e999}')
    assert "non-finite" in message


def test_strict_json_rejects_lone_surrogate():
    """P6: lone surrogates cannot be encoded as UTF-8 authority text."""
    message = _json_denial('{"a": "\\ud800"}')
    assert "lone surrogate" in message


def test_strict_json_rejects_non_utf8_bytes():
    """P6: invalid UTF-8 is a DENY, not an uncaught UnicodeDecodeError."""
    message = _json_denial(b'{"a": "\xff"}')
    assert "not valid UTF-8" in message


def test_strict_json_rejects_oversized_document():
    """P6: optional 1 MiB ceiling keeps authority input bounded."""
    payload = '{"a": "' + ("x" * ((1 << 20) + 1)) + '"}'
    message = _json_denial(payload)
    assert "exceeds 1 MiB" in message


def test_strict_json_still_parses_canonical_documents():
    """P6 control: every legitimately published authority shape stays valid."""
    resolver = load_embedded_resolver()
    assert resolver["load_json"](b'{"a": [1, 2], "b": null}',
                                 "synthetic") == {"a": [1, 2], "b": None}
    assert resolver["load_json"]('{"a": "\u00e9"}', "synthetic") == {"a": "é"}


# --------------------------------------------------------------------------
# P5 - candidate content safety and per-record failure isolation
# --------------------------------------------------------------------------
def test_mutation_gate_denies_conflict_markers_in_authorized_candidate():
    """P5: an authorized path still must not carry a merge-conflicted blob."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("<<<<<<< HEAD\n=======\n>>>>>>> other\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate content contains conflict markers" in err
    assert rc != 0


def test_mutation_gate_denies_staged_conflict_markers_with_clean_worktree():
    """P5: staged content is what a commit records, so it is inspected too."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("<<<<<<< HEAD\n=======\n>>>>>>> other\n")
    run(repo, "add", "--", path)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("clean worktree\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate content contains conflict markers" in err
    assert rc != 0


def test_mutation_gate_denies_committed_conflict_markers_with_clean_index():
    """P5/F1: HEAD is a commit candidate even when index and worktree are clean."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("<<<<<<< HEAD\n=======\n>>>>>>> other\n")
    run(repo, "commit", "-qam", "poisoned source")
    run(repo, "checkout", "-q", "HEAD~1", "--", path)
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate content contains conflict markers" in err
    assert rc != 0


def test_mutation_gate_denies_binary_authorized_candidate():
    """P5: a NUL-bearing blob is not admissible source."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "wb") as fh:
        fh.write(b"before\x00after\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate content is binary" in err
    assert rc != 0


def test_mutation_gate_denies_oversized_authorized_candidate():
    """P5: candidate content is size-capped at one MiB."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "wb") as fh:
        fh.write(b"x" * ((1 << 20) + 1))
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate exceeds 1 MiB" in err
    assert rc != 0


def test_mutation_gate_denies_symlink_crossing_write_domain():
    """P5: an in-repo symlink to an unauthorized path is not a source write."""
    repo, path, _ = mutation_fixture()
    full = os.path.join(repo, path)
    os.remove(full)
    os.symlink("../../scripts/verify-workspace.sh", full)
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate symlink crosses the write domain" in err
    assert rc != 0


def test_mutation_gate_denies_paths_outside_empty_narrowing_lists():
    """P4/F4: present-but-empty product/test paths must narrow to nothing."""
    repo, path, _ = mutation_fixture(product_paths=[], test_paths=[])
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("clean candidate\n")
    rc, out, err = run_script(repo)
    assert "status=UNAUTHORIZED" in out
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert rc != 0


def test_mutation_gate_denies_symlink_escaping_repository():
    """P5: a symlink target outside the repository is never a source write."""
    repo, path, _ = mutation_fixture()
    full = os.path.join(repo, path)
    os.remove(full)
    os.symlink("../../../../outside-target", full)
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "candidate symlink escapes the repository" in err
    assert rc != 0


def test_mutation_gate_allows_clean_regular_candidate():
    """P5 control: clean regular content on an authorized path still PASSes."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("clean candidate\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "unsafe candidate content" not in err


def test_malformed_amendment_does_not_hide_later_records():
    """P5/X1: per-amendment isolation reports every broken record, not one."""
    repo = make_repo()
    build_authority(
        repo, amendments=3,
        amendment_entry_overrides={
            1: {"record_blob_sha": "4" * 40},
            2: {"record_id": "some-other-amendment-id"},
        })
    rc, out, err = run_script(repo)
    combined = out + err
    assert "authority amendment records denied: 2" in combined
    assert "amendment 2" in combined
    assert "amendment 3" in combined
    assert rc != 0


def test_post_baseline_source_isolation_reports_all_bad_sources():
    """P5: one bad post-baseline source denies itself without hiding others."""
    resolver = load_embedded_resolver()
    resolver["blob_exists"] = lambda sha: sha != "f" * 40
    resolver["blob_text"] = lambda _sha: b'{"values": ["src/a.py"]}'
    record = {"historical_source_presence": {"post_baseline_authority_sources": [
        {"source_id": "BAD",
         "observed_src_paths_beyond_baseline": ["src/b.py"],
         "recorded_write_domain_citation": {
             "blob_sha": "f" * 40, "json_pointer": "/values",
             "values_verbatim": ["src/b.py"]}},
        {"source_id": "GOOD",
         "observed_src_paths_beyond_baseline": ["src/a.py"],
         "recorded_write_domain_citation": {
             "blob_sha": "a" * 40, "json_pointer": "/values",
             "values_verbatim": ["src/a.py"]}},
    ]}}
    try:
        resolver["post_baseline_authorized_paths"](record)
    except resolver["Deny"] as exc:
        message = str(exc)
    else:
        raise AssertionError("a malformed post-baseline source was accepted")
    assert "post-baseline authority sources denied: 1" in message
    assert "source 1" in message and "source 2" not in message


def test_post_baseline_source_isolation_control_returns_authorized_paths():
    """P5 control: a valid source still authorizes its exact observed path."""
    resolver = load_embedded_resolver()
    resolver["blob_exists"] = lambda _sha: True
    resolver["blob_text"] = lambda _sha: b'{"values": ["src/a.py"]}'
    record = {"historical_source_presence": {"post_baseline_authority_sources": [
        {"source_id": "GOOD",
         "observed_src_paths_beyond_baseline": ["src/a.py"],
         "recorded_write_domain_citation": {
             "blob_sha": "a" * 40, "json_pointer": "/values",
             "values_verbatim": ["src/a.py"]}},
    ]}}
    assert resolver["post_baseline_authorized_paths"](record) == {"src/a.py"}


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
    """The current real manifest uses ordinals 1 then 2."""
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"}, amendments=2,
                    amend_ordinals=[1, 2])
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("amendment1") and rep.get("amendment2")

def test_secret_scan_ignores_task_names_but_rejects_sk_key_shape():
    """The `sk-` detector must not match the tail of ordinary `task-` text."""
    task_repo = make_repo()
    build_authority(task_repo, baseline_files={"README.md": "r\n"})
    track(task_repo, "docs/task-fixture.md",
          '"path": ".orchestration/area-control/C/ledger/'
          'c05-areaC-review-task-packet-20261007-0002.json"\n'
          "task-implementation-authorization-workspace-verifier\n")
    _, out, err = run_script(task_repo)
    assert "PASS  high-confidence secret scan has no tracked-file matches" in out
    assert "FAIL  high-confidence secret scan matched file(s):" not in (out + err)

    secret_repo = make_repo()
    build_authority(secret_repo, baseline_files={"README.md": "r\n"})
    track(secret_repo, "docs/secret-fixture.md",
          "sk-" + "A" * 24 + "\nOPENAI_API_KEY=sk-" + "B" * 24 + "\n")
    _, out, err = run_script(secret_repo)
    assert "FAIL  high-confidence secret scan matched file(s):" in (out + err)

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
        G0_ROOT, G0_BRANCH, ["src/gate0/new_module.py"], witness_blob=witness)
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
        H_ROOT, H_BRANCH, ["src/vip_fvs/example.py"],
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
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH,
                                      ["src/gate0/new_module.py"],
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
    slot, packet = positive_root_slot(G0_ROOT, G0_BRANCH,
                                      ["src/gate0/in_domain.py"],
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
        D_ROOT, D_BRANCH, ["src/gate3/x.py"],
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
        D_ROOT, D_BRANCH, ["src/gate3/x.py"],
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


ROOT_C = "root-c-wp10-s8-current-write"
ROOT_C_GOAL = "goal-20261022-root-c-wp10-s8-current-write"
ROOT_C_BRANCH = "execution/root-c-wp10-offline-20261021T230116Z-69498"
ROOT_G0_SUCCESSOR = "root-g0-r11-n5-lifecycle-20261022"
ROOT_G0_SUCCESSOR_GOAL = "goal-20261022-g0-r11-n5-lifecycle"
ROOT_G0_SUCCESSOR_BRANCH = "execution/g0-r11-n5-lifecycle-repair-20261022-v1"
ROOT_G0_SUCCESSOR_ALT = "root-g0-r11-r12-alt-successor-20261022"
ROOT_G0_SUCCESSOR_ALT_GOAL = "goal-20261022-g0-r11-r12-alt-successor"
ROOT_G0_SUCCESSOR_ALT_BRANCH = "execution/g0-r11-r12-alt-successor-20261022-v1"
ROOT_GAP_C = "root-g2-gap-c-attempt4-current-write-20261022"
ROOT_GAP_C_GOAL = "goal-20261022-g2-gap-c-attempt4-current-write"
ROOT_GAP_C_BRANCH = "execution/g2-gap-c-attempt4-20261022-v1"
ROOT_GAP_D = "root-g2-gap-d-reason-provenance-20261022"
ROOT_GAP_D_GOAL = "goal-20261022-g2-gap-d-reason-provenance"
ROOT_GAP_D_BRANCH = "execution/g2-gap-d-reason-provenance-successor-20261022-v1"


def _current_write_transfer_fixture(
    old_identity, new_identity, exact_path, *, transfer_overrides=None,
    baseline_files=None, sources=None, transfer_previous=None, transfer_repeat=False,
    transfer_owner_authorized=True, transfer_owner_missing=False,
    include_predecessor_record_root=True,
    successor_domains=None, second_successor_identity=None,
    second_transfer_path=None, second_successor_domains=None,
    third_transfer_predecessor_identity=None, third_transfer_paths=None,
    predecessor_domains=None, transfer_paths=None,
    track_exact=True,
):
    old_root, old_goal, old_branch = old_identity
    new_root, new_goal, new_branch = new_identity
    repo = make_repo()
    expansion_path = f"{AUTH_DIR}/transfer-expansion.json"
    old_slot = {
        "root_id": old_root, "root_branch": old_branch, "goal_id": old_goal,
    }
    old_packet = {
        "schema_version": PACKET_SCHEMA, "root_id": old_root,
        "root_branch": old_branch, "goal_id": old_goal, "goal_dir": old_goal,
        "exclusive_write_paths_or_domains": list(predecessor_domains or (
            [exact_path, second_transfer_path]
            if second_transfer_path else [exact_path]
        )),
        "authorized_by_owner_on": "2026-10-22",
        "authorization_ref": expansion_path,
    }
    new_slot = {
        "root_id": new_root, "root_branch": new_branch, "goal_id": new_goal,
    }
    new_packet = {
        "schema_version": PACKET_SCHEMA, "root_id": new_root,
        "root_branch": new_branch, "goal_id": new_goal, "goal_dir": new_goal,
        "exclusive_write_paths_or_domains": list(successor_domains or [exact_path]),
        "authorized_by_owner_on": "2026-10-22",
        "authorization_ref": expansion_path,
    }
    transfer = {
        "schema_version": "portfolio-current-write-transfer.v1",
        "record_type": "OWNER_AUTHORIZED_CURRENT_WRITE_TRANSFER",
        "effective_scope": "PROSPECTIVE_CURRENT_WRITE_ONLY",
        "sequence": 1,
        "previous_transfer_record_blob_sha": transfer_previous,
        "owner_authorization": {
            "decision_id": "owner-directive-2026-10-22-four-gate-engineering",
            "prospective": True,
        },
        "predecessor": {
            "root_id": old_root, "goal_id": old_goal, "branch": old_branch,
        },
        "successor": {
            "root_id": new_root, "goal_id": new_goal, "branch": new_branch,
        },
        "write_paths": list(transfer_paths or [exact_path]),
    }
    transfer.update(transfer_overrides or {})
    if transfer_owner_missing:
        transfer.pop("owner_authorization", None)
    transfers = [transfer]
    if transfer_repeat:
        repeated = dict(transfer)
        repeated["sequence"] = 2
        repeated["previous_transfer_record_blob_sha"] = "__PREVIOUS_TRANSFER_BLOB__"
        if second_successor_identity:
            alt_root, alt_goal, alt_branch = second_successor_identity
            repeated["successor"] = {
                "root_id": alt_root, "goal_id": alt_goal, "branch": alt_branch,
            }
        if second_transfer_path:
            repeated["write_paths"] = [second_transfer_path]
        transfers.append(repeated)
    if third_transfer_predecessor_identity:
        repeated = dict(transfer)
        repeated["sequence"] = 3
        repeated["previous_transfer_record_blob_sha"] = "__PREVIOUS_TRANSFER_BLOB__"
        prior_root, prior_goal, prior_branch = third_transfer_predecessor_identity
        repeated["predecessor"] = {
            "root_id": prior_root, "goal_id": prior_goal, "branch": prior_branch,
        }
        if second_successor_identity:
            alt_root, alt_goal, alt_branch = second_successor_identity
            repeated["successor"] = {
                "root_id": alt_root, "goal_id": alt_goal, "branch": alt_branch,
            }
        repeated["write_paths"] = list(third_transfer_paths or [])
        transfers.append(repeated)
    successor_slots = [new_slot]
    successor_packets = {new_root: new_packet}
    successor_authorities = [
        {"root_id": new_root, "implementation_authorized": True},
    ]
    successor_expansion_roots = [
        {"root_id": new_root, "branch": new_branch, "goal_id": new_goal},
    ]
    if second_successor_identity:
        alt_root, alt_goal, alt_branch = second_successor_identity
        alt_packet = {
            "schema_version": PACKET_SCHEMA, "root_id": alt_root,
            "root_branch": alt_branch, "goal_id": alt_goal,
            "goal_dir": alt_goal,
            "exclusive_write_paths_or_domains": list(
                second_successor_domains or [second_transfer_path or exact_path]),
            "authorized_by_owner_on": "2026-10-22",
            "authorization_ref": expansion_path,
        }
        successor_slots.append({
            "root_id": alt_root, "root_branch": alt_branch, "goal_id": alt_goal,
        })
        successor_packets[alt_root] = alt_packet
        successor_authorities.append({
            "root_id": alt_root, "implementation_authorized": True,
        })
        successor_expansion_roots.append({
            "root_id": alt_root, "branch": alt_branch, "goal_id": alt_goal,
        })
    build_authority(
        repo, baseline_files=baseline_files or {"README.md": "r\n"},
        sources=sources,
        root_slots=[old_slot, *successor_slots],
        task_packets={old_root: old_packet, **successor_packets},
        current_authority_roots=[
            *([{"root_id": old_root, "implementation_authorized": True}]
              if include_predecessor_record_root else []),
            *successor_authorities,
        ],
        amendments=len(transfers),
        amend_status=STATUS_OK if transfer_owner_authorized else "NOT_OWNER_AUTHORIZED",
        current_write_transfers=transfers,
        extra_files={expansion_path: {
            "schema_version": EXPANSION_SCHEMA,
            "record_type": EXPANSION_TYPE,
            "portfolio_id": EXPANSION_PORTFOLIO,
            "roots": [
                {"root_id": old_root, "branch": old_branch, "goal_id": old_goal},
                *successor_expansion_roots,
            ],
        }},
    )
    if track_exact:
        track(repo, exact_path)
    return repo


def _source_dependency_fixture(*, dependency_root_id=None, dependency_branch_ref=None,
                              dependency_blob=None, bind_candidate=True,
                              dependency_entries=None, duplicate_owner_goal=None,
                              dependency_packet_goal=None, dependency_path=None,
                              current_domains=None, dependency_domains=None):
    """Build a task branch that consumes an exact source from an authorized
    dependency candidate without owning that source path for writes."""
    repo = make_repo()
    dependency_root = "root-g1-three-arm-harness-cli"
    dependency_goal = "goal-20261022-g1-three-arm-harness-cli"
    dependency_branch = "execution/g1-three-arm-harness-cli-20261022-v1"
    current_root = "root-g1-b17-sample-plan-validation-20261022"
    current_goal = "goal-20261022-g1-b17-sample-plan-validation"
    current_branch = "execution/g1-b17-sample-plan-validation-20261022-v1"
    dependency_path = dependency_path or "src/gate1/three_arm_compat.py"
    current_path = "src/gate1/sample_plan.py"

    track(repo, dependency_path, "def accepted_dependency(): return True\n")
    run(repo, "commit", "-q", "-m", "authorized dependency source")
    dependency_commit = must(repo, "rev-parse", "HEAD")
    run(repo, "branch", dependency_branch, dependency_commit)
    run(repo, "checkout", "-q", "-b", current_branch, dependency_commit)
    track(repo, current_path, "def current_task_source(): return True\n")
    run(repo, "commit", "-q", "-m", "current task source")
    exact_dependency_blob = must(repo, "rev-parse", f"{dependency_commit}:{dependency_path}")

    expansion_path = f"{AUTH_DIR}/dependency-expansion.json"
    dep_slot, dep_packet = positive_root_slot(
        dependency_root, dependency_branch,
        dependency_domains or [dependency_path],
        owner_on="2026-10-22", authorization_ref=expansion_path)
    dep_slot["goal_id"] = dependency_goal
    dep_packet.update({"goal_id": dependency_goal, "goal_dir": dependency_goal})
    if dependency_packet_goal is not None:
        dep_packet["goal_id"] = dependency_packet_goal
    current_slot, current_packet = positive_root_slot(
        current_root, current_branch, current_domains or [current_path],
        owner_on="2026-10-22", authorization_ref=expansion_path)
    current_slot["goal_id"] = current_goal
    current_packet.update({
        "goal_id": current_goal,
        "goal_dir": current_goal,
        "dependencies": (dependency_entries if dependency_entries is not None else
                         ([{"candidate_sha": dependency_commit}]
                          if bind_candidate else [])),
        "source_dependency_refs": [{
            "candidate_sha": dependency_commit,
            "root_id": dependency_root_id or dependency_root,
            "goal_id": dependency_goal,
            "branch": dependency_branch,
            "paths": [{"path": dependency_path,
                       "blob_sha": exact_dependency_blob}],
        }],
    })
    if dependency_root_id is not None:
        current_packet["source_dependency_refs"][0]["root_id"] = dependency_root_id
    if dependency_branch_ref is not None:
        current_packet["source_dependency_refs"][0]["branch"] = dependency_branch_ref
    if dependency_blob is not None:
        current_packet["source_dependency_refs"][0]["paths"][0]["blob_sha"] = dependency_blob
    root_slots = [dep_slot, current_slot]
    if duplicate_owner_goal is not None:
        duplicate_slot = dict(dep_slot)
        duplicate_slot["goal_id"] = duplicate_owner_goal
        root_slots.insert(1, duplicate_slot)
    build_authority(
        repo, baseline_files={"README.md": "baseline\n"},
        root_slots=root_slots,
        task_packets={dependency_root: dep_packet, current_root: current_packet},
        current_authority_roots=[
            {"root_id": dependency_root, "implementation_authorized": True},
            {"root_id": current_root, "implementation_authorized": True},
        ],
        extra_files={expansion_path: {
            "schema_version": EXPANSION_SCHEMA,
            "record_type": EXPANSION_TYPE,
            "portfolio_id": EXPANSION_PORTFOLIO,
            "roots": [
                {"root_id": dependency_root, "branch": dependency_branch,
                 "goal_id": dependency_goal},
                {"root_id": current_root, "branch": current_branch,
                 "goal_id": current_goal},
            ],
        }},
    )
    return repo, dependency_path, current_path


def test_exact_authorized_dependency_source_is_not_current_write():
    repo, dependency_path, current_path = _source_dependency_fixture()
    rc, out, err = run_script(repo)
    observed = classes(out)
    assert observed[current_path] == "AUTHORIZED_CURRENT"
    assert observed[dependency_path] == "AUTHORIZED_DEPENDENCY"
    assert parse_report(out)["unauthorized-count"] == "0"


def test_exact_file_write_grant_denies_descendants_and_lookalike_siblings():
    exact_path = "src/gate0/module.py"
    sibling = exact_path + ".bak"

    def make_exact_file_grant_repo():
        repo = make_repo()
        witness = write_blob(repo, "owner implementation authorization\n")
        slot, packet = positive_root_slot(
            G0_ROOT, G0_BRANCH, [exact_path], witness_blob=witness)
        packet["goal_dir"] = goal_dir_for(G0_ROOT)
        build_authority(
            repo, baseline_files={"README.md": "r\n"},
            root_slots=[slot], task_packets={G0_ROOT: packet},
            process_index_blob={"gate0_rev18_authority": [
                {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
        )
        return repo

    exact_repo = make_exact_file_grant_repo()
    track(exact_repo, exact_path)
    track(exact_repo, sibling)
    run(exact_repo, "checkout", "-q", "-b", G0_BRANCH)
    _, exact_out, _ = run_script(exact_repo)
    exact_classes = classes(exact_out)
    assert exact_classes[exact_path] == "AUTHORIZED_CURRENT"
    assert exact_classes[sibling] == "UNAUTHORIZED"

    descendant_repo = make_exact_file_grant_repo()
    descendant = exact_path + "/child.py"
    track(descendant_repo, descendant)
    run(descendant_repo, "checkout", "-q", "-b", G0_BRANCH)
    _, descendant_out, _ = run_script(descendant_repo)
    assert classes(descendant_out)[descendant] == "UNAUTHORIZED"


def test_source_dependency_child_is_not_admitted_by_parent_file_prefix():
    dependency_path = "src/gate1/three_arm_compat.py/child.py"
    parent_file_path = "src/gate1/three_arm_compat.py"
    current_path = "src/gate1/sample_plan.py"
    repo, _, _ = _source_dependency_fixture(
        dependency_path=dependency_path,
        current_domains=[current_path, parent_file_path],
    )
    sibling_path = current_path + "_sibling.py"
    track(repo, sibling_path)
    _, out, _ = run_script(repo)
    observed = classes(out)
    assert observed[current_path] == "AUTHORIZED_CURRENT"
    assert observed[dependency_path] == "AUTHORIZED_DEPENDENCY"
    assert observed[sibling_path] == "UNAUTHORIZED"


def test_dependency_owner_exact_file_grant_cannot_admit_child_source():
    parent_file_path = "src/gate1/three_arm_compat.py"
    dependency_path = parent_file_path + "/child.py"
    repo, _, _ = _source_dependency_fixture(
        dependency_path=dependency_path,
        dependency_domains=[parent_file_path],
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency owner is not authorized for exact path" in (out + err)


def test_plain_directory_domain_is_an_exact_literal_not_recursive():
    repo = make_repo()
    witness = write_blob(repo, "owner implementation authorization\n")
    slot, packet = positive_root_slot(
        G0_ROOT, G0_BRANCH, ["src/gate0"], witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    track(repo, "src/gate0/module.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    _, out, _ = run_script(repo)
    assert classes(out)["src/gate0/module.py"] == "UNAUTHORIZED"


def test_recursive_current_domain_is_malformed_and_denies_descendants():
    repo = make_repo()
    witness = write_blob(repo, "owner implementation authorization\n")
    slot, packet = positive_root_slot(
        G0_ROOT, G0_BRANCH, ["src/gate0/**"], witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    track(repo, "src/gate0/module.py")
    track(repo, "src/gate00/neighbor.py")
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    rc, out, err = run_script(repo)
    observed = classes(out)
    assert observed["src/gate0/module.py"] == "UNAUTHORIZED"
    assert observed["src/gate00/neighbor.py"] == "UNAUTHORIZED"
    assert rc != 0


def test_malformed_current_domains_fail_closed():
    malformed = [
        "src/gate0/",
        "src/gate0//module.py",
        "src/gate0/module.py/**/child.py",
        "src/gate0/*/module.py",
        "src/gate0/module.py if justified",
        "src/gate0/**",
    ]
    for domain in malformed:
        repo = make_repo()
        witness = write_blob(repo, "owner implementation authorization\n")
        slot, packet = positive_root_slot(
            G0_ROOT, G0_BRANCH, [domain], witness_blob=witness)
        packet["goal_dir"] = goal_dir_for(G0_ROOT)
        build_authority(
            repo, baseline_files={"README.md": "r\n"},
            root_slots=[slot], task_packets={G0_ROOT: packet},
            process_index_blob={"gate0_rev18_authority": [
                {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
        )
        track(repo, "src/gate0/module.py")
        run(repo, "checkout", "-q", "-b", G0_BRANCH)
        _, out, _ = run_script(repo)
        assert classes(out)["src/gate0/module.py"] == "UNAUTHORIZED", domain

    duplicate_domain = "src/gate0/module.py"
    repo = make_repo()
    witness = write_blob(repo, "owner implementation authorization\n")
    slot, packet = positive_root_slot(
        G0_ROOT, G0_BRANCH, [duplicate_domain, duplicate_domain], witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    track(repo, duplicate_domain)
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    _, out, _ = run_script(repo)
    assert classes(out)[duplicate_domain] == "UNAUTHORIZED"


def test_resolver_rejects_recursive_current_write_domain():
    resolver = load_embedded_resolver()
    try:
        resolver["_validated_current_write_domains"](["src/gate0/**"])
    except resolver["Deny"] as exc:
        assert "current write domain is malformed" in str(exc)
    else:
        raise AssertionError("recursive current write domain was accepted")


def test_resolver_bare_file_domain_matches_only_its_exact_path():
    resolver = load_embedded_resolver()
    domains = resolver["_validated_current_write_domains"](
        ["src/gate0/module.py"])
    matches = resolver["_current_write_domain_matches"]
    assert matches("src/gate0/module.py", domains)
    assert not matches("src/gate0/module.py/child.py", domains)
    assert not matches("src/gate0/module2.py", domains)


def test_historical_bare_file_citation_does_not_match_descendant():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_EXACT_FILE", ["src/a.py/x.py"], ["src/a.py"])])
    track(repo, "src/a.py/x.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/a.py/x.py"] == "UNAUTHORIZED"
    assert "historical write-domain citation is malformed" not in out + err


def test_historical_conditional_citation_does_not_grant():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "r\n"},
                    sources=[post_baseline_source(
                        "ROOT_CONDITIONAL", ["src/gate1/x.py"],
                        ["src/gate1/** if justified"])])
    resolver = load_embedded_resolver()
    assert resolver["_domain_matches"](
        "src/gate1/x.py", "src/gate1/** if justified") is False
    track(repo, "src/gate1/x.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate1/x.py"] == "UNAUTHORIZED"
    assert "historical write-domain citation is malformed" not in out + err


def test_product_paths_narrow_current_write_admission():
    a_path = "src/gate0/a.py"
    b_path = "src/gate0/b.py"
    repo = make_repo()
    witness = write_blob(repo, "owner implementation authorization\n")
    slot, packet = positive_root_slot(
        G0_ROOT, G0_BRANCH, [a_path, b_path], witness_blob=witness)
    packet["goal_dir"] = goal_dir_for(G0_ROOT)
    packet["product_paths"] = [a_path]
    build_authority(
        repo, baseline_files={"README.md": "r\n"},
        root_slots=[slot], task_packets={G0_ROOT: packet},
        process_index_blob={"gate0_rev18_authority": [
            {"role": "OWNER_IMPLEMENTATION_AUTHORIZATION", "blob_sha": witness}]},
    )
    track(repo, a_path)
    track(repo, b_path)
    run(repo, "checkout", "-q", "-b", G0_BRANCH)
    _, out, _ = run_script(repo)
    observed = classes(out)
    assert observed[a_path] == "AUTHORIZED_CURRENT"
    assert observed[b_path] == "UNAUTHORIZED"


def test_exact_transfer_does_not_restore_descendant_write_authority():
    path = "src/gate2/verify.py"
    child = path + "/child.py"
    repo = _current_write_transfer_fixture(
        (ROOT_GAP_C, ROOT_GAP_C_GOAL, ROOT_GAP_C_BRANCH),
        (ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        path,
        predecessor_domains=[path],
        successor_domains=[path],
        transfer_paths=[path],
        track_exact=False,
    )
    track(repo, child)
    _, out, _ = _run_transfer_fixture(repo, ROOT_GAP_D_BRANCH)
    assert classes(out)[child] == "UNAUTHORIZED"
    _, old_out, _ = _run_transfer_fixture(repo, ROOT_GAP_C_BRANCH)
    assert classes(old_out)[child] == "UNAUTHORIZED"


def test_dependency_source_with_wrong_owner_is_denied():
    repo, dependency_path, _ = _source_dependency_fixture(
        dependency_root_id="root-forged")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency owner identity is unresolved" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def test_dependency_source_on_wrong_branch_is_denied():
    repo, dependency_path, _ = _source_dependency_fixture(
        dependency_branch_ref="execution/other-root-branch")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency candidate is not on its bound branch" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def test_dependency_source_with_wrong_blob_is_denied():
    repo, dependency_path, _ = _source_dependency_fixture(
        dependency_blob="0" * 40)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert classes(out)[dependency_path] == "UNAUTHORIZED"
    assert parse_report(out)["unauthorized-count"] == "1"


def test_dependency_candidate_must_be_declared_by_task():
    repo, dependency_path, _ = _source_dependency_fixture(bind_candidate=False)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency ref identity is incomplete or unbound" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def test_malformed_dependency_entries_fail_closed():
    repo, dependency_path, _ = _source_dependency_fixture(
        dependency_entries=[{"candidate_sha": "0" * 40}, "malformed"])
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency list contains malformed entries" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def test_dependency_owner_goal_must_be_unique_and_packet_bound():
    repo, dependency_path, _ = _source_dependency_fixture(
        duplicate_owner_goal="goal-20261022-g1-three-arm-harness-cli")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency owner identity is ambiguous" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def test_dependency_owner_packet_goal_must_match_owner_slot():
    repo, dependency_path, _ = _source_dependency_fixture(
        dependency_packet_goal="goal-forged-packet")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "source dependency owner task packet identity is invalid" in (out + err)
    assert "AUTHORIZED_DEPENDENCY" not in out


def _run_transfer_fixture(repo, branch):
    run(repo, "checkout", "-q", "-b", branch)
    return run_script(repo)


def test_prospective_transfer_denies_retired_root_c_wp10_writer():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    assert classes(out)["src/gate0/feasibility/macos_stage_b_evidence_s8.py"] == "UNAUTHORIZED"


def test_owner_expansion_predecessor_without_base_root_entry_transfers_exact_overlap():
    path = "src/gate0/feasibility/macos_stage_b_evidence_s8.py"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        path,
        include_predecessor_record_root=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert classes(out)[path] == "AUTHORIZED_CURRENT"
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    assert classes(out)[path] == "UNAUTHORIZED"


def test_prospective_transfer_denies_retired_gap_c_writer():
    repo = _current_write_transfer_fixture(
        (ROOT_GAP_C, ROOT_GAP_C_GOAL, ROOT_GAP_C_BRANCH),
        (ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        "src/gate2/verify.py",
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_GAP_C_BRANCH)
    assert classes(out)["src/gate2/verify.py"] == "UNAUTHORIZED"


def test_transfer_allows_exact_successor_root_goal_branch_and_path():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert classes(out)["src/gate0/feasibility/macos_stage_b_evidence_s8.py"] == "AUTHORIZED_CURRENT"


def test_transfer_overlap_accepts_exact_predecessor_orchestration_ownership_only():
    path = "tests/scripts/test_verify_workspace_source_authorization.py"
    predecessor_admin_path = (
        ".orchestration/software-architecture-completion-20261023/receipts/receipt.json"
    )
    repo = _current_write_transfer_fixture(
        ("root-prior-test-owner", "goal-prior-test-owner", "execution/prior-test-owner"),
        ("root-current-test-owner", "goal-current-test-owner", "execution/current-test-owner"),
        path,
        predecessor_domains=[path, predecessor_admin_path],
        successor_domains=[path],
        transfer_paths=[path],
    )
    unrelated_source = "src/gate0/not-authorized.py"
    track(repo, unrelated_source)
    _, out, _ = _run_transfer_fixture(repo, "execution/current-test-owner")
    assert "SOURCE-AUTH DENY" not in out
    assert classes(out)[unrelated_source] == "UNAUTHORIZED"
    assert predecessor_admin_path not in out


def test_transfer_overlap_rejects_wildcard_predecessor_orchestration_ownership():
    path = "tests/scripts/test_verify_workspace_source_authorization.py"
    repo = _current_write_transfer_fixture(
        ("root-prior-test-owner", "goal-prior-test-owner", "execution/prior-test-owner"),
        ("root-current-test-owner", "goal-current-test-owner", "execution/current-test-owner"),
        path,
        predecessor_domains=[path, ".orchestration/**"],
        successor_domains=[path],
        transfer_paths=[path],
    )
    _, out, _ = _run_transfer_fixture(repo, "execution/current-test-owner")
    assert "SOURCE-AUTH DENY" in out
    assert "current-write transfer predecessor domain is malformed" in out


def test_owner_witness_accepts_exact_scoped_legacy_test_authorization():
    resolver = load_embedded_resolver()
    slot = {
        "root_id": "root-legacy-test",
        "goal_id": "goal-legacy-test",
        "root_branch": "execution/legacy-test",
    }
    record = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "status": "OWNER_AUTHORIZED",
        "root_id": slot["root_id"],
        "goal_id": slot["goal_id"],
        "root_branch": slot["root_branch"],
        "authorization_flags": {
            "TEST_ONLY_REMEDIATION_AUTHORIZED": True,
            "VERIFIER_SCRIPT_MUTATION_AUTHORIZED": False,
        },
        "exact_write_paths": [
            "tests/scripts/test_verify_workspace_source_authorization.py",
            "scripts/verify-workspace.sh",
            ".orchestration/legacy-goal/receipt.json",
        ],
    }
    assert resolver["_expansion_authorizes"](
        record, slot,
        required_path="tests/scripts/test_verify_workspace_source_authorization.py",
    )
    assert not resolver["_expansion_authorizes"](
        record, slot, required_path="scripts/verify-workspace.sh")


def test_owner_witness_rejects_wildcard_legacy_test_authorization():
    resolver = load_embedded_resolver()
    slot = {
        "root_id": "root-legacy-test",
        "goal_id": "goal-legacy-test",
        "root_branch": "execution/legacy-test",
    }
    record = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "status": "OWNER_AUTHORIZED",
        "root_id": slot["root_id"],
        "goal_id": slot["goal_id"],
        "root_branch": slot["root_branch"],
        "authorization_flags": {
            "TEST_ONLY_REMEDIATION_AUTHORIZED": True,
            "VERIFIER_SCRIPT_MUTATION_AUTHORIZED": False,
        },
        "exact_write_paths": ["tests/scripts/**"],
    }
    assert not resolver["_expansion_authorizes"](
        record, slot,
        required_path="tests/scripts/test_verify_workspace_source_authorization.py",
    )


def test_successor_packet_authorizes_its_full_domain_beyond_overlap_paths():
    additional = "src/gate0/feasibility/macos_stage_b_evidence_boundary.py"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        successor_domains=[
            "src/gate0/feasibility/macos_stage_b_evidence_s8.py", additional,
        ],
    )
    track(repo, additional)
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    result = classes(out)
    assert result["src/gate0/feasibility/macos_stage_b_evidence_s8.py"] == "AUTHORIZED_CURRENT"
    assert result[additional] == "AUTHORIZED_CURRENT"


def test_transfer_wrong_successor_branch_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"successor": {
            "root_id": ROOT_G0_SUCCESSOR, "goal_id": ROOT_G0_SUCCESSOR_GOAL,
            "branch": "execution/some-other-branch",
        }},
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_wrong_successor_root_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"successor": {
            "root_id": "root-forged", "goal_id": ROOT_G0_SUCCESSOR_GOAL,
            "branch": ROOT_G0_SUCCESSOR_BRANCH,
        }},
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_owner_expansion_transfer_wrong_predecessor_root_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"predecessor": {
            "root_id": "root-forged-predecessor", "goal_id": ROOT_C_GOAL,
            "branch": ROOT_C_BRANCH,
        }},
        include_predecessor_record_root=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_wrong_exact_path_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"write_paths": ["src/gate0/feasibility/other.py"]},
        include_predecessor_record_root=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_noncanonical_paths_deny():
    malformed_paths = [
        "src//gate0/file.py", "src/gate0/./file.py",
        "src/gate0/../file.py", "src\\gate0\\file.py",
    ]
    for malformed_path in malformed_paths:
        repo = _current_write_transfer_fixture(
            (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
            (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
            "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
            transfer_overrides={"write_paths": [malformed_path]},
        )
        _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
        assert "SOURCE-AUTH DENY" in out, malformed_path

    conditional_predecessor = "src/gate0/** if justified"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        predecessor_domains=[conditional_predecessor],
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out, conditional_predecessor


def test_transfer_malformed_or_stale_chain_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"sequence": 2}, transfer_previous="f" * 40,
    )
    _, out, err = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out
    assert "transfer" in (out + err).lower()


def test_transfer_wrong_successor_goal_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"successor": {
            "root_id": ROOT_G0_SUCCESSOR, "goal_id": "goal-forged",
            "branch": ROOT_G0_SUCCESSOR_BRANCH,
        }},
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_wrong_predecessor_branch_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"predecessor": {
            "root_id": ROOT_C, "goal_id": ROOT_C_GOAL,
            "branch": "execution/root-c-wp10-wrong-branch",
        }},
        include_predecessor_record_root=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_wrong_predecessor_goal_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_overrides={"predecessor": {
            "root_id": ROOT_C, "goal_id": "goal-forged-predecessor",
            "branch": ROOT_C_BRANCH,
        }},
        include_predecessor_record_root=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_without_owner_witness_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_owner_missing=True,
    )
    _, out, err = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out
    assert "transfer" in (out + err).lower()


def test_non_owner_authorized_transfer_amendment_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_owner_authorized=False,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_replayed_transfer_pair_denies():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_repeat=True,
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_two_successors_cannot_claim_same_predecessor_path():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_repeat=True,
        second_successor_identity=(ROOT_G0_SUCCESSOR_ALT,
                                   ROOT_G0_SUCCESSOR_ALT_GOAL,
                                   ROOT_G0_SUCCESSOR_ALT_BRANCH),
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_sequential_transfers_allow_only_the_untransferred_exact_residual_paths():
    verify = "src/gate2/verify.py"
    verify_test = "tests/gate2/unit/test_verify.py"
    schema = "schemas/gate2/verification-evidence.v2.json"
    integration_identity = (
        "root-four-gate-synthetic-convergence-20261023",
        "goal-20261023-four-gate-synthetic-convergence",
        "integration/four-gate-synthetic-convergence-20261023-v1",
    )
    repo = _current_write_transfer_fixture(
        (ROOT_GAP_C, ROOT_GAP_C_GOAL, ROOT_GAP_C_BRANCH),
        (ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        verify,
        transfer_repeat=True,
        second_successor_identity=integration_identity,
        second_transfer_path=schema,
        second_successor_domains=[verify, verify_test, schema],
        third_transfer_predecessor_identity=(
            ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        third_transfer_paths=[verify, verify_test],
        predecessor_domains=[verify, verify_test, schema],
        successor_domains=[verify, verify_test],
        transfer_paths=[verify, verify_test],
    )
    track(repo, verify_test, schema)

    _, integration_out, _ = _run_transfer_fixture(repo, integration_identity[2])
    assert "SOURCE-AUTH DENY" not in integration_out
    integration_classes = classes(integration_out)
    assert integration_classes[verify] == "AUTHORIZED_CURRENT"

    _, dependency_out, _ = _run_transfer_fixture(repo, ROOT_GAP_D_BRANCH)
    dependency_classes = classes(dependency_out)
    assert dependency_classes[verify] == "UNAUTHORIZED"

    _, predecessor_out, _ = _run_transfer_fixture(repo, ROOT_GAP_C_BRANCH)
    predecessor_classes = classes(predecessor_out)
    assert predecessor_classes[verify] == "UNAUTHORIZED"


def test_disjoint_successor_claims_allow_only_after_root_wide_retirement():
    first_path = "src/gate0/feasibility/macos_stage_b_evidence_s8.py"
    second_path = "src/gate0/feasibility/macos_stage_b_evidence_boundary.py"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        transfer_repeat=True,
        second_successor_identity=(ROOT_G0_SUCCESSOR_ALT,
                                   ROOT_G0_SUCCESSOR_ALT_GOAL,
                                   ROOT_G0_SUCCESSOR_ALT_BRANCH),
        second_transfer_path=second_path,
        predecessor_domains=[first_path, second_path],
    )
    track(repo, second_path)
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    result = classes(out)
    assert result[first_path] == "AUTHORIZED_CURRENT"
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_ALT_BRANCH)
    result = classes(out)
    assert result[second_path] == "AUTHORIZED_CURRENT"
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    result = classes(out)
    assert result[first_path] == "UNAUTHORIZED"
    assert result[second_path] == "UNAUTHORIZED"


def test_transfer_must_cover_every_exact_shared_predecessor_path():
    omitted = "tests/gate2/unit/test_verify.py"
    repo = _current_write_transfer_fixture(
        (ROOT_GAP_C, ROOT_GAP_C_GOAL, ROOT_GAP_C_BRANCH),
        (ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        "src/gate2/verify.py",
        predecessor_domains=["src/gate2/verify.py", omitted],
        successor_domains=["src/gate2/verify.py", omitted,
                           "schemas/gate2/reason-provenance.v2.json"],
        transfer_paths=["src/gate2/verify.py"],
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_GAP_D_BRANCH)
    assert "SOURCE-AUTH DENY" in out


def test_transfer_can_carve_exact_path_from_exact_predecessor_domains():
    path = "src/gate1/sample_plan_binding.py"
    untouched = "src/gate1/other_module.py"
    repo = _current_write_transfer_fixture(
        ("root-gate1-framework", "goal-20260924-gate1-framework",
         "execution/execution-portfolio-20260924-v1/gate1-framework"),
        ("root-g1-b17-three-arm-plan-binding-20261022",
         "goal-20261022-g1-b17-three-arm-plan-binding",
         "execution/g1-b17-three-arm-plan-binding-20261022-v1"),
        path,
        predecessor_domains=[path, untouched],
        successor_domains=[path],
        transfer_paths=[path],
    )
    track(repo, untouched)

    _, successor_out, _ = _run_transfer_fixture(
        repo, "execution/g1-b17-three-arm-plan-binding-20261022-v1")
    assert "SOURCE-AUTH DENY" not in successor_out
    assert classes(successor_out)[path] == "AUTHORIZED_CURRENT"
    assert classes(successor_out)[untouched] == "UNAUTHORIZED"

    _, predecessor_out, _ = _run_transfer_fixture(
        repo, "execution/execution-portfolio-20260924-v1/gate1-framework")
    assert classes(predecessor_out)[path] == "UNAUTHORIZED"
    assert classes(predecessor_out)[untouched] == "AUTHORIZED_CURRENT"


def test_transfer_still_rejects_wildcard_successor_domain():
    path = "src/gate1/sample_plan_binding.py"
    repo = _current_write_transfer_fixture(
        ("root-gate1-framework", "goal-20260924-gate1-framework",
         "execution/execution-portfolio-20260924-v1/gate1-framework"),
        ("root-g1-b17-three-arm-plan-binding-20261022",
         "goal-20261022-g1-b17-three-arm-plan-binding",
         "execution/g1-b17-three-arm-plan-binding-20261022-v1"),
        path,
        predecessor_domains=[path],
        successor_domains=["src/gate1/**"],
        transfer_paths=[path],
    )
    _, out, _ = _run_transfer_fixture(
        repo, "execution/g1-b17-three-arm-plan-binding-20261022-v1")
    assert "SOURCE-AUTH DENY" in out


def test_owner_draft_transfer_identities_and_exact_overlap_sets():
    s8 = "src/gate0/feasibility/macos_stage_b_evidence_s8.py"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        s8,
        predecessor_domains=[s8],
        successor_domains=[s8, "tests/gate0/unit/test_evidence_s8.py"],
        transfer_paths=[s8],
    )
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert classes(out)[s8] == "AUTHORIZED_CURRENT"
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    assert classes(out)[s8] == "UNAUTHORIZED"

    verify = "src/gate2/verify.py"
    verify_test = "tests/gate2/unit/test_verify.py"
    schema = "schemas/gate2/verification-evidence.v2.json"
    repo = _current_write_transfer_fixture(
        (ROOT_GAP_C, ROOT_GAP_C_GOAL, ROOT_GAP_C_BRANCH),
        (ROOT_GAP_D, ROOT_GAP_D_GOAL, ROOT_GAP_D_BRANCH),
        verify,
        predecessor_domains=[verify, verify_test],
        successor_domains=[verify, verify_test, schema],
        transfer_paths=[verify, verify_test],
    )
    track(repo, verify_test)
    track(repo, schema)
    _, out, _ = _run_transfer_fixture(repo, ROOT_GAP_D_BRANCH)
    result = classes(out)
    assert result[verify] == "AUTHORIZED_CURRENT"
    assert "SOURCE-AUTH DENY" not in out
    _, out, _ = _run_transfer_fixture(repo, ROOT_GAP_C_BRANCH)
    result = classes(out)
    assert result[verify] == "UNAUTHORIZED"
    assert "SOURCE-AUTH DENY" not in out
def test_transfer_does_not_change_historical_presence_classification():
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
        baseline_files={"gate0/legacy.py": "historical\n"},
    )
    track(repo, "src/gate0/legacy.py", "historical\n")
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    assert classes(out)["src/gate0/legacy.py"] == "AUTHORIZED_HISTORICAL"


def test_transfer_does_not_upgrade_historical_path_in_transfer_domain():
    path = "src/gate0/feasibility/macos_stage_b_evidence_s8.py"
    repo = _current_write_transfer_fixture(
        (ROOT_C, ROOT_C_GOAL, ROOT_C_BRANCH),
        (ROOT_G0_SUCCESSOR, ROOT_G0_SUCCESSOR_GOAL, ROOT_G0_SUCCESSOR_BRANCH),
        path,
        sources=[post_baseline_source("HISTORICAL_S8", [path], ["src/gate0/**"])],
    )
    track(repo, path)
    _, out, _ = _run_transfer_fixture(repo, ROOT_G0_SUCCESSOR_BRANCH)
    assert classes(out)[path] == "AUTHORIZED_HISTORICAL"
    _, out, _ = _run_transfer_fixture(repo, ROOT_C_BRANCH)
    assert classes(out)[path] == "AUTHORIZED_HISTORICAL"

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
    """H-P2-3: the REAL manifest and amendment records agree on identity."""
    import subprocess as sp

    ADMIN = "origin/execution/execution-portfolio-20260924-v1/bootstrap:"

    def real(*args):
        p = sp.run(["git", "-C", REPO_ROOT, *args], capture_output=True, text=True)
        if p.returncode != 0:
            raise AssertionError(f"git {' '.join(args)}: {p.stderr}")
        return p.stdout

    manifest = json.loads(real("show", ADMIN + MANIFEST_REL))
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
        record = json.loads(real("show", ADMIN + entry["record_path"]))
        assert record["record_id"] == entry["record_id"]
        assert record["amendment_ordinal"] == entry["amendment_ordinal"]
        assert (record.get("amends") or {}).get("amended_record_blob_sha") == \
            entry["amends_record_blob_sha"]
    assert seen == list(range(1, len(entries) + 1)), seen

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
    assert "PASS  local branch is main" in combined
    assert "FAIL  local branch is not main" not in combined
    # Each assertion below names a check that must SURVIVE. A generic substring
    # shared by pass and fail text is not acceptable evidence, so every string
    # here is specific to one unrelated check.
    for marker in (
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

    # Recheck the opposite branch state with exact status text. The shared
    # substring "local branch is" occurs in both the PASS and FAIL messages.
    run(repo, "checkout", "-q", "-b", "execution/task-branch-fixture")
    rc, out, err = run_script(repo)
    combined = out + err
    assert "FAIL  local branch is not main" in combined
    assert "PASS  local branch is main" not in combined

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
    resolver = embedded.split("SOURCE-AUTH-PYTHON BEGIN")[1].split(
        "SOURCE-AUTH-PYTHON END")[0]
    # Network-ban breadth must be at least as strict as main (#130): no
    # ls-remote/fetch command token and no `gh repo` invocation may appear in
    # the resolver. The only permitted `fetch` occurrence is the immutable
    # task-packet field name `observed_after_fresh_fetch`; strip that exact
    # token before asserting the ban so a real network call cannot hide
    # behind string formatting.
    normalized = resolver.replace("observed_after_fresh_fetch", "")
    assert "ls-remote" not in normalized
    assert "fetch" not in normalized
    assert not re.search(r"\bgh\s+repo\b", normalized)


def test_mutation_gate_reports_historical_source_edit_without_current_write():
    """Historical source presence must not admit a changed src path."""
    repo = make_repo()
    # The current main verifier permits the Gate-0 directory at the generic
    # boundary. The independent mutation gate must still deny this edit.
    untracked(repo, "src/gate0/example.py", "changed\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=UNKNOWN" in out
    assert rc != 0


def test_mutation_gate_denies_historical_write_without_current_src_domain():
    repo, path, _ = mutation_fixture(domain="scripts/verify-workspace.sh")
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert classes(out)[path] == "AUTHORIZED_HISTORICAL"
    assert (path, "UNAUTHORIZED") in mutation_path_lines(out)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=1" in out
    assert rc != 0


def test_mutation_gate_allows_exact_current_src_domain():
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert classes(out)[path] == "AUTHORIZED_HISTORICAL"
    assert (path, "AUTHORIZED_CURRENT") in mutation_path_lines(out)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=0" in out


def test_mutation_packet_accepts_exact_nested_assigned_writer_schema():
    """The governed packet schema pins assigned_writer through closed nested fields."""
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert (path, "AUTHORIZED_CURRENT") in mutation_path_lines(out)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=0" in out


def test_mutation_packet_rejects_unpinned_nested_assigned_writer_field():
    repo, path, _ = mutation_fixture(unpinned_assigned_writer_field=True)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=UNKNOWN" in out
    assert rc != 0


def test_mutation_packet_rejects_non_string_nested_assigned_writer_field():
    repo, path, _ = mutation_fixture(null_assigned_writer_thread=True)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=UNKNOWN" in out
    assert rc != 0


def test_mutation_gate_includes_ignored_src_but_source_presence_denies_it():
    repo, base_path, _ = mutation_fixture(domain="src/gate0/ignored.py")
    with open(os.path.join(repo, ".gitignore"), "w") as fh:
        fh.write("src/gate0/ignored.py\n")
    ignored = "src/gate0/ignored.py"
    os.makedirs(os.path.dirname(os.path.join(repo, ignored)), exist_ok=True)
    with open(os.path.join(repo, ignored), "w") as fh:
        fh.write("ignored\n")
    rc, out, err = run_script(repo)
    assert (ignored, "AUTHORIZED_CURRENT") in mutation_path_lines(out)
    assert classes(out)[ignored] == "UNAUTHORIZED"
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert rc != 0


def test_mutation_gate_fails_closed_on_base_mismatch():
    repo, path, _ = mutation_fixture(mutation_base_override="0" * 40)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "mutation base is incompatible with the immutable implementation base" in out
    assert rc != 0


def test_mutation_gate_fails_closed_when_base_is_not_ancestor():
    repo, path, _ = mutation_fixture(non_ancestor_base=True)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "mutation base is not an ancestor of the candidate HEAD" in out
    assert rc != 0


def test_mutation_gate_rejects_repointed_origin_main_selection():
    """P1/SNAP-04: the declarative source_ref is resolved, not trusted."""
    repo, path, _ = mutation_fixture()
    empty = empty_tree(repo)
    orphan = must(repo, "commit-tree", empty, "-m", "repointed origin/main")
    run(repo, "update-ref", "refs/remotes/origin/main", orphan)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "mutation-base selection source ref is repointed" in out
    assert rc != 0


def test_mutation_gate_rejects_unresolvable_selection_source_ref():
    repo, path, _ = mutation_fixture()
    run(repo, "update-ref", "-d", "refs/remotes/origin/main")
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "mutation-base selection source ref is not resolvable" in out
    assert rc != 0


def test_clean_non_writer_tree_does_not_claim_write_authority():
    repo = make_repo()
    track(repo, "src/gate0/existing.py", "baseline\n")
    run(repo, "commit", "-q", "-m", "source baseline")
    build_authority(repo, baseline_files={"gate0/existing.py": "baseline\n"})
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH changed-path-count=0" in out
    assert "SOURCE-MUTATION-AUTH write-authority=NONE_NO_MUTATIONS_OBSERVED" in out


def test_no_root_denies_committed_historical_source_change():
    """A committed edit cannot pass only because local layers are clean."""
    repo = make_repo()
    path = "src/gate0/historical.py"
    track(repo, path, "before\n")
    run(repo, "commit", "-q", "-m", "source baseline")
    build_authority(repo, baseline_files={"gate0/historical.py": "before\n"})
    run(repo, "checkout", "-q", "-b", "execution/no-matching-root")
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("committed change\n")
    run(repo, "add", "--", path)
    run(repo, "commit", "-q", "-m", "unauthorized source change")

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=1" in out
    assert (path, "UNAUTHORIZED") in mutation_path_lines(out)
    assert rc != 0


def test_no_root_fails_closed_without_canonical_main_comparison_ref():
    repo = make_repo()
    build_authority(repo, baseline_files={"README.md": "baseline\n"},
                    canonical_main_pin=False)
    run(repo, "update-ref", "-d", "refs/remotes/origin/main")

    rc, out, err = run_script(repo)

    assert "canonical-main comparison base is unavailable" in out
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert rc != 0


def test_no_root_uses_pinned_canonical_main_not_mutable_ref():
    """P1/SNAP-04: a repointed mutable origin/main cannot move the base."""
    repo = make_repo()
    track(repo, "src/gate0/existing.py", "baseline\n")
    run(repo, "commit", "-q", "-m", "source baseline")
    pinned = must(repo, "rev-parse", "HEAD")
    build_authority(repo, baseline_files={"gate0/existing.py": "baseline\n"})
    # Point the mutable tracking ref at an unrelated orphan commit. Admission
    # must keep comparing against the immutable corpus pin, not the live ref.
    empty = empty_tree(repo)
    orphan = must(repo, "commit-tree", empty, "-m", "repointed origin/main")
    run(repo, "update-ref", "refs/remotes/origin/main", orphan)

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert ("SOURCE-MUTATION-AUTH read-only-comparison-base-sha=" + pinned) in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=0" in out
    # A repointed tracking ref may legitimately trip an UNRELATED remote
    # freshness check; admission itself must stay PASS.
    assert "SOURCE-MUTATION-AUTH status=FAIL" not in out


def test_no_root_fails_closed_when_corpus_pin_is_unavailable():
    repo = make_repo()
    build_authority(
        repo,
        baseline_files={"README.md": "baseline\n"},
        canonical_main_pin={"commit_sha": "1" * 40, "tree_sha": "2" * 40},
    )

    rc, out, err = run_script(repo)

    assert "canonical-main comparison base is unavailable" in out
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert rc != 0


def test_wrong_branch_cannot_reuse_current_src_write_domain():
    repo, path, _ = mutation_fixture()
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("after\n")
    run(repo, "checkout", "-q", "-b", "execution/wrong-branch")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "source mutations exist without an exact current root" in out
    assert rc != 0


def test_mutation_inventory_covers_commit_stage_worktree_untracked_rename_and_hostile_names():
    original = "src/gate0/example.py"
    committed = "src/gate0/committed.py"
    staged = "src/gate0/staged.py"
    renamed = "src/gate0/renamed.py"
    names = [
        "src/gate0/space name.py",
        "src/gate0/glob[*].py",
        "src/gate0/-leading.py",
        "src/gate0/line\nbreak.py",
    ]
    symlink = "src/gate0/link.py"
    authorized_domains = [
        original, committed, staged, renamed, symlink,
        "src/gate0/space name.py", "src/gate0/-leading.py",
    ]
    repo, original, _ = mutation_fixture(domain=authorized_domains)
    branch = "execution/mutation-fixture"
    # A committed source change is compared against the immutable base.
    with open(os.path.join(repo, committed), "w") as fh:
        fh.write("committed\n")
    run(repo, "add", "--", committed)
    run(repo, "commit", "-q", "-m", "committed source mutation")
    with open(os.path.join(repo, staged), "w") as fh:
        fh.write("staged-only\n")
    run(repo, "add", "--", staged)
    # Staged and unstaged layers, including the old/new names of a rename.
    with open(os.path.join(repo, original), "w") as fh:
        fh.write("staged\n")
    run(repo, "add", "--", original)
    os.rename(os.path.join(repo, original), os.path.join(repo, renamed))
    for name in names:
        full = os.path.join(repo, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as fh:
            fh.write("synthetic\n")
    os.symlink("../../../../outside-target", os.path.join(repo, symlink))
    rc, out, err = run_script(repo)
    observed = {path for path, _ in mutation_path_lines(out)}
    expected = {committed, staged, original, renamed, symlink, *names}
    assert expected <= observed
    statuses = dict(mutation_path_lines(out))
    assert statuses["src/gate0/glob[*].py"] == "UNAUTHORIZED"
    assert statuses["src/gate0/line\nbreak.py"] == "UNAUTHORIZED"
    denied = {"src/gate0/glob[*].py", "src/gate0/line\nbreak.py"}
    assert all(status == "AUTHORIZED_CURRENT" for path, status in statuses.items()
               if path not in denied)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out


def test_mutation_inventory_rejects_skip_worktree_blind_spot():
    """P2/ADM-11: a skip-worktree bit hides index state; fail closed."""
    repo, path, _ = mutation_fixture()
    run(repo, "update-index", "--skip-worktree", "--", path)

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "source mutation inventory is blind to an index-flag path" in out
    assert "skip-worktree" in out
    assert rc != 0


def test_mutation_inventory_rejects_assume_unchanged_blind_spot():
    """P2/ADM-11: assume-unchanged hides worktree edits from the inventory."""
    repo, path, _ = mutation_fixture()
    run(repo, "update-index", "--assume-unchanged", "--", path)
    with open(os.path.join(repo, path), "w") as fh:
        fh.write("hidden edit\n")

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "source mutation inventory is blind to an index-flag path" in out
    assert "assume-unchanged" in out
    assert rc != 0


def test_mutation_inventory_covers_both_sides_of_a_committed_rename():
    """P2/ADM-11: rename detection must never hide the deleted or added side."""
    repo, path, _ = mutation_fixture()
    destination = "src/gate9/renamed.py"
    os.makedirs(os.path.dirname(os.path.join(repo, destination)), exist_ok=True)
    run(repo, "mv", path, destination)
    run(repo, "commit", "-q", "-m", "committed rename outside the domain")

    rc, out, err = run_script(repo)

    statuses = dict(mutation_path_lines(out))
    # BOTH sides of the rename must be inventoried: the deleted original is
    # evaluated (and stays authorized by its own domain) while the added
    # destination outside the domain is unauthorized.
    assert path in statuses
    assert statuses[destination] == "UNAUTHORIZED"
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=1" in out
    assert rc != 0


def test_mutation_inventory_covers_staged_only_and_worktree_deleted_paths():
    """P2/ADM-11: staged-only additions and worktree deletions are evaluated."""
    repo, path, _ = mutation_fixture()
    staged = "src/gate9/staged.py"
    os.makedirs(os.path.dirname(os.path.join(repo, staged)), exist_ok=True)
    with open(os.path.join(repo, staged), "w") as fh:
        fh.write("staged only\n")
    run(repo, "add", "--", staged)
    os.unlink(os.path.join(repo, path))

    rc, out, err = run_script(repo)

    observed = dict(mutation_path_lines(out))
    assert observed[staged] == "UNAUTHORIZED"
    assert path in observed
    assert rc != 0


def test_ignored_files_outside_src_do_not_regress_clean_checkout():
    """P3/ADM-14: ignored artifacts outside src/ are not admission scope."""
    repo = make_repo()
    track(repo, "src/gate0/existing.py", "baseline\n")
    run(repo, "commit", "-q", "-m", "source baseline")
    build_authority(repo, baseline_files={"gate0/existing.py": "baseline\n"})
    with open(os.path.join(repo, ".gitignore"), "w") as fh:
        fh.write("docs/.DS_Store\n*.pyc\n")
    os.makedirs(os.path.join(repo, "docs"))
    with open(os.path.join(repo, "docs/.DS_Store"), "w") as fh:
        fh.write("ignored\n")
    with open(os.path.join(repo, "tools.pyc"), "w") as fh:
        fh.write("ignored\n")

    rc, out, err = run_script(repo)

    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH changed-path-count=0" in out
    assert "SOURCE-MUTATION-AUTH unauthorized-change-count=0" in out
    assert "unexpected source file exists outside authorized paths" not in err


def test_mutation_inventory_rejects_invalid_utf8_git_path():
    from types import SimpleNamespace

    resolver = load_embedded_resolver()
    resolver["_run_bytes"] = lambda _args: SimpleNamespace(
        returncode=0, stdout=b"src/gate0/invalid-\xff.py\0"
    )
    try:
        resolver["_nul_src_paths"](["synthetic"])
    except resolver["Deny"] as exc:
        assert "not valid UTF-8" in str(exc)
    else:
        raise AssertionError("invalid UTF-8 source path was accepted")


def test_mutation_inventory_fails_closed_on_git_error_or_malformed_output():
    from types import SimpleNamespace

    resolver = load_embedded_resolver()
    for result in (
        SimpleNamespace(returncode=1, stdout=b"", stderr=b"git error"),
        SimpleNamespace(returncode=0, stdout=b"src/gate0/missing-nul.py", stderr=b""),
    ):
        resolver["_run_bytes"] = lambda _args, result=result: result
        try:
            resolver["_nul_src_paths"](["synthetic"])
        except resolver["Deny"]:
            pass
        else:
            raise AssertionError("Git error or malformed path output was accepted")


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
V2_PACKET_SCHEMA_PATH = (
    f"{AUTH_DIR}/schemas/root-h-mutation-task-packet.v2.schema.json"
)
V2_OBSERVATION_SCHEMA_PATH = (
    f"{AUTH_DIR}/schemas/root-h-mutation-base-observation.v1.schema.json"
)
V2_ACCEPTED_SCHEMA_PATH = (
    f"{AUTH_DIR}/schemas/root-h-accepted-mutation-base.v2.schema.json"
)
V2_OWNER_WITNESS_SCHEMA_PATH = (
    f"{AUTH_DIR}/schemas/root-h-owner-decision-witness.v1.schema.json"
)
V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH = (
    f"{AUTH_DIR}/schemas/root-h-owner-decision-witness-registry.v1.schema.json"
)
V2_OBSERVATION_PATH = f"{AUTH_DIR}/root-h-mutation-observation-test.json"
V2_ACCEPTED_PATH = f"{AUTH_DIR}/root-h-accepted-mutation-base-test.json"
V2_OWNER_WITNESS_PATH = f"{AUTH_DIR}/root-h-owner-decision-witness-test.json"
V2_OWNER_WITNESS_REGISTRY_PATH = (
    f"{AUTH_DIR}/root-h-owner-decision-witness-registry-20261023-v1.json"
)
V2_TEST_PATH = "tests/scripts/test_verify_workspace_source_authorization.py"


def _mutation_v2_fixture(observation_type="CANONICAL_REF_SNAPSHOT", *,
                         packet_overrides=None, observation_overrides=None,
                         accepted_record=None, source_domain="src/gate0/new.py",
                         historical_root_base=False, owner_witness=True,
                         witness_overrides=None, issuer_scope_overrides=None,
                         registry_no_owner_acceptance=None):
    """Synthetic v2 authority fixture; it never represents a live acceptance."""
    repo = make_repo()
    track(repo, "src/gate0/base.py", "base\n")
    run(repo, "commit", "-q", "-m", "source snapshot")
    base = must(repo, "rev-parse", "HEAD")
    root_base = (must(repo, "rev-parse", base + "^")
                 if historical_root_base else base)
    tree = must(repo, "rev-parse", base + "^{tree}")
    run(repo, "update-ref", "refs/remotes/origin/main", base)

    root_id = "root-v2-synthetic"
    goal_id = "goal-v2-synthetic"
    branch = "execution/v2-synthetic"
    expansion_path = f"{AUTH_DIR}/root-expansion-v2-synthetic.json"
    expansion = {
        "schema_version": EXPANSION_SCHEMA,
        "record_type": EXPANSION_TYPE,
        "portfolio_id": EXPANSION_PORTFOLIO,
        "roots": [{"root_id": root_id, "goal_id": goal_id,
                   "branch": branch,
                   "exact_write_paths": [source_domain, V2_TEST_PATH]}],
    }
    slot, packet = positive_root_slot(
        root_id, branch, [source_domain, V2_TEST_PATH], owner_on="2026-10-23",
        authorization_ref=expansion_path)
    slot.update({"goal_id": goal_id, "base_sha": base,
                 "mutation_base_sha": base,
                 "implementation_authorized": True,
                 "current_implementation_write_authorized": True,
                 "direct_product_mutation_authorized": True,
                 "exclusive_write_paths_or_domains": [source_domain, V2_TEST_PATH],
                 "historical_source_presence_authorized": False,
                 "canonical_main_integration_authorized": False,
                 "gate_promotion_authorized": False,
                 "wildcard_source_grants_authorized": False})
    slot["root_base_sha"] = root_base
    writer_id = "00000000-0000-4000-8000-000000000001"
    dependency_root = "root-dependency-synthetic"
    dependency_goal = "goal-dependency-synthetic"
    dependency_branch = "execution/dependency-synthetic"
    accepted_blob = None
    witness_blob = None
    witness_record = None
    witness_registry = {
        "schema_version": "root-h-owner-decision-witness-registry.v1",
        "record_type": "ROOT_H_OWNER_DECISION_WITNESS_REGISTRY",
        "registry_id": "synthetic-owner-witness-registry",
        "records": [],
        "no_owner_dependency_acceptance_issued": True,
    }
    witness_schema = {
        "$id": "root-h-owner-decision-witness.v1",
        "type": "object",
        "additionalProperties": False,
        "required": ["record_type", "record_id", "owner_decision_id"],
        "properties": {
            "record_type": {"const": "OWNER_DECISION_WITNESS"},
            "record_id": {"type": "string"},
            "owner_decision_id": {"type": "string"},
        },
    }
    if observation_type == "ACCEPTED_DEPENDENCY_SNAPSHOT" and accepted_record is not None:
        owner_decision_id = "synthetic-owner-decision"
        owner_source_ref = (
            "codex-owner-message:00000000-0000-4000-8000-000000000000"
        )
        owner_source_sha = hashlib.sha256(
            b"synthetic fixture only; no real Owner decision"
        ).hexdigest()
        expansion["authorization_source"] = (
            "Direct Owner Authorization — SYNTHETIC FIXTURE ONLY; no real "
            "dependency acceptance is issued."
        )
        expansion["owner_decision_id"] = owner_decision_id
        expansion["owner_decision_source_ref"] = owner_source_ref
        expansion["owner_decision_source_blob_sha256"] = owner_source_sha
        expansion["owner_decision_scope"] = {
            "decision": "ACCEPTED_AS_MUTATION_BASE",
            "candidate_root_id": dependency_root,
            "candidate_goal_id": dependency_goal,
            "candidate_branch": dependency_branch,
            "candidate_commit_sha": base,
            "candidate_tree_sha": tree,
            "consumer_root_id": root_id,
            "consumer_goal_id": goal_id,
            "consumer_branch": branch,
            "consumer_source_paths": sorted([source_domain, V2_TEST_PATH]),
            "status": "ACTIVE",
        }
        expansion["owner_decision_scope"].update(issuer_scope_overrides or {})
        issuer_blob = write_json_blob(repo, expansion)
        witness_record = {
            "schema_version": "root-h-owner-decision-witness.v1",
            "record_type": "OWNER_DECISION_WITNESS",
            "record_id": "synthetic-owner-witness",
            "owner_decision_id": owner_decision_id,
            "issuer_id": "portfolio-owner",
            "owner_decision_source_ref": owner_source_ref,
            "owner_decision_source_blob_sha256": owner_source_sha,
            "issuer_authority_path": expansion_path,
            "issuer_authority_blob_sha": issuer_blob,
            "decision": "ACCEPTED_AS_MUTATION_BASE",
            "status": "ACTIVE",
            "candidate_root_id": dependency_root,
            "candidate_goal_id": dependency_goal,
            "candidate_branch": dependency_branch,
            "candidate_commit_sha": base,
            "candidate_tree_sha": tree,
            "consumer_root_id": root_id,
            "consumer_goal_id": goal_id,
            "consumer_branch": branch,
            "consumer_source_paths": [source_domain, V2_TEST_PATH],
            "supersedes_record_path": None,
            "supersedes_record_blob_sha": None,
            "revocation_reason": None,
        }
        witness_record.update(witness_overrides or {})
        witness_schema = {
            "$id": "root-h-owner-decision-witness.v1", "type": "object",
            "additionalProperties": False, "required": list(witness_record),
            "properties": {key: {"const": value}
                           for key, value in witness_record.items()},
        }
        if owner_witness:
            witness_blob = write_json_blob(repo, witness_record)
            witness_registry["records"].append({
                "record_id": witness_record["record_id"],
                "record_path": V2_OWNER_WITNESS_PATH,
                "record_blob_sha": witness_blob,
                "owner_decision_id": owner_decision_id,
                "decision": witness_record["decision"],
                "status": witness_record["status"],
                **{key: witness_record[key] for key in (
                    "candidate_root_id", "candidate_goal_id", "candidate_branch",
                    "candidate_commit_sha", "candidate_tree_sha", "consumer_root_id",
                    "consumer_goal_id", "consumer_branch", "consumer_source_paths")},
            })
        accepted_record = {
            "schema_version": "root-h-accepted-mutation-base.v2",
            "record_type": "ACCEPTED_AS_MUTATION_BASE",
            "record_id": "synthetic-owner-acceptance",
            "decision": "ACCEPT",
            "status": "ACTIVE",
            "issuer_id": "portfolio-owner",
            "issuer_decision_ref": owner_decision_id,
            "owner_decision_witness_id": (witness_record["record_id"]
                                           if witness_record else "missing-witness"),
            "owner_decision_witness_path": V2_OWNER_WITNESS_PATH,
            "owner_decision_witness_blob_sha": witness_blob or "0" * 40,
            "recorded_at": "2026-10-23T12:01:00Z",
            "candidate_root_id": dependency_root,
            "candidate_goal_id": dependency_goal,
            "candidate_branch": dependency_branch,
            "candidate_commit_sha": base,
            "candidate_tree_sha": tree,
            "consumer_root_id": root_id,
            "consumer_goal_id": goal_id,
            "consumer_branch": branch,
            "consumer_source_paths": [source_domain, V2_TEST_PATH],
            "supersedes_record_path": None,
            "supersedes_record_blob_sha": None,
            "revocation_reason": None,
            **accepted_record,
        }
        accepted_blob = write_json_blob(repo, accepted_record)
    observation = {
        "schema_version": "root-h-mutation-base-observation.v1",
        "record_type": "ROOT_H_MUTATION_BASE_OBSERVATION",
        "record_id": "obs-record-v2-synthetic",
        "observation_id": "obs-v2-synthetic",
        "observation_type": observation_type,
        "observed_at": "2026-10-23T12:00:00Z",
        "source_ref": "refs/remotes/origin/main",
        "commit_sha": base,
        "tree_sha": tree,
        "issuer_id": "portfolio-worktree-admin",
        "issuer_thread_id": "synthetic-admin",
        "owner_authorization_ref": expansion_path,
        "root_id": root_id,
        "goal_id": goal_id,
        "branch": branch,
        "writer_thread_id": writer_id,
        "writer_worktree": repo,
        "implementation_base_sha": base,
        "mutation_base_sha": base,
        "source_paths": [source_domain, V2_TEST_PATH],
        "status": "PINNED_ACTIVE_OBSERVATION",
    }
    if observation_type == "ACCEPTED_DEPENDENCY_SNAPSHOT":
        observation.update({
            "source_ref": "refs/remotes/origin/" + dependency_branch,
            "dependency_root_id": dependency_root,
            "dependency_goal_id": dependency_goal,
            "dependency_branch": dependency_branch,
            "accepted_record_path": V2_ACCEPTED_PATH,
            "accepted_record_blob_sha": accepted_blob or "0" * 40,
        })
    observation.update(observation_overrides or {})
    observation_blob = write_json_blob(repo, observation)
    if observation_type != "ACCEPTED_DEPENDENCY_SNAPSHOT" or accepted_record is None:
        issuer_blob = write_json_blob(repo, expansion)
    selection = {
        "observation_id": observation["observation_id"],
        "observation_record_path": V2_OBSERVATION_PATH,
        "observation_record_blob_sha": observation_blob,
        "observation_type": observation_type,
        "observed_at": observation["observed_at"],
        "source_ref": observation["source_ref"],
        "commit_sha": observation["commit_sha"],
        "tree_sha": observation["tree_sha"],
        "issuer_id": observation["issuer_id"],
        "issuer_authority_path": expansion_path,
        "issuer_authority_blob_sha": issuer_blob,
        "accepted_record_path": None,
        "accepted_record_blob_sha": None,
    }
    if observation_type == "ACCEPTED_DEPENDENCY_SNAPSHOT":
        selection.update({
            "source_ref": observation["source_ref"],
            "dependency_root_id": dependency_root,
            "dependency_goal_id": dependency_goal,
            "dependency_branch": dependency_branch,
            "accepted_record_path": V2_ACCEPTED_PATH,
            "accepted_record_blob_sha": accepted_blob or "0" * 40,
        })

    packet.update({
        "goal_dir": goal_id,
        "goal_id": goal_id,
        "task_id": "ROOT-H-MUTATION-V2-SYNTHETIC",
        "portfolio_id": "execution-portfolio-20260924-v1",
        "branch": branch,
        "root_branch": branch,
        "base_sha": base,
        "root_base_sha": root_base,
        "implementation_base_sha": base,
        "mutation_base_sha": base,
        "mutation_base_schema": "root-h-mutation-base.v2",
        "mutation_base_schema_path": V2_PACKET_SCHEMA_PATH,
        "mutation_base_selection": selection,
        "exclusive_write_paths_or_domains": [source_domain, V2_TEST_PATH],
        "exclusive_write_paths_or_domains_state": "EXACT_PATHS_ONLY",
        "authorized_by_owner_on": "2026-10-23",
        "implementation_authorized": True,
        "current_implementation_write_authorized": True,
        "direct_product_mutation_authorized": True,
        "historical_source_presence_authorized": False,
        "canonical_main_integration_authorized": False,
        "gate_promotion_authorized": False,
        "wildcard_source_grants_authorized": False,
        "product_paths": [source_domain],
        "test_paths": [V2_TEST_PATH],
        "source_mutation_scope": "SYNTHETIC_TEST_FIXTURE_ONLY",
        "authorization_ref": expansion_path,
        "assigned_writer": {
            "thread_id": writer_id,
            "host_id": "local",
            "worktree_path": repo,
            "branch": branch,
            "base_sha": base,
        },
    })
    packet.update(packet_overrides or {})
    schema = {
        "$id": "root-h-mutation-task-packet.v2",
        "type": "object",
        "additionalProperties": False,
        "required": list(packet),
        "properties": {key: {"const": value} for key, value in packet.items()},
    }
    selection_schema = {
        "type": "object", "additionalProperties": False,
        "required": list(selection),
        "properties": {key: {"const": value} for key, value in selection.items()},
    }
    selection_schema["properties"]["observation_type"] = {
        "const": "CANONICAL_REF_SNAPSHOT",
    }
    accepted_selection_schema = {
        "type": "object", "additionalProperties": False,
        "required": sorted(set(list(selection) + [
            "dependency_root_id", "dependency_goal_id", "dependency_branch",
            "accepted_record_path", "accepted_record_blob_sha"])),
        "properties": {key: {"const": value} for key, value in selection.items()},
    }
    accepted_selection_schema["properties"].update({
        "observation_type": {"const": "ACCEPTED_DEPENDENCY_SNAPSHOT"},
        "dependency_root_id": {"const": "root-dependency-synthetic"},
        "dependency_goal_id": {"const": "goal-dependency-synthetic"},
        "dependency_branch": {"const": "execution/dependency-synthetic"},
        "accepted_record_path": {"const": V2_ACCEPTED_PATH},
        "accepted_record_blob_sha": {"const": accepted_blob or "0" * 40},
    })
    schema["properties"]["mutation_base_selection"] = {
        "oneOf": [selection_schema, accepted_selection_schema],
    }
    schema["properties"]["assigned_writer"] = {
        "type": "object", "additionalProperties": False,
        "required": list(packet["assigned_writer"]),
        "properties": {key: {"const": value}
                        for key, value in packet["assigned_writer"].items()},
    }
    extra_files = {
        expansion_path: expansion,
        V2_PACKET_SCHEMA_PATH: schema,
        V2_OBSERVATION_PATH: observation,
        V2_OBSERVATION_SCHEMA_PATH: {
            "$id": "root-h-mutation-base-observation.v1",
            "type": "object", "additionalProperties": False,
            "required": list(observation),
            "properties": {key: {"const": value}
                           for key, value in observation.items()},
        },
        V2_ACCEPTED_SCHEMA_PATH: {
            "$id": "root-h-accepted-mutation-base.v2",
            "type": "object", "additionalProperties": False,
            "required": list(accepted_record or {}),
            "properties": {key: {"const": value}
                           for key, value in (accepted_record or {}).items()},
        },
    }
    if accepted_record is not None:
        extra_files[V2_ACCEPTED_PATH] = accepted_record
    extra_files[V2_OWNER_WITNESS_SCHEMA_PATH] = witness_schema
    if witness_record is not None and owner_witness:
        extra_files[V2_OWNER_WITNESS_PATH] = witness_record
    if witness_registry["records"]:
        witness_registry["no_owner_dependency_acceptance_issued"] = False
    if registry_no_owner_acceptance is not None:
        witness_registry["no_owner_dependency_acceptance_issued"] = (
            registry_no_owner_acceptance)
    registry_blob = write_json_blob(repo, witness_registry)
    extra_files[V2_OWNER_WITNESS_REGISTRY_PATH] = witness_registry
    extra_files[V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH] = {
        "$id": "root-h-owner-decision-witness-registry.v1", "type": "object",
        "additionalProperties": False, "required": list(witness_registry),
        "properties": {key: {"const": value} for key, value in witness_registry.items()},
    }
    packet["goal_dir"] = goal_id
    ref = expansion_path
    slot["goal_dir"] = goal_id
    build_authority(
        repo, baseline_files={"gate0/base.py": "base\n"},
        root_slots=[slot], task_packets={root_id: packet},
        extra_files=extra_files,
        extra_manifest_fields={"root_h_mutation_base_v2": {
            "schema_version": "root-h-mutation-base-v2-trust-index.v1",
            "task_packet_schema_path": V2_PACKET_SCHEMA_PATH,
            "observation_schema_path": V2_OBSERVATION_SCHEMA_PATH,
            "accepted_mutation_base_schema_path": V2_ACCEPTED_SCHEMA_PATH,
            "owner_decision_witness_schema_path": V2_OWNER_WITNESS_SCHEMA_PATH,
            "owner_decision_witness_registry_schema_path": V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH,
            "owner_decision_witness_registry_path": V2_OWNER_WITNESS_REGISTRY_PATH,
            "owner_decision_witness_registry_blob_sha": registry_blob,
            "observations": [{
                "observation_id": observation["observation_id"],
                "record_path": V2_OBSERVATION_PATH,
                "record_blob_sha": observation_blob,
                "record_type": observation_type,
                "commit_sha": base,
                "tree_sha": tree,
                "issuer_id": observation["issuer_id"],
                "root_id": root_id,
                "goal_id": goal_id,
                "branch": branch,
            }],
            "accepted_mutation_bases": ([{
                "record_id": accepted_record["record_id"],
                "record_path": V2_ACCEPTED_PATH,
                "record_blob_sha": accepted_blob,
                "candidate_commit_sha": base,
                "candidate_tree_sha": tree,
                "consumer_root_id": root_id,
                "consumer_goal_id": goal_id,
                "consumer_branch": branch,
            }] if accepted_record is not None else []),
        }},
    )
    run(repo, "checkout", "-q", "-b", branch)
    return repo, base, root_id, branch


def test_mutation_v2_explicit_dispatch_canonical_snapshot_allows_exact_path():
    repo, base, root_id, branch = _mutation_v2_fixture()
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH mutation-base-sha=" + base in out
    assert "SOURCE-AUTH current-write-root=" + root_id in out


def test_mutation_v2_preserves_distinct_historical_root_base():
    repo, base, _, _ = _mutation_v2_fixture(historical_root_base=True)
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH mutation-base-sha=" + base in out


def test_mutation_v2_pinned_canonical_observation_ignores_later_source_ref_move():
    repo, base, _, _ = _mutation_v2_fixture()
    tree = must(repo, "rev-parse", base + "^{tree}")
    env = dict(os.environ)
    env.update({"GIT_AUTHOR_NAME": "Root H Tests",
                "GIT_AUTHOR_EMAIL": "root-h@example.invalid",
                "GIT_COMMITTER_NAME": "Root H Tests",
                "GIT_COMMITTER_EMAIL": "root-h@example.invalid"})
    moved = run(repo, "commit-tree", tree, "-p", base, "-m", "moved ref",
                env=env).stdout.strip()
    run(repo, "update-ref", "refs/remotes/origin/main", moved)
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=PASS" in out
    assert "SOURCE-MUTATION-AUTH mutation-base-sha=" + base in out


def test_mutation_v2_rejects_observation_disagreement_with_trust_index():
    repo, _, _, _ = _mutation_v2_fixture(observation_overrides={
        "commit_sha": "0" * 40,
    })
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "v2 observation trust pin mismatch" in out
    assert rc != 0


def test_mutation_v2_rejects_unknown_version_without_legacy_upgrade():
    for version in ("root-h-mutation-base.v99", None):
        repo, _, _, _ = _mutation_v2_fixture(packet_overrides={
            "mutation_base_schema": version,
        })
        track(repo, "src/gate0/new.py", "new\n")
        rc, out, err = run_script(repo)
        assert "SOURCE-MUTATION-AUTH status=FAIL" in out
        assert "no supported explicit mutation-base schema" in out
        assert rc != 0


def test_mutation_v2_dependency_snapshot_requires_separate_owner_acceptance():
    repo, _, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT")
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "accepted dependency acceptance record is absent" in out
    assert rc != 0


def test_mutation_v2_rejects_admin_asserted_owner_witness_without_independent_auth():
    """Admin-authored matching claims cannot authenticate an Owner decision."""
    repo, base, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT", accepted_record={})
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "independent Owner issuer authentication is unavailable" in (out + err)
    assert "SOURCE-MUTATION-AUTH mutation-base-sha=" + base not in out
    with open(os.path.join(repo, V2_OWNER_WITNESS_REGISTRY_PATH)) as fh:
        registry = json.load(fh)
    assert registry["no_owner_dependency_acceptance_issued"] is False
    repo, _, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT", accepted_record={},
        registry_no_owner_acceptance=True)
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "independent Owner issuer authentication is unavailable" in (out + err)
    assert rc != 0
    for overrides in (
        {"owner_decision_source_blob_sha256": "f" * 64},
        {"consumer_source_paths": ["src/gate0/other.py"]},
    ):
        repo, _, _, _ = _mutation_v2_fixture(
            observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT", accepted_record={},
            witness_overrides=overrides)
        track(repo, "src/gate0/new.py", "new\n")
        rc, out, err = run_script(repo)
        assert "SOURCE-MUTATION-AUTH status=FAIL" in out
        assert "independent Owner issuer authentication is unavailable" in (out + err)
        assert rc != 0
    repo, _, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT", accepted_record={},
        issuer_scope_overrides={"candidate_commit_sha": "0" * 40})
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "independent Owner issuer authentication is unavailable" in (out + err)
    assert rc != 0


def test_mutation_v2_rejects_free_text_owner_decision_without_witness():
    """A pinned acceptance record plus a free-text reference is not Owner proof."""
    repo, _, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT", accepted_record={},
        owner_witness=False)
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "independent Owner issuer authentication is unavailable" in (out + err)
    assert rc != 0


def test_mutation_v2_rejects_writer_rebinding_and_packet_branch_mismatch():
    other_writer = "00000000-0000-4000-8000-000000000002"
    repo, _, _, _ = _mutation_v2_fixture(packet_overrides={
        "assigned_writer": {
            "thread_id": other_writer,
            "host_id": "local",
            "worktree_path": "different-worktree",
            "branch": "execution/v2-synthetic",
            "base_sha": "0" * 40,
        },
    })
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "assigned writer does not match branch and base" in out
    assert rc != 0
    repo, _, _, _ = _mutation_v2_fixture(packet_overrides={
        "branch": "execution/other-v2-task",
    })
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "v2 task packet identity mismatch: branch" in out
    assert rc != 0


def test_mutation_v2_rejects_wildcard_task_paths():
    repo, _, _, _ = _mutation_v2_fixture(source_domain="src/**")
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "wildcard path" in out
    assert rc != 0


def test_mutation_v2_rejects_non_v1_outer_packet_schema():
    repo, _, _, _ = _mutation_v2_fixture(packet_overrides={
        "schema_version": "execution-root-task-packet.v2",
    })
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "unsupported task packet schema" in out
    assert rc != 0


def test_mutation_v2_rejects_owner_acceptance_for_different_consumer():
    repo, _, _, _ = _mutation_v2_fixture(
        observation_type="ACCEPTED_DEPENDENCY_SNAPSHOT",
        accepted_record={"consumer_root_id": "root-other"})
    track(repo, "src/gate0/new.py", "new\n")
    rc, out, err = run_script(repo)
    assert "SOURCE-MUTATION-AUTH status=FAIL" in out
    assert "accepted mutation-base registry identity mismatch: consumer_root_id" in out
    assert rc != 0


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
