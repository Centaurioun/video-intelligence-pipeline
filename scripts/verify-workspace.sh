#!/usr/bin/env bash
# Workspace verification through post-architecture audit. No repository, source,
# media, or remote mutation occurs.
set -uo pipefail

workspace_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
require_pushed=0
task_mode=0
task_id=""
task_overlay=""
preflight_root=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --require-pushed)
      require_pushed=1
      shift
      ;;
    --task-mode)
      task_mode=1
      shift
      ;;
    --task-id|--overlay|--preflight-root)
      option="$1"
      if [[ $# -lt 2 || -z "$2" ]]; then
        printf 'usage: %s [--require-pushed] [--task-mode --task-id ID --overlay PATH --preflight-root PATH]\n' "$0" >&2
        exit 2
      fi
      case "$option" in
        --task-id) task_id="$2" ;;
        --overlay) task_overlay="$2" ;;
        --preflight-root) preflight_root="$2" ;;
      esac
      shift 2
      ;;
    *)
      printf 'usage: %s [--require-pushed] [--task-mode --task-id ID --overlay PATH --preflight-root PATH]\n' "$0" >&2
      exit 2
      ;;
  esac
done
if [[ "$task_mode" -eq 0 && ( -n "$task_id" || -n "$task_overlay" || -n "$preflight_root" ) ]]; then
  printf 'FAIL  task-only options require --task-mode\n' >&2
  exit 2
fi
if [[ "$task_mode" -eq 1 && "$require_pushed" -eq 1 ]]; then
  printf 'FAIL  --task-mode cannot be combined with --require-pushed\n' >&2
  exit 2
fi
if [[ "$task_mode" -eq 1 ]]; then
  if [[ -z "$task_id" || -z "$task_overlay" || -z "$preflight_root" ]]; then
    printf 'usage: %s --task-mode --task-id ID --overlay PATH --preflight-root PATH\n' "$0" >&2
    exit 2
  fi
  preflight_root="$(cd "$preflight_root" 2>/dev/null && pwd -P)"
  canonical_main_root="$(git -C "$workspace_root" worktree list --porcelain 2>/dev/null \
    | awk '$1 == "worktree" { path = substr($0, 10) } \
           $1 == "branch" && $2 == "refs/heads/main" { print path; exit }')"
  if [[ -z "$canonical_main_root" || "$preflight_root" != "$canonical_main_root" ]]; then
    printf 'TASK-MODE FAIL task=%s reason=preflight_root_not_canonical_main_worktree\n' "$task_id" >&2
    exit 1
  fi
  if [[ -n "$(git -C "$canonical_main_root" status --porcelain 2>/dev/null)" ]]; then
    printf 'TASK-MODE FAIL task=%s reason=canonical_preflight_root_dirty\n' "$task_id" >&2
    exit 1
  fi
  if ! task_overlay="$(python3 - "$canonical_main_root" "$task_id" "$task_overlay" <<'OVERLAY_REF_CHECK'
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

