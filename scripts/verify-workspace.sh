#!/usr/bin/env bash
# Workspace verification through post-architecture audit. No repository, source,
# media, or remote mutation occurs.
set -uo pipefail

workspace_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
require_pushed=0
if [[ "${1:-}" == "--require-pushed" ]]; then
  require_pushed=1
elif [[ $# -ne 0 ]]; then
  printf 'usage: %s [--require-pushed]\n' "$0" >&2
  exit 2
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

[[ "$(git branch --show-current 2>/dev/null)" == "main" ]] && pass 'local branch is main' || fail 'local branch is not main'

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

if python3 scripts/build-reference-pack.py --check >/dev/null 2>&1; then
  pass 'reference-pack source/map integrity check passes'
else
  fail 'reference-pack source/map integrity check failed'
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

if [[ -f prototypes/google-video-analyzer/.env.local ]] && git check-ignore -q prototypes/google-video-analyzer/.env.local; then
  pass 'prototype .env.local remains local and ignored'
else
  fail 'prototype .env.local is absent or not ignored'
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
import hashlib
import os
import stat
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
CANDIDATE_AUTH_PATH = (
    AUTHORITY_DIR + "/t9-source-snapshot-candidate-authorization-20261020-v1.json"
)
CANDIDATE_AUTH_SCHEMA = "source-candidate-authorization.v1"
CANDIDATE_AUTH_TYPE = "OWNER_AUTHORIZED_CANDIDATE_SCOPED_SOURCE_AUTHORIZATION"
CANDIDATE_OWNER_WITNESS_PATH = (
    AUTHORITY_DIR + "/t9-source-snapshot-owner-witness-20261020-v1.json"
)
CANDIDATE_OWNER_WITNESS_SCHEMA = "source-candidate-owner-witness.v1"
CANDIDATE_OWNER_WITNESS_TYPE = "OWNER_AUTHORIZED_CANDIDATE_SOURCE_WITNESS"
CANDIDATE_SOURCE_PATH = "src/vip_fvs/source_snapshot.py"
CANDIDATE_OWNER_DECISION_SHA256 = (
    "a7408011450be28454c3cf615f10d8e6f63585b414c122212e7aa431a57cfee9"
)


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


def load_candidate_authorizations(manifest, admin_commit):
    """Load candidate-scoped source authority from the fixed trusted admin tree."""
    entries = manifest.get("candidate_scoped_source_authorizations", [])
    if not isinstance(entries, list):
        raise Deny("candidate authorization manifest entries are malformed")
    loaded = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise Deny("candidate authorization manifest entry is malformed")
        if (entry.get("record_path") != CANDIDATE_AUTH_PATH
                or not isinstance(entry.get("record_blob_sha"), str)
                or not isinstance(entry.get("record_id"), str)):
            raise Deny("candidate authorization manifest identity is invalid")
        blob = _commit_blob(admin_commit, CANDIDATE_AUTH_PATH)
        if blob != entry["record_blob_sha"]:
            raise Deny("candidate authorization record digest mismatch")
        auth = load_json(_commit_text(admin_commit, CANDIDATE_AUTH_PATH),
                         "candidate authorization record")
        if auth.get("schema_version") != CANDIDATE_AUTH_SCHEMA:
            raise Deny("unsupported candidate authorization schema")
        if auth.get("record_type") != CANDIDATE_AUTH_TYPE:
            raise Deny("unsupported candidate authorization record type")
        if auth.get("status") != "AUTHORIZED_CANDIDATE_ONLY":
            raise Deny("candidate authorization status is not active candidate-only")
        if auth.get("validity_status") != "ACTIVE_EXACT_CANDIDATE_ONLY":
            raise Deny("candidate authorization validity state is not active")
        if auth.get("validity_rule") != (
                "VALID_ONLY_WHILE_BRANCH_HEAD_TREE_INDEX_AND_WORKTREE_MATCH_EXACT_BINDING"):
            raise Deny("candidate authorization validity rule is unsupported")
        if auth.get("record_id") != entry["record_id"]:
            raise Deny("candidate authorization record_id mismatch")
        if auth.get("source_path") != CANDIDATE_SOURCE_PATH:
            raise Deny("candidate authorization source path is out of scope")
        if auth.get("source_mode") != "100644":
            raise Deny("candidate source mode must be 100644")
        for name in ("root_id", "task_id", "root_branch", "base_commit",
                     "candidate_commit", "candidate_tree", "source_blob_sha",
                     "task_packet_blob_sha", "owner_witness_blob_sha",
                     "owner_decision_sha256"):
            if not isinstance(auth.get(name), str) or not auth[name]:
                raise Deny("candidate authorization identity is incomplete: " + name)
        for name in ("base_commit", "candidate_commit", "candidate_tree",
                     "source_blob_sha", "task_packet_blob_sha",
                     "owner_witness_blob_sha"):
            if len(auth[name]) != 40 or any(c not in "0123456789abcdef" for c in auth[name]):
                raise Deny("candidate authorization identity is malformed: " + name)
        if auth["owner_decision_sha256"] != CANDIDATE_OWNER_DECISION_SHA256:
            raise Deny("candidate authorization is not bound to the approved Owner decision")
        if type(auth.get("source_size_bytes")) is not int or auth["source_size_bytes"] < 0:
            raise Deny("candidate source size is missing or malformed")
        if type(auth.get("revoked")) is not bool:
            raise Deny("candidate authorization revocation flag is malformed")
        if auth.get("superseded_by") is not None and not isinstance(auth.get("superseded_by"), str):
            raise Deny("candidate authorization supersession is malformed")
        expected_task_packet = (
            ".orchestration/portfolios/execution-portfolio-20260924-v1/goals/"
            + auth["task_id"] + "/task-packet.json"
        )
        if (auth.get("task_packet_path") != expected_task_packet
                or auth.get("owner_witness_path") != CANDIDATE_OWNER_WITNESS_PATH):
            raise Deny("candidate authorization evidence path is invalid")
        if auth["owner_witness_blob_sha"] != _commit_blob(
                admin_commit, CANDIDATE_OWNER_WITNESS_PATH):
            raise Deny("candidate Owner witness digest mismatch")
        witness = load_json(_commit_text(admin_commit, CANDIDATE_OWNER_WITNESS_PATH),
                            "candidate Owner witness")
        if witness.get("schema_version") != CANDIDATE_OWNER_WITNESS_SCHEMA:
            raise Deny("unsupported candidate Owner witness schema")
        if witness.get("record_type") != CANDIDATE_OWNER_WITNESS_TYPE:
            raise Deny("unsupported candidate Owner witness type")
        for name in ("owner_decision_sha256", "root_id", "task_id", "root_branch",
                     "base_commit", "candidate_commit", "candidate_tree",
                     "source_path", "source_mode", "source_blob_sha"):
            expected = auth.get(name)
            if name == "source_path":
                expected = CANDIDATE_SOURCE_PATH
            if witness.get(name) != expected:
                raise Deny("candidate Owner witness binding mismatch: " + name)
        if witness.get("validity_rule") != auth.get("validity_rule"):
            raise Deny("candidate Owner witness validity rule mismatch")
        if (witness.get("validity_status") != "ACTIVE_EXACT_CANDIDATE_ONLY"
                or auth.get("validity_status") != witness.get("validity_status")):
            raise Deny("candidate Owner witness validity state mismatch")
        key = (auth["root_id"], auth["root_branch"], auth["source_path"])
        if key in seen:
            raise Deny("candidate authorization record is duplicated")
        seen.add(key)
        loaded.append(auth)
    return loaded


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


def ignored_source_paths():
    p = _run(["ls-files", "-z", "--others", "--ignored", "--exclude-standard",
              "--", "src"])
    if p.returncode != 0:
        raise Deny("ignored source enumeration failed")
    paths = (n for n in p.stdout.split("\0") if n)
    # Python bytecode caches are ignored runtime artifacts, not candidate source.
    # Keep every other ignored path visible to the fail-closed source boundary.
    return sorted(n for n in paths if not (
        "__pycache__" in n.split("/") and n.endswith((".pyc", ".pyo"))))


def enumerate_sources():
    p = _run(["ls-files", "-z", "--cached", "--others", "--exclude-standard",
              "--", "src"])
    if p.returncode != 0:
        raise Deny("source enumeration failed")
    paths = {n for n in p.stdout.split("\0") if n}
    paths.update(ignored_source_paths())
    return sorted(paths)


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


def _candidate_git_blob_bytes(path, expected_size):
    """Hash one regular no-follow worktree file, detecting parent replacement."""
    nofollow = getattr(os, "O_NOFOLLOW", None)
    directory = getattr(os, "O_DIRECTORY", None)
    if (nofollow is None or directory is None
            or os.open not in getattr(os, "supports_dir_fd", set())):
        raise Deny("platform cannot enforce no-follow candidate source traversal")
    parts = path.split("/")
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise Deny("candidate source path is malformed")
    dir_flags = os.O_RDONLY | directory | nofollow
    file_flags = os.O_RDONLY | nofollow
    parent_fds = []

    def open_parent_chain():
        opened_dirs = []
        try:
            fd = os.open(".", dir_flags)
            opened_dirs.append(fd)
            for component in parts[:-1]:
                fd = os.open(component, dir_flags, dir_fd=fd)
                opened_dirs.append(fd)
            return opened_dirs
        except OSError:
            for fd in opened_dirs:
                os.close(fd)
            raise Deny("candidate source parent is unavailable or substituted")

    try:
        parent_fds = open_parent_chain()
    except OSError:
        raise Deny("candidate source parent is unavailable")
    fd = None
    current_parent_fds = []
    try:
        before = os.stat(parts[-1], dir_fd=parent_fds[-1], follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode):
            raise Deny("candidate source worktree path is not a regular file")
        if before.st_mode & 0o111:
            raise Deny("candidate source worktree mode is executable")
        if before.st_size != expected_size:
            raise Deny("candidate source worktree size mismatch")
        fd = os.open(parts[-1], file_flags, dir_fd=parent_fds[-1])
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (
                before.st_dev, before.st_ino):
            raise Deny("candidate source identity changed before open")
        fmt = _run(["rev-parse", "--show-object-format"])
        if fmt.returncode != 0 or fmt.stdout.strip() not in ("sha1", "sha256"):
            raise Deny("candidate Git object format is unsupported")
        digest = hashlib.new(fmt.stdout.strip())
        digest.update(b"blob " + str(expected_size).encode("ascii") + b"\0")
        remaining = expected_size
        while remaining:
            chunk = os.read(fd, min(1024 * 1024, remaining))
            if not chunk:
                raise Deny("candidate source ended before its pinned size")
            digest.update(chunk)
            remaining -= len(chunk)
        if os.read(fd, 1):
            raise Deny("candidate source grew while being read")
        after = os.fstat(fd)
        current = os.stat(parts[-1], dir_fd=parent_fds[-1], follow_symlinks=False)
        current_parent_fds = open_parent_chain()
        stable = lambda left, right: (
            left.st_dev, left.st_ino, left.st_mode, left.st_size,
            left.st_mtime_ns, left.st_ctime_ns,
        ) == (
            right.st_dev, right.st_ino, right.st_mode, right.st_size,
            right.st_mtime_ns, right.st_ctime_ns,
        )
        same_parents = len(parent_fds) == len(current_parent_fds) and all(
            (os.fstat(left).st_dev, os.fstat(left).st_ino)
            == (os.fstat(right).st_dev, os.fstat(right).st_ino)
            for left, right in zip(parent_fds, current_parent_fds)
        )
        if not same_parents or not stable(opened, after) or not stable(after, current):
            raise Deny("candidate source changed during verification")
        return digest.hexdigest()
    except OSError:
        raise Deny("candidate source path changed during verification")
    finally:
        if fd is not None:
            os.close(fd)
        for fd in current_parent_fds:
            os.close(fd)
        for fd in parent_fds:
            os.close(fd)


def candidate_worktree_matches(auth):
    """Require the checked-out HEAD, index and working file to be the exact candidate."""
    if current_branch() != auth["root_branch"]:
        return False
    head = _run(["rev-parse", "HEAD^{commit}"])
    tree = _run(["rev-parse", "HEAD^{tree}"])
    if head.returncode != 0 or head.stdout.strip() != auth["candidate_commit"]:
        return False
    if tree.returncode != 0 or tree.stdout.strip() != auth["candidate_tree"]:
        return False
    base_type = _run(["cat-file", "-t", auth["base_commit"]])
    candidate_type = _run(["cat-file", "-t", auth["candidate_commit"]])
    if (base_type.returncode != 0 or base_type.stdout.strip() != "commit"
            or candidate_type.returncode != 0 or candidate_type.stdout.strip() != "commit"):
        return False
    ancestor = _run(["merge-base", "--is-ancestor", auth["base_commit"],
                     auth["candidate_commit"]])
    if ancestor.returncode != 0 or auth["base_commit"] == auth["candidate_commit"]:
        return False

    entry = _run(["ls-tree", "-z", auth["candidate_commit"], "--", auth["source_path"]])
    if entry.returncode != 0:
        return False
    lines = [line for line in entry.stdout.split("\0") if line]
    if len(lines) != 1:
        return False
    meta, separator, listed_path = lines[0].partition("\t")
    fields = meta.split()
    if (not separator or listed_path != auth["source_path"] or len(fields) != 3
            or fields[0] != auth["source_mode"] or fields[1] != "blob"
            or fields[2] != auth["source_blob_sha"]):
        return False

    index_entry = _run(["ls-files", "--stage", "-z", "--", auth["source_path"]])
    if index_entry.returncode != 0:
        return False
    staged = [line for line in index_entry.stdout.split("\0") if line]
    if len(staged) != 1:
        return False
    staged_meta, separator, staged_path = staged[0].partition("\t")
    staged_fields = staged_meta.split()
    if (not separator or staged_path != auth["source_path"] or len(staged_fields) != 3
            or staged_fields[0] != auth["source_mode"]
            or staged_fields[1] != auth["source_blob_sha"] or staged_fields[2] != "0"):
        return False
    # Candidate-bound authorization requires a clean source tree, not merely
    # a clean target file. A sibling source edit can change the implementation
    # context while leaving the authorized blob untouched.
    status = _run(["status", "--porcelain=v1", "--untracked-files=all", "--", "src"])
    if status.returncode != 0 or status.stdout or ignored_source_paths():
        return False
    try:
        return _candidate_git_blob_bytes(auth["source_path"],
                                          auth["source_size_bytes"]) == auth["source_blob_sha"]
    except Deny:
        return False


def candidate_authorized(auths, manifest, record, root_id, branch, path, admin_commit):
    """Authorize one exact source blob at one exact, clean candidate commit."""
    matching = [a for a in auths if a.get("source_path") == path]
    if not matching:
        return False
    if len(matching) != 1:
        raise Deny("candidate authorization record is duplicated")
    auth = matching[0]
    if auth.get("root_id") != root_id or auth.get("root_branch") != branch:
        return False
    if _hard_denied(record, root_id):
        return False
    if auth.get("revoked") is not False or auth.get("superseded_by") is not None:
        return False
    if auth.get("validity_status") != "ACTIVE_EXACT_CANDIDATE_ONLY":
        return False
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None or slot.get("task_packet") != auth.get("task_packet_path"):
        return False
    try:
        packet, domains = load_validated_packet(slot, admin_commit, require_domains=True)
    except Deny:
        return False
    if _commit_blob(admin_commit, auth["task_packet_path"]) != auth["task_packet_blob_sha"]:
        return False
    packet_bindings = {
        "root_id": "root_id",
        "root_branch": "root_branch",
        "task_id": "task_id",
        "base_commit": "base_commit",
        "candidate_commit": "candidate_commit",
        "candidate_tree": "candidate_tree",
        "candidate_source_blob_sha": "source_blob_sha",
        "owner_decision_sha256": "owner_decision_sha256",
        "validity_status": "validity_status",
        "validity_rule": "validity_rule",
    }
    for packet_name, auth_name in packet_bindings.items():
        if packet.get(packet_name) != auth.get(auth_name):
            return False
    if packet.get("candidate_source_path") != path or domains != [path]:
        return False
    return candidate_worktree_matches(auth)


def main():
    # Any authority-shape problem is fail-closed. A malformed record must never
    # produce a truncated report: D1/D6.
    shape_errors = (Deny, AttributeError, TypeError, KeyError, ValueError)
    try:
        commit = resolve_admin()
        manifest, record, amendments = load_authority(commit)
        candidate_auths = load_candidate_authorizations(manifest, commit)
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
    emit("candidate-authorizations", len(candidate_auths))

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
            elif any(a.get("source_path") == path for a in candidate_auths):
                classification = (
                    "AUTHORIZED_CANDIDATE"
                    if candidate_authorized(candidate_auths, manifest, record,
                                            root_id, branch, path, commit)
                    else "UNAUTHORIZED"
                )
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
