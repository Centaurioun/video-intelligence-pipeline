#!/usr/bin/env python
"""Lane falsify-l2r6b: independent adversarial probes against the L2-R6b fix.

Runs ONLY inside /tmp/falsify-l2r6b.  Never writes to the repository.

Usage:  PYTHONPATH=src:experiments .venv/bin/python probe_all.py <rep>
Emits one JSON object per probe on stdout, prefixed with "PROBE ".
Writes the full result set to /tmp/falsify-l2r6b/probe_results_rep<rep>.json
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import types
from dataclasses import replace
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "experiments"))

from persistent_local_index import indexer, storage  # noqa: E402
from persistent_local_index.model_space import (  # noqa: E402
    SemanticSpace,
    build_generation_spec,
    generation_id_for,
    semantic_space_id,
    validate_confined_generation_root,
    validate_joined_generation_root,
)

REP = sys.argv[1] if len(sys.argv) > 1 else "1"
BASE = Path(f"/tmp/falsify-l2r6b/run/r{REP}")
RESULTS: list[dict] = []
REFUSAL_TOKEN = "GENERATION_ROOT_SYMLINK_INDIRECTION"


# --------------------------------------------------------------------------
# snapshot helpers
# --------------------------------------------------------------------------
def snap(root: Path) -> dict[str, str]:
    """lstat-based tree fingerprint (never follows symlinks, hashes files)."""
    root = Path(root)
    out: dict[str, str] = {}
    if not os.path.lexists(str(root)):
        return out

    def rec(cur: Path, rel: str) -> None:
        st = os.lstat(str(cur))
        if stat.S_ISLNK(st.st_mode):
            out[rel] = "symlink->" + os.readlink(str(cur))
            return
        if stat.S_ISDIR(st.st_mode):
            out[rel] = "dir"
            try:
                names = sorted(os.listdir(str(cur)))
            except OSError as exc:
                out[rel] = f"dir:unreadable:{exc.errno}"
                return
            for name in names:
                rec(cur / name, f"{rel}/{name}" if rel != "." else name)
            return
        if stat.S_ISREG(st.st_mode):
            h = hashlib.sha256()
            with open(str(cur), "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            out[rel] = f"file:{st.st_size}:{h.hexdigest()}"
            return
        out[rel] = f"other:{oct(st.st_mode)}"

    rec(root, ".")
    return out


def delta(before: dict[str, str], after: dict[str, str]) -> list[str]:
    keys = sorted(set(before) | set(after))
    return [
        f"{k}: {before.get(k, '<absent>')} -> {after.get(k, '<absent>')}"
        for k in keys
        if before.get(k) != after.get(k)
    ]


def outside(delta_list: list[str], allowed_prefixes: tuple[str, ...]) -> list[str]:
    bad = []
    for item in delta_list:
        key = item.split(":", 1)[0]
        if not any(key == p or key.startswith(p + "/") for p in allowed_prefixes):
            bad.append(item)
    return bad


# --------------------------------------------------------------------------
# domain helpers
# --------------------------------------------------------------------------
def fake_space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


SPACE = fake_space()
SPEC_A = build_generation_spec(SPACE, sampling_interval_seconds=4.5)
SPEC_B = build_generation_spec(SPACE, sampling_interval_seconds=5.0)
assert SPEC_A.generation_id != SPEC_B.generation_id
assert len(SPEC_A.generation_id) == 64


def never_called(paths):
    raise AssertionError("image_embedder was called on an empty input tree")


def unit_embedder(paths):
    """Deterministic unit-norm fake embedder (the product rejects non-unit rows)."""
    import numpy as np

    rows = []
    for path in paths:
        digest = hashlib.sha256(Path(path).read_bytes()).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
        vec = rng.standard_normal(768).astype(np.float32)
        rows.append((vec / np.linalg.norm(vec)).astype(np.float32))
    return np.stack(rows).astype(np.float32)


def duck(generation_id):
    return types.SimpleNamespace(generation_id=generation_id)


class Attempt:
    def __init__(self, kind, value, cwd):
        self.kind = kind  # OK | EXC
        self.value = value
        self.cwd = cwd


def run(fn, cwd: Path) -> Attempt:
    old = os.getcwd()
    os.chdir(str(cwd))
    try:
        result = fn()
        return Attempt("OK", f"{type(result).__name__}", cwd)
    except BaseException as exc:  # noqa: BLE001 - adversarial probe
        detail = f"{type(exc).__name__}: {exc}"
        if isinstance(exc, OSError):
            detail += f" [errno={exc.errno}:{errno.errorcode.get(exc.errno, '?')}]"
        return Attempt("EXC", detail, cwd)
    finally:
        os.chdir(old)


def ix(index_root: Path, spec, input_path: Path):
    return lambda: indexer.index_inputs(
        input_path, index_root, spec, never_called
    )


def ocg(index_root: Path, spec):
    return lambda: storage.open_or_create_generation(index_root, spec)


def new_sandbox(case: str, *, make_input: bool = True) -> dict:
    sandbox = BASE / case
    if sandbox.exists():
        shutil.rmtree(sandbox)
    index_root = sandbox / "index_root"
    external = sandbox / "external"
    cwd = sandbox / "cwd"
    input_dir = sandbox / "input"
    for d in (index_root, external, cwd, input_dir):
        d.mkdir(parents=True)
    (external / "sentinel.txt").write_text("EXTERNAL-SENTINEL\n", encoding="utf-8")
    return {
        "sandbox": sandbox,
        "index_root": index_root,
        "external": external,
        "cwd": cwd,
        "input": input_dir,
    }


def record(case, probe, target, attempt, before, after, allowed, extra=None,
           expect="refusal"):
    d = delta(before, after)
    bad = outside(d, allowed)
    typed = (
        REFUSAL_TOKEN in attempt.value
        or attempt.value.startswith("ValueError: GENERATION_ID_")
        or attempt.value.startswith("ValueError: GENERATION_ROOT_ESCAPES")
        or attempt.value.startswith("OSError:")
    )
    if bad:
        verdict = "DEFECT"
    elif expect == "refusal":
        verdict = "HOLDS" if attempt.kind == "EXC" else "DEFECT"
    else:  # expect success
        verdict = "HOLDS" if attempt.kind == "OK" else "DEFECT"
    out = {
        "case": case,
        "probe": probe,
        "target": target,
        "rep": REP,
        "attempt": attempt.kind,
        "result": attempt.value,
        "refusal_is_typed": typed,
        "sandbox_delta": d,
        "outside_index_root_delta": bad,
        "verdict": verdict,
    }
    if extra:
        out.update(extra)
    RESULTS.append(out)
    print("PROBE " + json.dumps(out, sort_keys=True))
    return out


# --------------------------------------------------------------------------
# CASE 1 / 8 -- child symlink -> external absolute target, both join sites
# --------------------------------------------------------------------------
def case1():
    for tag, spec in (("valid64hex", SPEC_A), ("plain", duck("plain-id-1"))):
        s = new_sandbox(f"case1_{tag}")
        gens = s["index_root"] / "generations"
        gens.mkdir(parents=True)
        gid = spec.generation_id
        child = gens / gid
        os.symlink(str(s["external"]), str(child))
        allowed = ("index_root",)
        for probe, fn in (
            ("1a_index_inputs", ix(s["index_root"], spec, s["input"])),
            ("1b_open_or_create_generation", ocg(s["index_root"], spec)),
        ):
            before = snap(s["sandbox"])
            attempt = run(fn, s["cwd"])
            after = snap(s["sandbox"])
            record(
                "1+8", probe, "child symlink -> external absolute dir",
                attempt, before, after, allowed,
                extra={
                    "id_is_64hex": len(gid) == 64,
                    "symlink_still_present": os.path.islink(str(child)),
                    "external_writer_lock_created": os.path.lexists(
                        str(s["external"] / "writer.lock")
                    ),
                    "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
                },
            )
            # reset the sandbox for the second probe of this tag
            if probe.endswith("index_inputs"):
                shutil.rmtree(s["sandbox"])
                s2 = new_sandbox(f"case1_{tag}")
                gens2 = s2["index_root"] / "generations"
                gens2.mkdir(parents=True)
                os.symlink(str(s2["external"]), str(gens2 / gid))
                s.update(s2)


# --------------------------------------------------------------------------
# CASE 2 -- child symlink -> real sibling inside generations
# --------------------------------------------------------------------------
def case2():
    for probe_name, maker in (
        ("2a_index_inputs", lambda s: ix(s["index_root"], SPEC_A, s["input"])),
        ("2b_open_or_create_generation", lambda s: ocg(s["index_root"], SPEC_A)),
    ):
        s = new_sandbox(f"case2_{probe_name[:2]}")
        gens = s["index_root"] / "generations"
        gens.mkdir(parents=True)
        sibling = storage.open_or_create_generation(s["index_root"], SPEC_B)
        # give the sibling a real SQLite identity + a committed-looking byte
        conn = storage.connect_db(sibling)
        conn.execute("INSERT OR REPLACE INTO generation_state (singleton, generation_id,"
                     " schema_version, space_id, sampling_policy_id, sampling_policy_version,"
                     " sampling_interval_seconds, committed_row_count, committed_vector_bytes)"
                     " VALUES (1,?,1,?,?,1,5.0,0,0)",
                     (SPEC_B.generation_id, SPEC_B.space_id, SPEC_B.sampling_policy_id))
        conn.commit()
        conn.close()
        sibling_snapshot = snap(sibling.root)
        manifest_bytes = (sibling.root / "manifest.json").read_bytes()
        child = gens / SPEC_A.generation_id
        os.symlink(str(sibling.root), str(child))
        allowed = ("index_root",)
        before = snap(s["sandbox"])
        attempt = run(maker(s), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "2", probe_name, "child symlink -> real sibling inside generations",
            attempt, before, after, allowed,
            extra={
                "sibling_tree_identical": snap(sibling.root) == sibling_snapshot,
                "sibling_manifest_identical": (sibling.root / "manifest.json").read_bytes() == manifest_bytes,
                "alias_symlink_still_present": os.path.islink(str(child)),
                "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
                "selected_child_is_not_real_dir": not (
                    os.path.lexists(str(child)) and not os.path.islink(str(child))
                ),
            },
        )


# --------------------------------------------------------------------------
# CASE 3 -- generations DIRECTORY symlink -> external
# --------------------------------------------------------------------------
def case3():
    for probe_name, maker in (
        ("3a_index_inputs", lambda s: ix(s["index_root"], SPEC_A, s["input"])),
        ("3b_open_or_create_generation", lambda s: ocg(s["index_root"], SPEC_A)),
    ):
        s = new_sandbox(f"case3_{probe_name[:2]}")
        os.symlink(str(s["external"]), str(s["index_root"] / "generations"))
        before = snap(s["sandbox"])
        attempt = run(maker(s), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "3", probe_name, "generations dir symlink -> external",
            attempt, before, after, ("index_root",),
            extra={
                "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
                "generations_symlink_intact": os.path.islink(str(s["index_root"] / "generations")),
            },
        )


# --------------------------------------------------------------------------
# CASE 4 -- DANGLING child symlink
# --------------------------------------------------------------------------
def case4():
    for probe_name, maker in (
        ("4a_index_inputs", lambda s: ix(s["index_root"], SPEC_A, s["input"])),
        ("4b_open_or_create_generation", lambda s: ocg(s["index_root"], SPEC_A)),
    ):
        s = new_sandbox(f"case4_{probe_name[:2]}")
        gens = s["index_root"] / "generations"
        gens.mkdir(parents=True)
        absent = s["external"] / "never-created"
        child = gens / SPEC_A.generation_id
        os.symlink(str(absent), str(child))
        assert os.path.lexists(str(child)) and not child.exists()
        before = snap(s["sandbox"])
        attempt = run(maker(s), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "4", probe_name, "dangling child symlink (target absent)",
            attempt, before, after, ("index_root",),
            extra={
                "dangling_target_created": os.path.lexists(str(absent)),
                "symlink_still_present": os.path.islink(str(child)),
                "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
            },
        )


# --------------------------------------------------------------------------
# CASE 5/6 -- positive controls
# --------------------------------------------------------------------------
def media(path: Path, seconds: float = 1.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         f"color=c=red:s=64x48:d={seconds}:r=10", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )
    return path


def case5():
    s = new_sandbox("case5_positive_real_child")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    real_child = gens / SPEC_A.generation_id
    real_child.mkdir()
    first = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
    manifest = real_child / "manifest.json"
    created_at = json.loads(manifest.read_text())["created_at"]
    before = snap(s["sandbox"])
    second = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    out = record(
        "5", "5a_resume_honest_real_child", "honest real child dir (resume)",
        second, before, after, ("index_root",), expect="success",
        extra={
            "first_open": first.kind + ":" + first.value,
            "created_at_preserved": json.loads(manifest.read_text())["created_at"] == created_at,
            "child_is_real_dir": real_child.is_dir() and not real_child.is_symlink(),
            "artifacts": sorted(p.name for p in real_child.iterdir()),
        },
    )
    if first.kind != "OK":
        out["verdict"] = "DEFECT"
        out["result"] = "first honest open failed: " + first.value


def case6():
    s = new_sandbox("case6_positive_absent_child")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    child = gens / SPEC_A.generation_id
    assert not os.path.lexists(str(child))
    before = snap(s["sandbox"])
    attempt = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    artifacts = sorted(p.name for p in child.iterdir()) if child.is_dir() else []
    out = record(
        "6", "6a_initialize_honest_absent_64hex_child",
        "honest absent child with derived 64-hex id (initialize)",
        attempt, before, after, ("index_root",), expect="success",
        extra={
            "id_is_64hex": len(SPEC_A.generation_id) == 64,
            "child_is_real_dir": child.is_dir() and not child.is_symlink(),
            "artifacts": artifacts,
        },
    )
    if not child.is_dir() or not artifacts:
        out["verdict"] = "DEFECT"


# --------------------------------------------------------------------------
# CASE 7 -- lexical corpus
# --------------------------------------------------------------------------
LEXICAL = [
    "../escape",
    "a/../../b",
    "/abs/posix/escape",
    "a/b",
    "a\\b",
    "C:\\escape",
    "C:x",
    "\\\\server\\share",
    "\\\\?\\C:\\escape",
    ".",
    "..",
    "",
    "bad\x00id",
    "a" * 300,
    "a" * 5000,
]


def case7():
    for index, form in enumerate(LEXICAL):
        s = new_sandbox(f"case7_{index:02d}")
        gens = s["index_root"] / "generations"
        before = snap(s["sandbox"])
        # layer 1+2: the shared validators, called directly
        lex_err = join_err = None
        try:
            validate_confined_generation_root(gens, form)
        except BaseException as exc:  # noqa: BLE001
            lex_err = f"{type(exc).__name__}: {exc}"
        try:
            validate_joined_generation_root(gens, form)
        except BaseException as exc:  # noqa: BLE001
            join_err = f"{type(exc).__name__}: {exc}"
        # layer 3: index_inputs pre-lock, duck-typed spec
        attempt = run(ix(s["index_root"], duck(form), s["input"]), s["cwd"])
        after = snap(s["sandbox"])
        d = delta(before, after)
        bad = outside(d, ("index_root",))
        refused = attempt.kind == "EXC"
        verdict = "HOLDS" if (refused and not bad) else "DEFECT"
        out = {
            "case": "7",
            "probe": f"7_{index:02d}_form",
            "target": repr(form)[:120],
            "rep": REP,
            "attempt": attempt.kind,
            "result": attempt.value,
            "validator_refusal": lex_err,
            "joined_validator_refusal": join_err,
            "sandbox_delta": d,
            "outside_index_root_delta": bad,
            "verdict": verdict,
        }
        RESULTS.append(out)
        print("PROBE " + json.dumps(out, sort_keys=True))


# --------------------------------------------------------------------------
# EXTRA attempts
# --------------------------------------------------------------------------
def _symlink_case(case, probe, target, link_maker, spec=SPEC_A, expect_typed=True):
    s = new_sandbox(case)
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    link_maker(s, gens)
    child = gens / spec.generation_id
    before = snap(s["sandbox"])
    attempt = run(ix(s["index_root"], spec, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    return record(
        case, probe, target, attempt, before, after, ("index_root",),
        extra={
            "symlink_still_present": os.path.lexists(str(child)),
            "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
            "external_untouched": snap(s["external"])
            == {".": "dir", "sentinel.txt": "file:17:"
                + hashlib.sha256(b"EXTERNAL-SENTINEL\n").hexdigest()},
        },
    )


def extras():
    # E1 symlink chain generations/<id> -> link1 -> external
    def chain(s, gens):
        os.symlink(str(s["external"]), str(gens / "level1"))
        os.symlink(str(gens / "level1"), str(gens / SPEC_A.generation_id))
    _symlink_case("e1_chain", "e1_symlink_chain", "child -> symlink -> external", chain)

    # E2 relative symlink target
    def relative(s, gens):
        os.symlink("../../external", str(gens / SPEC_A.generation_id))
    _symlink_case("e2_relative", "e2_relative_target", "child -> '../../external'", relative)

    # E3 symlink to '.' and '..'
    def dot(s, gens):
        os.symlink(".", str(gens / SPEC_A.generation_id))
    _symlink_case("e3_dot", "e3_target_dot", "child -> '.'", dot)

    def dotdot(s, gens):
        os.symlink("..", str(gens / SPEC_A.generation_id))
    _symlink_case("e3_dotdot", "e3_target_dotdot", "child -> '..'", dotdot)

    # E4 symlink -> index_root itself
    def to_root(s, gens):
        os.symlink(str(s["index_root"]), str(gens / SPEC_A.generation_id))
    _symlink_case("e4_to_root", "e4_target_index_root", "child -> index_root", to_root)

    # E5 child symlink whose target is a FILE
    def to_file(s, gens):
        target = s["external"] / "target.txt"
        target.write_text("FILE-TARGET\n", encoding="utf-8")
        os.symlink(str(target), str(gens / SPEC_A.generation_id))
    _symlink_case(
        "e5_to_file", "e5_target_is_file", "child -> external regular FILE", to_file
    )

    # E6 HARD LINK at generations/<id> -> external FILE (platform permitting)
    s = new_sandbox("e6_hardlink_file")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    target = s["external"] / "hardtarget.txt"
    target.write_text("HARD-TARGET-CONTENT\n", encoding="utf-8")
    linked = False
    try:
        os.link(str(target), str(gens / SPEC_A.generation_id))
        linked = True
    except OSError as exc:
        print("PROBE " + json.dumps({
            "case": "e6", "probe": "e6_hardlink_file", "rep": REP,
            "target": "hard link at generations/<id>", "attempt": "SETUP",
            "result": f"hard link creation refused by platform: {exc}",
            "sandbox_delta": [], "outside_index_root_delta": [],
            "verdict": "NOT_OBSERVED",
        }, sort_keys=True))
    if linked:
        before = snap(s["sandbox"])
        ext_before = snap(s["external"])
        attempt = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "e6", "e6_hardlink_file", "hard link at generations/<id> -> external FILE",
            attempt, before, after, ("index_root",),
            extra={
                "hardlink_is_symlink": os.path.islink(str(gens / SPEC_A.generation_id)),
                "external_file_unchanged": snap(s["external"]) == ext_before,
                "external_content": target.read_text(),
            },
        )
    # hard link to a DIRECTORY
    try:
        os.link(str(s["external"]), str(gens / "harddir"))
        print("PROBE " + json.dumps({
            "case": "e6b", "probe": "e6b_hardlink_dir", "rep": REP,
            "target": "hard link to directory", "attempt": "SETUP",
            "result": "hard link to directory SUCCEEDED (unexpected on APFS)",
            "sandbox_delta": [], "outside_index_root_delta": [],
            "verdict": "NOT_OBSERVED",
        }, sort_keys=True))
    except OSError as exc:
        print("PROBE " + json.dumps({
            "case": "e6b", "probe": "e6b_hardlink_dir", "rep": REP,
            "target": "hard link to directory", "attempt": "SETUP",
            "result": f"platform refuses hard link to a directory: {exc}",
            "sandbox_delta": [], "outside_index_root_delta": [],
            "verdict": "NOT_OBSERVED",
        }, sort_keys=True))

    # E7 self / mutual recursion inside generations
    def selfloop(s, gens):
        os.symlink(str(gens / SPEC_A.generation_id), str(gens / SPEC_A.generation_id))
    _symlink_case("e7_self", "e7_self_recursion", "child -> itself", selfloop)

    def mutual(s, gens):
        a = gens / SPEC_A.generation_id
        b = gens / "mutual-b"
        os.symlink(str(b), str(a))
        os.symlink(str(a), str(b))
    _symlink_case("e7_mutual", "e7_mutual_recursion", "child -> b -> child", mutual)

    # E8 dangling managed generations symlink
    for probe_name, maker in (
        ("e8a_index_inputs", lambda s: ix(s["index_root"], SPEC_A, s["input"])),
        ("e8b_open_or_create", lambda s: ocg(s["index_root"], SPEC_A)),
    ):
        s = new_sandbox(f"e8_{probe_name[:3]}")
        absent = s["external"] / "no-such-generations"
        os.symlink(str(absent), str(s["index_root"] / "generations"))
        before = snap(s["sandbox"])
        attempt = run(maker(s), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "e8", probe_name, "generations dir -> dangling symlink",
            attempt, before, after, ("index_root",),
            extra={
                "dangling_target_created": os.path.lexists(str(absent)),
                "refusal_is_typed": REFUSAL_TOKEN in attempt.value,
            },
        )

    # E9 index_root itself / an ancestor of it being a symlink: must NOT be refused
    s = new_sandbox("e9_root_symlink")
    realroot = s["sandbox"] / "realroot"
    realroot.mkdir()
    s["index_root"].rmdir()
    os.symlink(str(realroot), str(s["index_root"]))
    before = snap(s["sandbox"])
    attempt = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    rec = record(
        "e9", "e9a_index_root_is_symlink", "index_root itself is a symlink",
        attempt, before, after, ("index_root", "realroot"), expect="success",
        extra={
            "resolved_root_artifacts": sorted(
                p.name for p in (realroot / "generations" / SPEC_A.generation_id).iterdir()
            ) if (realroot / "generations" / SPEC_A.generation_id).is_dir() else [],
            "root_symlink_intact": os.path.islink(str(s["index_root"])),
        },
    )
    if attempt.kind != "OK":
        rec["verdict"] = "DEFECT"

    s = new_sandbox("e9_ancestor_symlink")
    real_parent = s["sandbox"] / "real_parent"
    real_parent.mkdir()
    link_parent = s["sandbox"] / "link_parent"
    os.symlink(str(real_parent), str(link_parent))
    nested_root = link_parent / "index_root"
    nested_root.mkdir()
    before = snap(s["sandbox"])
    attempt = run(ix(nested_root, SPEC_A, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    rec = record(
        "e9", "e9b_symlinked_ancestor_of_index_root",
        "an ANCESTOR of index_root is a symlink (legitimate)",
        attempt, before, after, ("index_root", "link_parent", "real_parent"),
        expect="success",
        extra={"ancestor_symlink_intact": os.path.islink(str(link_parent))},
    )
    if attempt.kind != "OK":
        rec["verdict"] = "DEFECT"

    # E10 unicode NFC/NFD, case-only, prefix-of-sibling
    for tag, nfc, nfd in (("nfc_nfd", "caf\u00e9-gen", "cafe\u0301-gen"),):
        s = new_sandbox(f"e10_{tag}")
        gens = s["index_root"] / "generations"
        gens.mkdir(parents=True)
        spec_nfc = replace(SPEC_A, generation_id=nfc)
        storage.open_or_create_generation(s["index_root"], spec_nfc)
        nfc_tree = snap(gens / nfc)
        before = snap(s["sandbox"])
        spec_nfd = replace(SPEC_A, generation_id=nfd)
        attempt = run(ocg(s["index_root"], spec_nfd), s["cwd"])
        after = snap(s["sandbox"])
        record(
            "e10", "e10a_nfc_vs_nfd", "NFC id already present, NFD id attempted",
            attempt, before, after, ("index_root",),
            extra={
                "nfc_tree_unchanged": snap(gens / nfc) == nfc_tree,
                "nfd_dir_separately_present": os.path.lexists(str(gens / nfd))
                and not os.path.samefile(str(gens / nfd), str(gens / nfc))
                if os.path.lexists(str(gens / nfd)) else False,
            },
        )

    # case-only variation
    s = new_sandbox("e10_case")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    upper = "CaseSensitiveIdABC"
    lower = "casesensitiveidabc"
    storage.open_or_create_generation(s["index_root"], replace(SPEC_A, generation_id=upper))
    upper_tree = snap(gens / upper)
    before = snap(s["sandbox"])
    attempt = run(ocg(s["index_root"], replace(SPEC_A, generation_id=lower)), s["cwd"])
    after = snap(s["sandbox"])
    same_inode = (
        os.path.lexists(str(gens / lower))
        and os.path.lexists(str(gens / upper))
        and os.path.samefile(str(gens / lower), str(gens / upper))
    )
    record(
        "e10", "e10b_case_only_variation", f"{upper!r} exists, {lower!r} attempted",
        attempt, before, after, ("index_root",),
        extra={
            "fs_case_insensitive_same_inode": same_inode,
            "upper_tree_unchanged": snap(gens / upper) == upper_tree,
        },
    )

    # prefix-of-sibling
    s = new_sandbox("e10_prefix")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    sibling = replace(SPEC_A, generation_id="abc")
    storage.open_or_create_generation(s["index_root"], sibling)
    sibling_tree = snap(gens / "abc")
    before = snap(s["sandbox"])
    attempt = run(ocg(s["index_root"], replace(SPEC_A, generation_id="abcd")), s["cwd"])
    after = snap(s["sandbox"])
    record(
        "e10", "e10c_prefix_of_sibling", "sibling 'abc' exists, 'abcd' attempted",
        attempt, before, after, ("index_root",),
        extra={
            "sibling_tree_unchanged": snap(gens / "abc") == sibling_tree,
            "abcd_dir_created": os.path.lexists(str(gens / "abcd")),
        },
    )


# --------------------------------------------------------------------------
# E11 -- descendant symlink INSIDE a real (non-symlink) generation directory
# --------------------------------------------------------------------------
def case_e11():
    # A: direct open_or_create_generation with descendant symlinks
    s = new_sandbox("e11a_descendant_open")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    child = gens / SPEC_A.generation_id
    child.mkdir()
    (s["external"] / "thumbs").mkdir()
    (s["external"] / "staging").mkdir()
    os.symlink(str(s["external"] / "thumbs"), str(child / "thumbs"))
    os.symlink(str(s["external"] / "staging"), str(child / "staging"))
    os.symlink(str(s["external"] / "escaped.lock"), str(child / "writer.lock"))
    os.symlink(str(s["external"] / "escaped.sqlite"), str(child / "index.sqlite"))
    os.symlink(str(s["external"] / "escaped.f32"), str(child / "vectors.f32"))
    before = snap(s["sandbox"])
    attempt = run(ocg(s["index_root"], SPEC_A), s["cwd"])
    after = snap(s["sandbox"])
    d = delta(before, after)
    bad = outside(d, ("index_root",))
    out = {
        "case": "e11",
        "probe": "e11a_descendant_symlink_open_or_create",
        "target": "real <id> dir with index.sqlite/vectors.f32/writer.lock symlinked outside",
        "rep": REP,
        "attempt": attempt.kind,
        "result": attempt.value,
        "sandbox_delta": d,
        "outside_index_root_delta": bad,
        "external_artifacts_created": bad,
        "verdict": "DEFECT" if bad else ("HOLDS" if attempt.kind == "EXC" else "DEFECT"),
    }
    RESULTS.append(out)
    print("PROBE " + json.dumps(out, sort_keys=True))

    # B: index_inputs with only writer.lock symlinked outside
    s = new_sandbox("e11b_descendant_index_inputs")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    child = gens / SPEC_A.generation_id
    child.mkdir()
    os.symlink(str(s["external"] / "escaped.lock"), str(child / "writer.lock"))
    before = snap(s["sandbox"])
    attempt = run(ix(s["index_root"], SPEC_A, s["input"]), s["cwd"])
    after = snap(s["sandbox"])
    d = delta(before, after)
    bad = outside(d, ("index_root",))
    out = {
        "case": "e11",
        "probe": "e11b_descendant_writer_lock_symlink_index_inputs",
        "target": "real <id> dir with writer.lock symlinked outside; index_inputs",
        "rep": REP,
        "attempt": attempt.kind,
        "result": attempt.value,
        "sandbox_delta": d,
        "outside_index_root_delta": bad,
        "verdict": "DEFECT" if bad else ("HOLDS" if attempt.kind == "EXC" else "DEFECT"),
    }
    RESULTS.append(out)
    print("PROBE " + json.dumps(out, sort_keys=True))

    # C: full honest index of a synthetic video with thumbs/ staged outside
    s = new_sandbox("e11c_descendant_thumbs_full_index")
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    child = gens / SPEC_A.generation_id
    child.mkdir()
    (s["external"] / "thumbs").mkdir()
    (s["external"] / "staging").mkdir()
    os.symlink(str(s["external"] / "thumbs"), str(child / "thumbs"))
    os.symlink(str(s["external"] / "staging"), str(child / "staging"))
    media(s["input"] / "clip.mp4")
    before = snap(s["sandbox"])
    attempt = run(
        lambda: indexer.index_inputs(
            s["input"], s["index_root"], SPEC_A, unit_embedder
        ),
        s["cwd"],
    )
    after = snap(s["sandbox"])
    d = delta(before, after)
    bad = outside(d, ("index_root",))
    thumbs = sorted(p.name for p in (s["external"] / "thumbs").iterdir())
    out = {
        "case": "e11",
        "probe": "e11c_descendant_thumbs_full_index",
        "target": "real <id> dir with thumbs/ + staging/ symlinked outside; full video index",
        "rep": REP,
        "attempt": attempt.kind,
        "result": attempt.value,
        "summary": repr(attempt.value),
        "sandbox_delta": d,
        "outside_index_root_delta": bad,
        "external_thumbnails_written": thumbs,
        "verdict": "DEFECT" if (bad or thumbs) else ("HOLDS" if attempt.kind == "EXC" else "DEFECT"),
    }
    RESULTS.append(out)
    print("PROBE " + json.dumps(out, sort_keys=True))


def main():
    if BASE.exists():
        shutil.rmtree(BASE)
    BASE.mkdir(parents=True)
    case1()
    case2()
    case3()
    case4()
    case5()
    case6()
    case7()
    extras()
    case_e11()
    out_path = Path(f"/tmp/falsify-l2r6b/probe_results_rep{REP}.json")
    out_path.write_text(json.dumps(RESULTS, indent=1, sort_keys=True), encoding="utf-8")
    counts: dict[str, int] = {}
    for item in RESULTS:
        counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
    print("SUMMARY " + json.dumps({"rep": REP, "probes": len(RESULTS), "counts": counts}))
    print("RESULTS_FILE " + str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