root = Path(sys.argv[1]).resolve()
task_id, supplied = sys.argv[2], Path(sys.argv[3])
try:
    atlas = json.loads((root / ".orchestration/remaining-work/atlas/atlas.json").read_text(encoding="utf-8"))
    node = next((n for n in atlas.get("nodes", []) if n.get("id") == task_id), None)
    if node is None:
        print(supplied)
        sys.exit(0)
    overlay_ref = node.get("overlay_ref")
    relative = PurePosixPath(overlay_ref) if isinstance(overlay_ref, str) else None
    if relative is None or not overlay_ref or relative.is_absolute() or ".." in relative.parts or relative.as_posix() != overlay_ref:
        raise ValueError("invalid overlay ref")
    canonical = root.joinpath(*relative.parts)
    if canonical.is_symlink():
        raise ValueError("overlay ref is a symlink")
    canonical = canonical.resolve(strict=True)
    canonical.relative_to(root)
    candidate = supplied if supplied.is_absolute() else root / supplied
    if candidate.resolve(strict=True) != canonical:
        raise ValueError("overlay path differs from Atlas overlay ref")
    tracked = subprocess.run(
        ["git", "-C", str(root), "cat-file", "-e", f"HEAD:{overlay_ref}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if tracked.returncode != 0:
        raise ValueError("overlay ref is not in canonical HEAD")
    print(canonical)
except Exception:
    sys.exit(1)
OVERLAY_REF_CHECK
  )"; then
    printf 'TASK-MODE FAIL task=%s reason=overlay_ref_mismatch\n' "$task_id" >&2
    exit 1
  fi
  preflight_script="$(git -C "$workspace_root" show main:scripts/preflight-remaining-work-launch.py 2>/dev/null)"
  if [[ -z "$preflight_script" ]]; then
    printf 'TASK-MODE FAIL task=%s reason=canonical_preflight_script_unavailable\n' "$task_id" >&2
    exit 1
  fi
  preflight_output="$(python3 -c "$preflight_script" workspace \
    --root "$preflight_root" --task-id "$task_id" --overlay "$task_overlay" \
    --worktree "$workspace_root" 2>&1)"
  preflight_status=$?
  if [[ "$preflight_status" -ne 0 ]]; then
    printf 'TASK-MODE FAIL task=%s preflight=%s\n' "$task_id" "$preflight_output" >&2
    exit 1
  fi
  printf 'TASK-MODE PASS task=%s preflight=%s\n' "$task_id" "$preflight_output"
fi
cd "$workspace_root"

failures=0

pass() { printf 'PASS  %s\n' "$1"; }
fail() { printf 'FAIL  %s\n' "$1" >&2; failures=$((failures + 1)); }

check_file() {
  local check_path="$1"
  [[ -e "$check_path" ]] && pass "present: $check_path" || fail "missing: $check_path"
}

for required_path in \
  README.md AGENTS.md .gitignore .env.example Video_Intelligence_Pipeline_Raporu_v1.0.md \
  docs/INDEX.md docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md \
  docs/audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md \
  docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md docs/audits/ASTRA_SIX_CYCLE_LEDGER.md \
  docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md \
  docs/architecture/ASTRA_DECISION_REGISTER.md docs/architecture/CANONICAL_CONTRACTS.md \
  docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md \
  docs/implementation-spec-v1.1.md docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256 \
  docs/audits/SECRET_SCAN.md docs/audits/PHASE_0_REQUIREMENT_TRACEABILITY.md \
  docs/audits/PHASE_0_SIX_CYCLE_LEDGER.md \
  reference-pack/README.md reference-pack/manifest.yaml reference-pack/selection-manifest.json \
  scripts/bootstrap-references.py scripts/build-reference-pack.py scripts/verify-workspace.sh \
  src/README.md prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md; do
  check_file "$required_path"
done

pre_astra_memo_count="$(find docs/research/pre-astra -maxdepth 1 -type f -name '[0-9][0-9]-*.md' | wc -l | tr -d ' ')"
if [[ "$pre_astra_memo_count" == "12" ]]; then
  pass 'Phase-0.5 has all 12 first-wave evidence memos'
else
  fail "Phase-0.5 first-wave memo count is ${pre_astra_memo_count}, expected 12"
fi

pre_astra_critique_count="$(find docs/research/pre-astra/cross-critiques -maxdepth 1 -type f -name '[0-9][0-9]-*.md' | wc -l | tr -d ' ')"
if [[ "$pre_astra_critique_count" == "6" ]]; then
  pass 'Phase-0.5 has all 6 cross-critiques'
else
  fail "Phase-0.5 cross-critique count is ${pre_astra_critique_count}, expected 6"
fi

astra_memo_count="$(find docs/research/astra -maxdepth 1 -type f -name '[0-9][0-9]-*.md' 2>/dev/null | wc -l | tr -d ' ')"
if [[ "$astra_memo_count" -ge 4 ]]; then
  pass "architecture audit retains ${astra_memo_count} persisted reviewer memos"
else
  fail "architecture reviewer memo count is ${astra_memo_count}, expected at least 4 persisted memos"
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  pass 'valid local Git repository'
else
  fail 'not a valid local Git repository'
fi

if [[ "$task_mode" -eq 1 ]]; then
  pass 'task branch and isolated worktree are authorized by launch preflight'
else
  [[ "$(git branch --show-current 2>/dev/null)" == "main" ]] && pass 'local branch is main' || fail 'local branch is not main'
fi

origin_url="$(git remote get-url origin 2>/dev/null || true)"
case "$origin_url" in
  git@github.com:Centaurioun/video-intelligence-pipeline.git|https://github.com/Centaurioun/video-intelligence-pipeline.git)
    pass 'origin targets Centaurioun/video-intelligence-pipeline'
    ;;
  *) fail "origin is unexpected or missing: ${origin_url:-<none>}" ;;
esac

if (cd "$workspace_root" && shasum -a 256 -c docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256 >/dev/null 2>&1); then
  pass 'authoritative v1.0 report matches pre-bootstrap SHA-256'
else
  fail 'authoritative v1.0 report hash mismatch'
fi

if rg -q '^\*\*STATUS: GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED\*\*$' docs/implementation-spec-v1.1.md; then
  pass 'implementation spec is a bounded Gate-0 draft and remains review-only'
else
  fail 'implementation spec lifecycle status is missing or implementation-approved'
fi

if rg -q 'AUDIO_OBSERVED' AGENTS.md \
  && rg -q 'MEASURED.*MATCHED' AGENTS.md \
  && rg -q -U 'NOT_OBSERVED[[:space:][:print:]]{0,160}not[[:space:][:print:]]{0,80}evidence class' AGENTS.md; then
  pass 'workspace guidance reflects the approved assertion-level evidence taxonomy'
else
  fail 'workspace guidance evidence taxonomy is stale or incomplete'
fi

if rg -q '0\.0, 0\.5, 1\.0' docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md \
  && ! rg -q '0\.25-second steps.*2 FPS|0\.25 \+ 0\.5k.*2 FPS' docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md docs/research/astra/05-benchmark.md; then
  pass 'Gate-0 2 FPS schedule is internally consistent at 0.5-second intervals'
else
  fail 'Gate-0 sampling schedule contains a 2-FPS arithmetic inconsistency'
fi

if rg -q 'deepseek-v4-flash-vision-exp' docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md \
  && rg -q 'deepseek-v4-flash-vision-exp' docs/research/astra/03-provider.md \
  && rg -q 'retired|compatibility|V4\.1-Flash' docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md docs/research/astra/03-provider.md; then
  pass 'current DeepSeek model retirement and compatibility-route correction is reflected in architecture artifacts'
else
  fail 'DeepSeek model retirement/compatibility provenance correction is missing'
fi

if rg -q 'Architecture audit complete' README.md \
  && rg -q 'GATE-0 IMPLEMENTATION SPECIFICATION' README.md; then
  pass 'README points to Gate-0 specification drafting as the next planning step'
else
  fail 'README lifecycle state is stale'
fi

if rg -q '\| D28 \|.*\| `REVERSIBLE` \|' docs/architecture/ASTRA_DECISION_REGISTER.md; then
  pass 'Gate-0 diagnostic thresholds are reversible across protocol versions and frozen per run'
else
  fail 'D28 threshold lifecycle is inconsistent with the Gate-0 contract'
fi

if ruby -ryaml -e 'd=YAML.load_file(ARGV[0]); abort unless d.is_a?(Hash) && d.fetch("references").length == 15' reference-pack/manifest.yaml >/dev/null 2>&1; then
  pass 'manifest.yaml parses and records 15 references'
else
  fail 'manifest.yaml does not parse or lacks 15 references'
fi

if python3 -m json.tool scripts/reference-sources.json >/dev/null 2>&1 \
  && python3 -m json.tool reference-pack/selection-manifest.json >/dev/null 2>&1; then
  pass 'reference configuration JSON parses'
else
  fail 'reference configuration JSON does not parse'
fi

if python3 -m py_compile scripts/bootstrap-references.py scripts/build-reference-pack.py >/dev/null 2>&1; then
  pass 'Python bootstrap and curation scripts compile'
else
  fail 'Python bootstrap or curation script does not compile'
fi

if python3 scripts/bootstrap-references.py --dry-run >/dev/null 2>&1; then
  pass 'reference bootstrap safely re-verifies all pinned sparse checkouts'
else
  fail 'reference bootstrap re-verification failed'
fi

reference_pack_output="$(python3 scripts/build-reference-pack.py --check 2>&1)"
reference_pack_rc=$?
if [[ "$reference_pack_rc" -eq 0 && "$reference_pack_output" == *"STATUS VERIFIED_MATCH"* ]]; then
  pass 'reference-pack source/map integrity status is VERIFIED_MATCH'
elif [[ "$reference_pack_output" == *"STATUS INPUT_NOT_AVAILABLE"* ]]; then
  fail 'reference-pack source/map integrity status is INPUT_NOT_AVAILABLE; this is not a verified match'
elif [[ "$reference_pack_output" == *"STATUS MISMATCH"* ]]; then
  fail 'reference-pack source/map integrity status is MISMATCH'
else
  fail "reference-pack source/map integrity check failed: ${reference_pack_output//$'\n'/; }"
fi

if git check-ignore -q external/.phase0-ignore-sentinel; then
  pass 'external/ is ignored'
else
  fail 'external/ is not ignored'
fi

if [[ -z "$(git ls-files external)" ]]; then
  pass 'no external checkout is tracked'
else
  fail 'an external checkout is tracked'
fi

if python3 - <<'PY'
import json
from pathlib import Path
data = json.loads(Path('reference-pack/selection-manifest.json').read_text())
required_headings = {
    'Source identity', 'Exact analyzed revision', 'Purpose',
    'Why it matters to this project', 'Relevant architecture', 'Data flow',
    'Relevant interfaces', 'Reuse hypothesis', 'Key files',
    'What was intentionally omitted from the curated pack',
    'Known limitations / outdated assumptions', 'Open architecture questions',
    'Verification state',
}
for ref in data['references']:
    note = Path('reference-pack') / ref['id'] / 'NOTES.md'
    if not note.is_file():
        raise SystemExit(f'missing note: {note}')
    headings = {
        line[2:].strip() for line in note.read_text(encoding='utf-8').splitlines()
        if line.startswith('# ')
    }
    if headings != required_headings:
        raise SystemExit(f'NOTES heading contract mismatch: {note}')
    if not ref.get('copy_source', True) and (Path('reference-pack') / ref['id'] / 'source').exists():
        raise SystemExit(f'prohibited raw source snapshot present: {ref["id"]}')
PY
then
  pass 'all reference notes satisfy the 13-heading contract and copy-policy boundaries hold'
else
  fail 'reference note heading or copy-policy boundary check failed'
fi

if [[ ! -e video-analyzer && -d prototypes/google-video-analyzer ]]; then
  pass 'Google Video Analyzer has one canonical prototype location'
else
  fail 'Google Video Analyzer source is duplicated or missing'
fi

prototype_env_path='prototypes/google-video-analyzer/.env.local'
prototype_env_tracked="$(git ls-files -- "$prototype_env_path")"
if [[ -n "$prototype_env_tracked" ]]; then
  fail 'prototype .env.local is tracked'
elif git check-ignore -q "$prototype_env_path"; then
  pass 'prototype .env.local path is ignored (presence optional)'
else
  fail 'prototype .env.local path is not covered by an ignore rule'
fi

if rg -q "gemini-2\.5-flash" prototypes/google-video-analyzer/api.ts \
  && rg -q 'KNOWN SECURITY/ARCHITECTURE ISSUE' prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md; then
  pass 'prototype model state and client-key issue are documented'
else
  fail 'prototype model state or client-key issue is undocumented'
fi

tracked_env_paths="$(git ls-files | rg '(^|/)\.env($|\.)' | rg -v '^\.env\.example$' || true)"
if [[ -z "$tracked_env_paths" ]]; then
  pass 'no tracked credential environment file is present'
else
  fail "tracked credential environment file(s): ${tracked_env_paths//$'\n'/, }"
fi

secret_matches="$(git grep --cached -IlE \
  -e 'AIza[0-9A-Za-z_-]{20,}' \
  -e 'AKIA[0-9A-Z]{16}' \
  -e 'ASIA[0-9A-Z]{16}' \
  -e 'gh[pousr]_[A-Za-z0-9_]{20,}' \
  -e 'github_pat_[A-Za-z0-9_]{20,}' \
  -e 'sk-[A-Za-z0-9_-]{20,}' \
  -e 'tlk_[A-Za-z0-9_-]{20,}' \
  -e 'xox[baprs]-[A-Za-z0-9-]{20,}' \
  -e '-----BEGIN( [A-Z]+)? PRIVATE KEY-----' 2>/dev/null || true)"
if [[ -z "$secret_matches" ]]; then
  pass 'high-confidence secret scan has no tracked-file matches'
else
  fail "high-confidence secret scan matched file(s): ${secret_matches//$'\n'/, }"
fi

# Source-authorization boundary. Authority is derived mechanically from the
# owner/admin portfolio authority lineage on the fixed canonical admin ref.
# No caller-selectable authority input exists. No network access occurs.
# >>> SOURCE-AUTH-PYTHON BEGIN
source_auth_rc=0
python3 - "$@" <<'SOURCE_AUTH_PY'
"""Root H source-boundary authorization resolver (embedded; stdlib only)."""

import json
import subprocess
import sys

CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"
MANIFEST_REL = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json"
)
AUTHORITY_DIR = ".orchestration/portfolios/execution-portfolio-20260924-v1/authority"
BASE_SCHEMA = "portfolio-authority-normalization.v1"
BASE_TYPE = "OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION"
BASE_STATUS = "OWNER_AUTHORIZED"
AMEND_SCHEMA = "portfolio-authority-normalization-amendment.v1"
AMEND_TYPE = "OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT"
PACKET_SCHEMA = "execution-root-task-packet.v1"
EXPANSION_SCHEMA = "portfolio-root-expansion-authorization.v1"
EXPANSION_TYPE = "OWNER_AUTHORIZED_ROOT_EXPANSION"
EXPANSION_PORTFOLIO = "execution-portfolio-20260924-v1"


class Deny(Exception):
    pass


def _run(args):
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=False)


def resolve_admin():
    p = _run(["rev-parse", CANONICAL_REF + "^{commit}"])
    if p.returncode != 0:
        raise Deny("canonical admin ref is absent or unresolvable: " + CANONICAL_REF)
    return p.stdout.strip()


def _commit_blob(commit, path):
    p = _run(["rev-parse", "%s:%s" % (commit, path)])
    if p.returncode != 0:
        raise Deny("authority artifact unresolvable: " + path)
    return p.stdout.strip()


def _commit_text(commit, path):
    p = _run(["cat-file", "blob", "%s:%s" % (commit, path)])
    if p.returncode != 0:
        raise Deny("authority artifact unreadable: " + path)
    return p.stdout


def blob_exists(sha):
    return _run(["cat-file", "-e", sha + "^{blob}"]).returncode == 0


def blob_text(sha):
    p = _run(["cat-file", "blob", sha])
    if p.returncode != 0:
        raise Deny("cited blob is not resolvable: " + sha)
    return p.stdout


def load_json(text, what):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise Deny(what + " is not valid JSON")


def load_authority(commit):
    p = _run(["cat-file", "blob", "%s:%s" % (commit, MANIFEST_REL)])
    if p.returncode != 0:
        raise Deny("anchor manifest unresolvable: " + MANIFEST_REL)
    manifest = load_json(p.stdout, "anchor manifest")

    declared = manifest.get("authority_normalization_20260925")
    if not isinstance(declared, dict):
        raise Deny("manifest does not declare an authority normalization")
    base_path = declared.get("record_path")
    base_blob = declared.get("record_blob_sha")
    if not isinstance(base_path, str) or not isinstance(base_blob, str):
        raise Deny("authority normalization declaration is incomplete")
    if _commit_blob(commit, base_path) != base_blob:
        raise Deny("base-record digest mismatch")

    record = load_json(_commit_text(commit, base_path), "base authority record")
    if record.get("schema_version") != BASE_SCHEMA:
        raise Deny("unsupported authority schema")
    if record.get("record_type") != BASE_TYPE:
        raise Deny("unsupported authority record type")
    if record.get("status") != BASE_STATUS:
        raise Deny("authority record is not owner-authorized")
    # The manifest's OWN base declaration must agree with the record it names,
    # exactly as amendment declarations are cross-checked.
    declared_schema = declared.get("record_schema_version")
    if declared_schema is not None and declared_schema != record.get("schema_version"):
        raise Deny("manifest/record base schema disagreement")
    declared_type = declared.get("record_type")
    if declared_type is not None and declared_type != record.get("record_type"):
        raise Deny("manifest/record base record type disagreement")
    declared_status = declared.get("status")
    if declared_status is not None and declared_status != record.get("status"):
        raise Deny("manifest/record base status disagreement")

    amendments = []
    seen_ordinals = []
    for index, entry in enumerate(
        manifest.get("authority_normalization_amendments_20260925") or []
    ):
        if not isinstance(entry, dict):
            raise Deny("amendment declaration is malformed")
        apath = entry.get("record_path")
        adeclared = entry.get("record_blob_sha")
        if not isinstance(apath, str) or not isinstance(adeclared, str):
            raise Deny("amendment declaration is incomplete")
        actual = _commit_blob(commit, apath)
        if actual != adeclared:
            raise Deny("amendment digest mismatch")

        # H-P2-3: manifest amendment metadata is REQUIRED. `None` is never an
        # acceptable substitute for a declared schema, type, status, identity
        # or ordinal.
        if entry.get("record_schema_version") != AMEND_SCHEMA:
            raise Deny("unsupported amendment schema in manifest")
        if entry.get("record_type") != AMEND_TYPE:
            raise Deny("unsupported amendment record type in manifest")
        if entry.get("status") != BASE_STATUS:
            raise Deny("amendment manifest status is not owner-authorized")
        declared_id = entry.get("record_id")
        if not isinstance(declared_id, str) or not declared_id:
            raise Deny("amendment manifest record_id is missing")
        declared_ordinal = entry.get("amendment_ordinal")
        if type(declared_ordinal) is not int or declared_ordinal < 1:
            raise Deny("amendment manifest ordinal is missing or malformed")
        if declared_ordinal in seen_ordinals:
            raise Deny("amendment ordinal is duplicated")
        if seen_ordinals and declared_ordinal <= seen_ordinals[-1]:
            raise Deny("amendment ordinals are not strictly increasing")
        seen_ordinals.append(declared_ordinal)

        link = entry.get("amends_record_blob_sha")
        if link != base_blob:
            raise Deny("amendment base link mismatch")

        loaded = load_json(_commit_text(commit, apath), "amendment record")
        if loaded.get("schema_version") != entry["record_schema_version"]:
            raise Deny("manifest/record amendment schema disagreement")
        if loaded.get("record_type") != entry["record_type"]:
            raise Deny("manifest/record amendment type disagreement")
        if loaded.get("status") != entry["status"]:
            raise Deny("manifest/record amendment status disagreement")
        if loaded.get("record_id") != declared_id:
            raise Deny("manifest/record amendment record_id mismatch")
        if loaded.get("amendment_ordinal") != declared_ordinal:
            raise Deny("manifest/record amendment ordinal mismatch")

        internal = (loaded.get("amends") or {}).get("amended_record_blob_sha")
        if internal is None:
            raise Deny("amendment record carries no base link")
        if internal != base_blob:
            raise Deny("amendment record base link mismatch")

        amendments.append({"index": index + 1, "blob": actual, "record": loaded})
    return manifest, record, amendments


MEMBERSHIP = "EXACT_PATH_MEMBERSHIP_IN_FROZEN_GIT_TREE"


def _digest(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


def baseline(record):
    presence = record.get("historical_source_presence") or {}
    fb = presence.get("frozen_baseline")
    if not isinstance(fb, dict):
        raise Deny("authority record lacks a frozen baseline")
    if fb.get("membership_semantics") != MEMBERSHIP:
        raise Deny("unsupported baseline membership semantics")
    if fb.get("wildcard_future_grant") is not False:
        raise Deny("baseline must not grant a wildcard future grant")
    tree = fb.get("subtree_tree_sha")
    if not isinstance(tree, str) or not tree:
        raise Deny("baseline subtree identity is missing")
    p = _run(["ls-tree", "-r", "--name-only", tree])
    if p.returncode != 0:
        raise Deny("frozen baseline subtree is not resolvable locally")
    relative = p.stdout.splitlines()
    if len(relative) != fb.get("path_count"):
        raise Deny("frozen baseline path count mismatch")
    canonical = fb.get("path_list_canonicalization") or {}
    rel_form = canonical.get("tree_relative_form") or {}
    repo_form = canonical.get("repo_relative_form") or {}
    # Both listing digests are REQUIRED. An absent digest is denied, not
    # treated as "nothing to check": an omitted digest must never widen what
    # the frozen baseline admits.
    rel_declared = rel_form.get("sha256")
    repo_declared = repo_form.get("sha256")
    if not isinstance(rel_declared, str) or not rel_declared:
        raise Deny("tree-relative listing digest is missing")
    if not isinstance(repo_declared, str) or not repo_declared:
        raise Deny("repo-relative listing digest is missing")
    if _digest("".join(n + "\n" for n in relative)) != rel_declared:
        raise Deny("tree-relative listing digest mismatch")
    if _digest("".join("src/" + n + "\n" for n in relative)) != repo_declared:
        raise Deny("repo-relative listing digest mismatch")
    return {"src/" + n for n in relative}


def _domain_matches(path, domain):
    d = str(domain).split(" if justified")[0].strip()
    if d.endswith("/**"):
        d = d[:-3]
    if d.endswith("/"):
        d = d[:-1]
    return bool(d) and (path == d or path.startswith(d + "/"))


def _resolve_pointer(obj, pointer):
    node = obj
    for part in str(pointer).strip("/").split("/"):
        if part == "":
            continue
        if part.isdigit():
            if not isinstance(node, list) or int(part) >= len(node):
                return None
            node = node[int(part)]
        else:
            if not isinstance(node, dict) or part not in node:
                return None
            node = node[part]
    return node


def post_baseline_authorized_paths(record):
    """Source-LOCAL historical paths only.

    For each source independently: validate its exact cited blob, require the
    pointer/value match, then admit a path only if that source observes it AND
    that same source's cited domain contains it. A source that claims observed
    paths without a valid citation fails closed.
    """
    presence = record.get("historical_source_presence") or {}
    authorized = set()
    for source in presence.get("post_baseline_authority_sources") or []:
        observed = set(source.get("observed_src_paths_beyond_baseline") or [])
        citation = source.get("recorded_write_domain_citation")
        if not isinstance(citation, dict):
            if observed:
                raise Deny("a post-baseline source cites no domain citation")
            continue
        cited_sha = citation.get("blob_sha")
        if not isinstance(cited_sha, str) or not cited_sha:
            raise Deny("cited write-domain preimage has no blob identity")
        if not blob_exists(cited_sha):
            raise Deny("cited write-domain preimage is not resolvable: " + cited_sha)
        cited = load_json(blob_text(cited_sha), "cited write-domain preimage")
        declared_values = citation.get("values_verbatim")
        if not isinstance(declared_values, list) or not declared_values:
            raise Deny("cited write-domain values are absent")
        node = _resolve_pointer(cited, citation.get("json_pointer", ""))
        if node is None or node != declared_values:
            raise Deny("cited pointer/value mismatch")
        domains = list(declared_values)
        for path in observed:
            if any(_domain_matches(path, d) for d in domains):
                authorized.add(path)
    return authorized


def enumerate_sources():
    p = _run(["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "src"])
    if p.returncode != 0:
        raise Deny("source enumeration failed")
    return sorted(n for n in p.stdout.split("\0") if n)


def tracked_sources():
    p = _run(["ls-files", "-z", "--", "src"])
    if p.returncode != 0:
        raise Deny("tracked source enumeration failed")
    return {n for n in p.stdout.split("\0") if n}


def emit(key, value):
    sys.stdout.write("SOURCE-AUTH %s=%s\n" % (key, value))


def current_branch():
    p = _run(["branch", "--show-current"])
    return p.stdout.strip() if p.returncode == 0 else ""


def current_root(manifest):
    branch = current_branch()
    if not branch:
        return "NOT_OBSERVED", None
    matches = [s.get("root_id") for s in manifest.get("root_slots") or []
               if s.get("root_branch") == branch]
    if not matches:
        return "NOT_OBSERVED", None
    if len(matches) > 1:
        return "AMBIGUOUS", None
    return "RESOLVED", matches[0]


def _hard_denied(record, root_id):
    authority = record.get("current_implementation_write_authority") or {}
    for entry in authority.get("roots") or []:
        if entry.get("root_id") != root_id:
            continue
        if entry.get("implementation_authorized") is not True:
            return True
        if entry.get("denial_class") == "HARD_DENIAL":
            return True
    return False


def resolved_slot(manifest, root_id, branch=None):
    """Locate the resolved root's slot.

    When `branch` is supplied the match is branch-exact, so two slots sharing a
    root_id can never lend each other domains or witnesses.
    """
    for slot in manifest.get("root_slots") or []:
        if slot.get("root_id") != root_id:
            continue
        if branch is not None and slot.get("root_branch") != branch:
            continue
        return slot
    return None


def load_validated_packet(slot, commit, *, require_domains=False):
    """H-P2-4: the task packet must be the SAME root and SAME branch before its
    domains or its witness may be used. Nothing is derived from a packet whose
    identity disagrees with the resolved manifest slot."""
    path = slot.get("task_packet")
    if not isinstance(path, str) or not path:
        raise Deny("resolved root has no task packet")
    p = _run(["cat-file", "blob", "%s:%s" % (commit, path)])
    if p.returncode != 0:
        raise Deny("task packet unresolvable")
    packet = load_json(p.stdout, "task packet")
    if packet.get("schema_version") != PACKET_SCHEMA:
        raise Deny("unsupported task packet schema")
    if packet.get("root_id") != slot.get("root_id"):
        raise Deny("task packet root_id mismatch")
    if packet.get("root_branch") != slot.get("root_branch"):
        raise Deny("task packet root_branch mismatch")
    domains = packet.get("exclusive_write_paths_or_domains")
    if require_domains:
        if not isinstance(domains, (list, tuple)) or not domains:
            raise Deny("task packet records no write domains")
        for domain in domains:
            if not isinstance(domain, str) or not domain:
                raise Deny("task packet write domain is malformed")
    return packet, list(domains or [])


def _expansion_authorizes(refdoc, slot):
    """H-P2-4: the expansion record must be the supported owner-expansion shape
    AND contain the resolved root for this exact branch. A record authorizing
    only another root never grants current write authority."""
    if refdoc.get("schema_version") != EXPANSION_SCHEMA:
        return False
    if refdoc.get("record_type") != EXPANSION_TYPE:
        return False
    if refdoc.get("portfolio_id") != EXPANSION_PORTFOLIO:
        return False
    roots = refdoc.get("roots")
    if not isinstance(roots, list):
        return False
    for entry in roots:
        if not isinstance(entry, dict):
            continue
        if entry.get("root_id") != slot.get("root_id"):
            continue
        if entry.get("branch") != slot.get("root_branch"):
            continue
        if (entry.get("goal_id") and slot.get("goal_id")
                and entry["goal_id"] != slot["goal_id"]):
            continue
        return True
    return False


def positive_current_witness(manifest, slot, commit):
    """Prove a REAL positive owner implementation-authorization witness.

    Supported archetypes, both present in current authority data:
      (a) Gate-0: the trusted manifest root slot carries gate0_authority whose
          owner_implementation_authorization_blob resolves as a blob AND appears
          in the process authority index under
          role OWNER_IMPLEMENTATION_AUTHORIZATION;
      (b) owner expansion: the validated same-root task packet carries
          authorized_by_owner_on plus an authorization_ref resolving to a
          supported owner-expansion record that names THIS root and branch.
    Anything else is NOT proven.
    """
    authority = slot.get("gate0_authority")
    if isinstance(authority, dict):
        witness = authority.get("owner_implementation_authorization_blob")
        if isinstance(witness, str) and witness and blob_exists(witness):
            index_path = f"{AUTHORITY_DIR}/process-authority-refs.json"
            p = _run(["cat-file", "blob", "%s:%s" % (commit, index_path)])
            if p.returncode == 0:
                index = load_json(p.stdout, "process authority index")
                for entries in index.values():
                    if not isinstance(entries, list):
                        continue
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        if (entry.get("role") == "OWNER_IMPLEMENTATION_AUTHORIZATION"
                                and entry.get("blob_sha") == witness):
                            return True

    packet, _ = load_validated_packet(slot, commit)
    if packet.get("authorized_by_owner_on") and packet.get("authorization_ref"):
        ref = packet["authorization_ref"]
        q = _run(["cat-file", "blob", "%s:%s" % (commit, ref)])
        if q.returncode != 0:
            return False
        return _expansion_authorizes(
            load_json(q.stdout, "authorization reference"), slot)
    return False


def current_authorized(manifest, record, root_id, commit, path, branch=None):
    if not root_id:
        return False
    if _hard_denied(record, root_id):
        return False
    authority = record.get("current_implementation_write_authority") or {}
    if authority.get("historical_presence_confers_write_authority") is not False:
        return False
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        return False
    try:
        _, domains = load_validated_packet(slot, commit, require_domains=True)
    except Deny:
        return False
    if not positive_current_witness(manifest, slot, commit):
        return False
    return any(_domain_matches(path, d) for d in domains)


def main():
    # Any authority-shape problem is fail-closed. A malformed record must never
    # produce a truncated report: D1/D6.
    shape_errors = (Deny, AttributeError, TypeError, KeyError, ValueError)
    try:
        commit = resolve_admin()
        manifest, record, amendments = load_authority(commit)
        frozen = baseline(record)
        post = post_baseline_authorized_paths(record)
    except shape_errors as denial:
        sys.stdout.write("SOURCE-AUTH DENY reason=%s\n" % str(denial))
        sys.stderr.write("FAIL  source authorization: %s\n"
                         % str(denial).replace("%", "%%"))
        return 1

    if not frozen and not post:
        sys.stdout.write("SOURCE-AUTH DENY reason=empty derived authority set\n")
        sys.stderr.write("FAIL  source authorization: empty derived authority set\n")
        return 1

    emit("admin-commit", commit)
    emit("base-record", manifest["authority_normalization_20260925"]["record_blob_sha"])
    for amendment in amendments:
        emit("amendment%d" % amendment["index"], amendment["blob"])
    emit("frozen-tree", record["historical_source_presence"]["frozen_baseline"]["subtree_tree_sha"])
    emit("baseline-paths", len(frozen))
    emit("post-baseline-paths", len(post))
    emit("remote-freshness", "NOT_OBSERVED")

    identity, root_id = current_root(manifest)
    branch = current_branch()
    emit("current-root-identity", "RESOLVED:%s" % root_id if root_id else identity)
    emit("current-write-root", root_id if root_id else "NONE")

    # Enumeration and classification are inside the handler so that a malformed
    # authority shape denies the whole boundary instead of emitting a partial
    # report.
    try:
        tracked = tracked_sources()
        unauthorized = []
        for path in enumerate_sources():
            if path not in tracked:
                classification = "UNAUTHORIZED"
            elif path in frozen or path in post:
                classification = "AUTHORIZED_HISTORICAL"
            elif current_authorized(manifest, record, root_id, commit, path,
                                    branch):
                classification = "AUTHORIZED_CURRENT"
            else:
                classification = "UNAUTHORIZED"
            sys.stdout.write("SOURCE-AUTH path=%s class=%s\n"
                             % (json.dumps(path), classification))
            if classification == "UNAUTHORIZED":
                unauthorized.append(path)
    except shape_errors as denial:
        sys.stdout.write("SOURCE-AUTH DENY reason=%s\n" % str(denial))
        sys.stderr.write("FAIL  source authorization: %s\n"
                         % str(denial).replace("%", "%%"))
        return 1

    emit("unauthorized-count", len(unauthorized))
    for path in unauthorized:
        sys.stderr.write("FAIL  unexpected source file exists outside authorized "
                         "paths: %s\n" % json.dumps(path))
    return 1 if unauthorized else 0


if __name__ == "__main__":
    sys.exit(main())
SOURCE_AUTH_PY
source_auth_rc=$?
# <<< SOURCE-AUTH-PYTHON END
if [[ $source_auth_rc -ne 0 ]]; then
  failures=$((failures + 1))
fi

if command -v gh >/dev/null 2>&1; then
  github_meta="$(gh repo view Centaurioun/video-intelligence-pipeline --json isPrivate,visibility,defaultBranchRef,url 2>/dev/null || true)"
  if [[ -n "$github_meta" ]] && python3 -c 'import json,sys; d=json.load(sys.stdin); raise SystemExit(0 if d.get("isPrivate") and d.get("visibility")=="PRIVATE" else 1)' <<<"$github_meta"; then
    pass 'GitHub repository visibility is private'
  else
    fail 'GitHub repository privacy could not be verified'
  fi
  if [[ $require_pushed -eq 1 ]]; then
    if python3 -c 'import json,sys; d=json.load(sys.stdin); b=d.get("defaultBranchRef") or {}; raise SystemExit(0 if b.get("name")=="main" else 1)' <<<"$github_meta" \
      && git ls-remote --exit-code --heads origin main >/dev/null 2>&1; then
      pass 'remote main exists and is the GitHub default branch'
    else
      fail 'remote main/default-branch verification failed'
    fi
  fi
else
  fail 'GitHub CLI is unavailable for privacy verification'
fi

if [[ $failures -gt 0 ]]; then
  printf 'Verification failed with %d failure(s).\n' "$failures" >&2
  exit 1
fi
printf 'Verification passed.\n'
