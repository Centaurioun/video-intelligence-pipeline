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
  -e '(^|[^[:alnum:]])sk-[A-Za-z0-9_-]{20,}' \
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

import importlib.util
import json
import os
import re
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
TRANSFER_SCHEMA = "portfolio-current-write-transfer.v1"
TRANSFER_TYPE = "OWNER_AUTHORIZED_CURRENT_WRITE_TRANSFER"
MUTATION_V1_SCHEMA = "root-h-mutation-base.v1"
MUTATION_V1_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-mutation-task-packet.v1.schema.json"
PACKET_SCHEMA = "execution-root-task-packet.v1"
EXPANSION_SCHEMA = "portfolio-root-expansion-authorization.v1"
EXPANSION_TYPE = "OWNER_AUTHORIZED_ROOT_EXPANSION"
EXPANSION_PORTFOLIO = "execution-portfolio-20260924-v1"
MUTATION_V2_SCHEMA = "root-h-mutation-base.v2"
MUTATION_V2_PACKET_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-mutation-task-packet.v2.schema.json"
MUTATION_V2_OBSERVATION_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-mutation-base-observation.v1.schema.json"
MUTATION_V2_ACCEPTANCE_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-accepted-mutation-base.v2.schema.json"
MUTATION_V2_OWNER_WITNESS_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-owner-decision-witness.v1.schema.json"
MUTATION_V2_OWNER_WITNESS_REGISTRY_PATH = AUTHORITY_DIR + "/root-h-owner-decision-witness-registry-20261023-v1.json"
MUTATION_V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH = AUTHORITY_DIR + "/schemas/root-h-owner-decision-witness-registry.v1.schema.json"


class Deny(Exception):
    pass


def _run(args):
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=False)


def _run_bytes(args):
    return subprocess.run(["git", *args], capture_output=True, check=False)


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


def _validated_current_write_domains(domains):
    """Parse prospective domains with recursion only when explicitly marked."""
    if not isinstance(domains, (list, tuple)) or not domains:
        raise Deny("current write domains are missing")
    parsed, seen = [], set()
    for domain in domains:
        if not isinstance(domain, str) or not domain or domain.strip() != domain:
            raise Deny("current write domain is malformed")
        recursive = domain.endswith("/**")
        base = domain[:-3] if recursive else domain
        if (not base.startswith(("src/", "tests/", "schemas/", "scripts/", "docs/"))
                or "\\" in base or "//" in base
                or any(part in ("", ".", "..") for part in base.split("/"))
                or any(ch in base for ch in "*?[]")
                or any(ord(ch) < 32 for ch in base)
                or " if justified" in domain or domain in seen):
            raise Deny("current write domain is malformed")
        seen.add(domain)
        parsed.append((base, recursive))
    return parsed


def _current_write_domain_matches(path, domains):
    if (not isinstance(path, str) or not path or "\\" in path or "//" in path
            or any(part in ("", ".", "..") for part in path.split("/"))
            or any(ch in path for ch in "*?[]")):
        return False
    return any(path == base or (recursive and path.startswith(base + "/"))
               for base, recursive in domains)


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
    normal = _run(["ls-files", "-z", "--cached", "--others",
                   "--exclude-standard", "--", "src"])
    ignored = _run(["ls-files", "-z", "--cached", "--others", "--ignored",
                    "--exclude-standard", "--", "src"])
    if normal.returncode != 0 or ignored.returncode != 0:
        raise Deny("source enumeration failed")
    return sorted(set(item for item in normal.stdout.split("\0") if item)
                  | set(item for item in ignored.stdout.split("\0") if item))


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


def resolved_slot(manifest, root_id, branch=None, goal_id=None):
    """Locate the resolved root's slot.

    When `branch` is supplied the match is branch-exact, so two slots sharing a
    root_id can never lend each other domains or witnesses.
    """
    matches = []
    for slot in manifest.get("root_slots") or []:
        if slot.get("root_id") != root_id:
            continue
        if branch is not None and slot.get("root_branch") != branch:
            continue
        if goal_id is not None and slot.get("goal_id") != goal_id:
            continue
        matches.append(slot)
    return matches[0] if len(matches) == 1 else None


def load_validated_packet(slot, commit, *, require_domains=False,
                          expected_goal_id=None):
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
    expected_goal = expected_goal_id or slot.get("goal_id")
    if expected_goal is not None and packet.get("goal_id") != expected_goal:
        raise Deny("task packet goal_id mismatch")
    domains = packet.get("exclusive_write_paths_or_domains")
    if require_domains:
        if not isinstance(domains, (list, tuple)) or not domains:
            raise Deny("task packet records no write domains")
        for domain in domains:
            if not isinstance(domain, str) or not domain:
                raise Deny("task packet write domain is malformed")
    return packet, list(domains or [])


def _expansion_authorizes(refdoc, slot, required_path=None):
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
    if isinstance(roots, list):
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
    if (refdoc.get("status") != "OWNER_AUTHORIZED"
            or refdoc.get("root_id") != slot.get("root_id")
            or refdoc.get("goal_id") != slot.get("goal_id")
            or refdoc.get("root_branch") != slot.get("root_branch")
            or not isinstance(required_path, str)
            or not required_path.startswith("tests/")):
        return False
    flags = refdoc.get("authorization_flags")
    exact_paths = refdoc.get("exact_write_paths")
    if (not isinstance(flags, dict)
            or flags.get("TEST_ONLY_REMEDIATION_AUTHORIZED") is not True
            or flags.get("VERIFIER_SCRIPT_MUTATION_AUTHORIZED") is not False
            or not isinstance(exact_paths, list) or not exact_paths):
        return False
    seen = set()
    for path in exact_paths:
        if (not isinstance(path, str) or not path or path.strip() != path
                or path.endswith("/") or "\\" in path or "//" in path
                or any(part in ("", ".", "..") for part in path.split("/"))
                or any(ch in path for ch in "*?[]")
                or any(ord(ch) < 32 for ch in path)
                or not path.startswith(("src/", "tests/", "schemas/", "scripts/",
                                        "docs/", ".orchestration/"))
                or path in seen):
            return False
        seen.add(path)
    return required_path in seen


def positive_current_witness(manifest, slot, commit, required_path=None):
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
            load_json(q.stdout, "authorization reference"), slot,
            required_path=required_path)
    return False


def current_authorized(manifest, record, root_id, commit, path, branch=None,
                       transfers=None, goal_id=None):
    if not root_id:
        return False
    if _hard_denied(record, root_id):
        return False
    authority = record.get("current_implementation_write_authority") or {}
    if authority.get("historical_presence_confers_write_authority") is not False:
        return False
    slot = resolved_slot(manifest, root_id, branch, goal_id)
    if slot is None:
        return False
    try:
        _, domains = load_validated_packet(slot, commit, require_domains=True,
                                           expected_goal_id=slot.get("goal_id"))
    except Deny:
        return False
    if not positive_current_witness(manifest, slot, commit, required_path=path):
        return False
    if any(transfer.get("predecessor") == {
            "root_id": root_id, "goal_id": slot.get("goal_id"),
            "branch": branch} and path in transfer.get("paths", [])
           for transfer in transfers or []):
        return False
    try:
        parsed = _validated_current_write_domains(domains)
    except Deny:
        return False
    return _current_write_domain_matches(path, parsed)


def _transfer_identity(value):
    fields = {"root_id", "goal_id", "branch"}
    if not isinstance(value, dict) or set(value) != fields:
        raise Deny("current-write transfer identity is malformed")
    if any(not isinstance(value.get(key), str) or not value[key]
           for key in fields):
        raise Deny("current-write transfer identity is incomplete")
    return {key: value[key] for key in ("root_id", "goal_id", "branch")}


def _transfer_paths(value):
    if not isinstance(value, list) or not value:
        raise Deny("current-write transfer paths are missing")
    result = []
    for path in value:
        if (not isinstance(path, str) or not path.startswith(
                ("src/", "tests/", "schemas/", "scripts/", "docs/"))
                or path.endswith("/") or any(ch in path for ch in "*?[]")
                or "\\" in path or "//" in path
                or any(part in ("", ".", "..") for part in path.split("/"))
                or path in result):
            raise Deny("current-write transfer path is not an exact canonical path")
        result.append(path)
    return result


def _predecessor_domains(value):
    if not isinstance(value, (list, tuple)) or not value:
        raise Deny("current-write transfer predecessor domain is malformed")
    source, admin, seen = [], [], set()
    for domain in value:
        if not isinstance(domain, str) or not domain or domain in seen:
            raise Deny("current-write transfer predecessor domain is malformed")
        seen.add(domain)
        if domain.startswith(".orchestration/"):
            if (domain.endswith("/") or "\\" in domain or "//" in domain
                    or any(p in ("", ".", "..") for p in domain.split("/"))
                    or any(c in domain for c in "*?[]")
                    or any(ord(c) < 32 for c in domain)):
                raise Deny("current-write transfer predecessor domain is malformed")
            admin.append((domain, False))
        else:
            source.append(domain)
    return (_validated_current_write_domains(source) if source else []) + admin


def validated_current_write_transfers(manifest, record, amendments, commit):
    """Validate a sequential, exact-path owner transfer chain for future writes."""
    result, previous, sequence = [], None, 1
    seen_pairs, claimed = set(), set()
    roots = (record.get("current_implementation_write_authority") or {}).get("roots") or []
    for amendment in amendments:
        transfer = amendment["record"].get("current_write_transfer")
        if transfer is None:
            continue
        expected_fields = {"schema_version", "record_type", "effective_scope",
                           "sequence", "previous_transfer_record_blob_sha",
                           "owner_authorization", "predecessor", "successor",
                           "write_paths"}
        if not isinstance(transfer, dict) or set(transfer) != expected_fields:
            raise Deny("current-write transfer shape is unsupported")
        if (transfer.get("schema_version") != TRANSFER_SCHEMA
                or transfer.get("record_type") != TRANSFER_TYPE
                or transfer.get("effective_scope") != "PROSPECTIVE_CURRENT_WRITE_ONLY"
                or type(transfer.get("sequence")) is not int
                or transfer.get("sequence") != sequence
                or transfer.get("previous_transfer_record_blob_sha") != previous):
            raise Deny("current-write transfer chain is stale or malformed")
        owner = transfer.get("owner_authorization")
        if (not isinstance(owner, dict) or set(owner) != {"decision_id", "prospective"}
                or not isinstance(owner.get("decision_id"), str)
                or not owner["decision_id"] or owner.get("prospective") is not True):
            raise Deny("current-write transfer lacks prospective owner authorization")
        predecessor = _transfer_identity(transfer.get("predecessor"))
        successor = _transfer_identity(transfer.get("successor"))
        if predecessor == successor or predecessor["root_id"] == successor["root_id"]:
            raise Deny("current-write transfer identities collide")
        pair = (tuple(sorted(predecessor.items())), tuple(sorted(successor.items())))
        if pair in seen_pairs:
            raise Deny("current-write transfer pair is replayed")
        paths = _transfer_paths(transfer.get("write_paths"))
        claims = {(tuple(sorted(predecessor.items())), path) for path in paths}
        if claims & claimed:
            raise Deny("current-write predecessor path is transferred more than once")
        def find_slot(identity):
            return [slot for slot in manifest.get("root_slots") or []
                    if slot.get("root_id") == identity["root_id"]
                    and slot.get("goal_id") == identity["goal_id"]
                    and slot.get("root_branch") == identity["branch"]]
        old_slots, new_slots = find_slot(predecessor), find_slot(successor)
        if len(old_slots) != 1 or len(new_slots) != 1:
            raise Deny("current-write transfer root/goal/branch binding is unresolved")
        old_packet, old_domains = load_validated_packet(
            old_slots[0], commit, require_domains=True,
            expected_goal_id=predecessor["goal_id"])
        packet, new_domains = load_validated_packet(
            new_slots[0], commit, require_domains=True,
            expected_goal_id=successor["goal_id"])
        if old_packet.get("goal_id") != predecessor["goal_id"] or packet.get("goal_id") != successor["goal_id"]:
            raise Deny("current-write transfer packet identity mismatch")
        new_exact = set(_transfer_paths(new_domains))
        prior = _predecessor_domains(old_domains)
        overlaps = {path for path in new_exact
                    if _current_write_domain_matches(path, prior)}
        already = {path for t in result if t["predecessor"] == predecessor
                   for path in t["paths"]}
        remaining = overlaps - already
        if not remaining or set(paths) != remaining:
            raise Deny("current-write transfer must cover the exact residual overlap")
        prior_roots = [entry for entry in roots
                       if entry.get("root_id") == predecessor["root_id"]]
        if prior_roots:
            if (len(prior_roots) != 1
                    or prior_roots[0].get("implementation_authorized") is not True
                    or prior_roots[0].get("denial_class") == "HARD_DENIAL"):
                raise Deny("transfer predecessor has no positive prior grant")
        elif not all(positive_current_witness(
                manifest, old_slots[0], commit, required_path=path) for path in paths):
            raise Deny("transfer predecessor has no positive owner witness")
        result.append({"predecessor": predecessor, "successor": successor,
                       "paths": paths, "blob": amendment["blob"]})
        seen_pairs.add(pair)
        claimed.update(claims)
        previous = amendment["blob"]
        sequence += 1
    return result


def dependency_authorized(manifest, record, root_id, commit, path, branch,
                          transfers=None):
    """Classify an exact source blob consumed from a bound authorized dependency."""
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        return False
    try:
        packet, domains = load_validated_packet(slot, commit, require_domains=True)
        own_domains = _validated_current_write_domains(domains)
    except Deny:
        return False
    if _current_write_domain_matches(path, own_domains):
        return False
    refs = packet.get("source_dependency_refs")
    if refs is None:
        return False
    if not isinstance(refs, list):
        raise Deny("source dependency refs are malformed")
    dependencies = packet.get("dependencies")
    if not isinstance(dependencies, list):
        raise Deny("source dependency refs have no dependency list")
    candidate_pins = []
    for item in dependencies:
        sha = item.get("candidate_sha") if isinstance(item, dict) else None
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise Deny("source dependency list contains malformed entries")
        candidate_pins.append(sha)
    matching = []
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {
                "candidate_sha", "root_id", "goal_id", "branch", "paths"}:
            raise Deny("source dependency ref has unsupported fields")
        candidate, owner_root = ref.get("candidate_sha"), ref.get("root_id")
        owner_goal, owner_branch, entries = (ref.get("goal_id"), ref.get("branch"),
                                             ref.get("paths"))
        if (not isinstance(candidate, str) or not re.fullmatch(r"[0-9a-f]{40}", candidate)
                or candidate_pins.count(candidate) != 1
                or not isinstance(owner_root, str) or not owner_root or owner_root == root_id
                or not isinstance(owner_goal, str) or not owner_goal
                or not isinstance(owner_branch, str) or not owner_branch
                or not isinstance(entries, list) or not entries):
            raise Deny("source dependency ref identity is incomplete or unbound")
        if _run(["check-ref-format", "refs/heads/" + owner_branch]).returncode:
            raise Deny("source dependency branch is not a valid ref")
        if (_run(["cat-file", "-e", candidate + "^{commit}"]).returncode
                or _run(["merge-base", "--is-ancestor", candidate, "HEAD"]).returncode):
            raise Deny("source dependency candidate is absent from task lineage")
        heads = []
        for refname in ("refs/heads/" + owner_branch,
                        "refs/remotes/origin/" + owner_branch):
            probe = _run(["rev-parse", "--verify", refname + "^{commit}"])
            if not probe.returncode:
                heads.append(probe.stdout.strip())
        if not heads or not any(not _run(["merge-base", "--is-ancestor",
                                           candidate, head]).returncode for head in heads):
            raise Deny("source dependency candidate is not on its bound branch")
        owner_slots = [candidate_slot for candidate_slot in manifest.get("root_slots") or []
                       if candidate_slot.get("root_id") == owner_root
                       and candidate_slot.get("goal_id") == owner_goal
                       and candidate_slot.get("root_branch") == owner_branch]
        if not owner_slots:
            raise Deny("source dependency owner identity is unresolved")
        if len(owner_slots) != 1:
            raise Deny("source dependency owner identity is ambiguous")
        owner_slot = owner_slots[0]
        try:
            owner_packet, _ = load_validated_packet(
                owner_slot, commit, expected_goal_id=owner_goal)
        except Deny as exc:
            raise Deny("source dependency owner task packet identity is invalid") from exc
        if owner_packet.get("goal_id") != owner_goal:
            raise Deny("source dependency owner task packet goal_id mismatch")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"path", "blob_sha"}:
                raise Deny("source dependency path entry is malformed")
            dependency_path, blob_sha = entry.get("path"), entry.get("blob_sha")
            if (not isinstance(dependency_path, str) or not dependency_path.startswith("src/")
                    or dependency_path.endswith("/") or "\\" in dependency_path
                    or "//" in dependency_path
                    or any(part in ("", ".", "..") for part in dependency_path.split("/"))
                    or not isinstance(blob_sha, str)
                    or not re.fullmatch(r"[0-9a-f]{40}", blob_sha)):
                raise Deny("source dependency path identity is malformed")
            if dependency_path != path:
                continue
            if not current_authorized(manifest, record, owner_root, commit,
                                      dependency_path, owner_branch, transfers,
                                      owner_goal):
                raise Deny("source dependency owner is not authorized for exact path")
            dependency_blob = _run(["rev-parse", candidate + ":" + path])
            current_blob = _run(["rev-parse", "HEAD:" + path])
            if (not dependency_blob.returncode and not current_blob.returncode
                    and dependency_blob.stdout.strip() == blob_sha
                    and current_blob.stdout.strip() == blob_sha):
                matching.append((candidate, owner_root, blob_sha))
    if len(matching) > 1:
        raise Deny("source dependency path has ambiguous positive owners")
    return len(matching) == 1


def _root_h_owner_witness_helper():
    path = os.path.abspath(os.path.join(os.getcwd(), "scripts",
                                        "root_h_owner_witness.py"))
    if os.path.islink(path) or os.path.realpath(path) != path or not os.path.isfile(path):
        raise Deny("Root-H Owner witness helper is absent or indirect")
    spec = importlib.util.spec_from_file_location("root_h_owner_witness", path)
    if spec is None or spec.loader is None:
        raise Deny("Root-H Owner witness helper cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Deny("Root-H Owner witness helper failed to load") from exc
    return module


def _validate_v2_owner_decision_witness(admin_commit, trust, acceptance,
                                       expected, task_paths):
    """Validate a v2 witness only from independently verified trust objects.

    Admin-pinned JSON is not an independent trust source. The operational
    resolver currently has no OS-backed anchor, protected clock, or checkpoint
    floor provider, so a serialized trust claim must always fail closed here.
    """
    helper = _root_h_owner_witness_helper()
    # There is intentionally no admin-record or environment seam for this
    # object. An external protected provider is not implemented in this scope.
    serialized_trust = None
    intent = acceptance.get("consumer_intent") if isinstance(acceptance, dict) else None
    envelope = acceptance.get("decision_envelope") if isinstance(acceptance, dict) else None
    requested = dict(expected) if isinstance(expected, dict) else {}
    requested["source_write_paths"] = task_paths
    try:
        return helper.validate_live_owner_decision_witness(
            serialized_trust, intent, envelope, requested)
    except helper.WitnessError as exc:
        raise Deny(str(exc)) from exc


def _v2_schema(admin_commit, path, schema_id):
    path = _v2_admin_path(path, "v2 schema path")
    if not path.startswith(AUTHORITY_DIR + "/schemas/"):
        raise Deny("v2 schema path is outside the fixed authority namespace")
    schema = load_json(_commit_text(admin_commit, path), "Root-H v2 schema")
    if (schema.get("$id") != schema_id or schema.get("type") != "object"
            or schema.get("additionalProperties") is not False
            or not isinstance(schema.get("required"), list)
            or not isinstance(schema.get("properties"), dict)):
        raise Deny("Root-H v2 schema is unsupported or open-ended")
    return schema


def _v2_validate_object(value, schema, label):
    if not isinstance(value, dict):
        raise Deny(label + " is not an object")
    required = schema.get("required")
    properties = schema.get("properties")
    if not isinstance(required, list) or not isinstance(properties, dict):
        raise Deny(label + " schema is malformed")
    if any(key not in value for key in required):
        raise Deny(label + " omits a required field")
    if schema.get("additionalProperties") is False and any(
            key not in properties for key in value):
        raise Deny(label + " contains an unsupported field")
    for key, item in value.items():
        rule = properties.get(key)
        if rule is None:
            continue
        if not isinstance(rule, dict):
            raise Deny(label + " field schema is malformed: " + key)
        if "const" in rule and item != rule["const"]:
            raise Deny(label + " constant mismatch: " + key)
        if "enum" in rule and item not in rule["enum"]:
            raise Deny(label + " enum mismatch: " + key)
        if "oneOf" in rule:
            _v2_validate_value(item, rule, label + "." + key)
            continue
        kind = rule.get("type")
        valid = {
            "string": isinstance(item, str),
            "object": isinstance(item, dict),
            "array": isinstance(item, list),
            "boolean": type(item) is bool,
            "integer": type(item) is int,
        }
        if kind in valid and not valid[kind]:
            raise Deny(label + " field type mismatch: " + key)
        if kind == "object" and isinstance(item, dict) and (
                "properties" in rule or "required" in rule
                or rule.get("additionalProperties") is False):
            _v2_validate_object(item, rule, label + "." + key)
        if kind == "array" and isinstance(item, list):
            if len(item) < rule.get("minItems", 0):
                raise Deny(label + " array is too short: " + key)
            if rule.get("uniqueItems") is True and len({
                    json.dumps(value, sort_keys=True) for value in item}) != len(item):
                raise Deny(label + " array contains duplicates: " + key)
            item_schema = rule.get("items")
            if isinstance(item_schema, dict):
                for index, element in enumerate(item):
                    _v2_validate_value(element, item_schema,
                                       "%s.%s[%s]" % (label, key, index))
    return value


def _v2_validate_value(value, schema, label):
    if not isinstance(schema, dict):
        raise Deny(label + " schema is malformed")
    if "oneOf" in schema:
        alternatives = schema.get("oneOf")
        if not isinstance(alternatives, list):
            raise Deny(label + " oneOf schema is malformed")
        matches = 0
        for alternative in alternatives:
            try:
                _v2_validate_value(value, alternative, label)
                matches += 1
            except Deny:
                continue
        if matches != 1:
            raise Deny(label + " must match exactly one schema alternative")
        return
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            raise Deny(label + " is not an object")
        if ("properties" in schema or "required" in schema
                or schema.get("additionalProperties") is False):
            _v2_validate_object(value, schema, label)
    elif kind == "string":
        if not isinstance(value, str):
            raise Deny(label + " is not a string")
        if "const" in schema and value != schema["const"]:
            raise Deny(label + " constant mismatch")
        if "enum" in schema and value not in schema["enum"]:
            raise Deny(label + " enum mismatch")
    elif kind == "array":
        if not isinstance(value, list) or len(value) < schema.get("minItems", 0):
            raise Deny(label + " array shape mismatch")
        if schema.get("uniqueItems") is True and len({
                json.dumps(item, sort_keys=True) for item in value}) != len(value):
            raise Deny(label + " array contains duplicates")
        if isinstance(schema.get("items"), dict):
            for index, item in enumerate(value):
                _v2_validate_value(item, schema["items"], "%s[%s]" % (label, index))
    elif kind == "boolean" and type(value) is not bool:
        raise Deny(label + " is not a boolean")
    elif kind == "integer" and type(value) is not int:
        raise Deny(label + " is not an integer")
    elif kind == "null" and value is not None:
        raise Deny(label + " is not null")
    elif kind not in {None, "string", "object", "array", "boolean", "integer", "null"}:
        raise Deny(label + " schema type is unsupported")


def _v2_admin_path(path, label):
    if (not isinstance(path, str) or not path.startswith(AUTHORITY_DIR + "/")
            or "\\" in path or any(ord(ch) < 32 for ch in path)
            or any(part in ("", ".", "..") for part in path.split("/"))):
        raise Deny(label + " is outside the canonical authority namespace")
    return path


def _v2_exact_paths(paths, label):
    if not isinstance(paths, list) or not paths:
        raise Deny(label + " must be a nonempty path list")
    result = []
    for path in paths:
        if (not isinstance(path, str) or not path or path.startswith("/")
                or "\\" in path or any(ord(ch) < 32 for ch in path)
                or any(ch in path for ch in "*?[]")
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise Deny(label + " contains a noncanonical or wildcard path")
        result.append(path)
    return sorted(result)


def _v2_commit_tree(commit, tree_sha):
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise Deny("v2 selected commit is malformed")
    kind = _run(["cat-file", "-t", commit])
    tree = _run(["rev-parse", commit + "^{tree}"])
    ancestor = _run(["merge-base", "--is-ancestor", commit, "HEAD"])
    if kind.returncode or kind.stdout.strip() != "commit":
        raise Deny("v2 selected commit is not available")
    if tree.returncode or tree.stdout.strip() != tree_sha:
        raise Deny("v2 selected commit tree does not match its observation")
    if ancestor.returncode:
        raise Deny("v2 selected commit is not an ancestor of the candidate")


def _nul_src_paths(command):
    result = _run_bytes(command)
    if result.returncode:
        raise Deny("source mutation inventory failed")
    if result.stdout and not result.stdout.endswith(b"\0"):
        raise Deny("source mutation Git output is missing its NUL terminator")
    paths = set()
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        try:
            path = raw.decode("utf-8", "strict")
        except UnicodeDecodeError as exc:
            raise Deny("source mutation path is not valid UTF-8") from exc
        if (not path.startswith("src/") or "\\" in path
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise Deny("source mutation path is non-canonical")
        paths.add(path)
    return paths


def _source_mutation_paths(base):
    """Collect source edits from committed, staged, worktree, and untracked state."""
    commands = (
        ["diff", "--name-only", "-z", "--no-renames", base, "HEAD", "--", "src/"],
        ["diff", "--cached", "--name-only", "-z", "--no-renames", "--", "src/"],
        ["diff", "--name-only", "-z", "--no-renames", "--", "src/"],
        ["ls-files", "--others", "--exclude-standard", "-z", "--", "src/"],
        ["ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", "src/"],
    )
    paths = set()
    for args in commands:
        paths.update(_nul_src_paths(args))
    return sorted(paths)


def _validate_mutation_packet_v1(manifest, root_id, admin_commit, branch):
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        raise Deny("mutation root/branch/goal slot is absent or ambiguous")
    packet, domains = load_validated_packet(
        slot, admin_commit, require_domains=True,
        expected_goal_id=slot.get("goal_id"))
    if (packet.get("mutation_base_schema") != MUTATION_V1_SCHEMA
            or packet.get("mutation_base_schema_path") != MUTATION_V1_SCHEMA_PATH):
        raise Deny("task packet has no supported immutable v1 mutation-base contract")
    schema = load_json(_commit_text(admin_commit, MUTATION_V1_SCHEMA_PATH),
                       "v1 mutation task-packet schema")
    required, properties = schema.get("required"), schema.get("properties")
    authority_fields = {
        "schema_version", "task_id", "portfolio_id", "root_id", "goal_id",
        "branch", "root_branch", "base_sha", "root_base_sha",
        "implementation_base_sha", "mutation_base_sha", "mutation_base_schema",
        "mutation_base_schema_path", "mutation_base_selection",
        "exclusive_write_paths_or_domains", "exclusive_write_paths_or_domains_state",
        "authorized_by_owner_on", "authorization_ref", "assigned_writer",
        "implementation_authorized", "current_implementation_write_authorized",
        "direct_product_mutation_authorized", "historical_source_presence_authorized",
        "canonical_main_integration_authorized", "gate_promotion_authorized",
        "wildcard_source_grants_authorized", "product_paths", "test_paths",
        "source_mutation_scope",
    }
    if (schema.get("$id") != "root-h-mutation-task-packet.v1"
            or schema.get("type") != "object"
            or schema.get("additionalProperties") is not False
            or not isinstance(required, list) or not isinstance(properties, dict)
            or not authority_fields.issubset(required)
            or any(key not in packet for key in required)
            or any(key not in properties for key in packet)):
        raise Deny("v1 mutation packet schema is unsupported or incomplete")
    for key, rule in properties.items():
        if isinstance(rule, dict) and "const" in rule and key in packet:
            if packet[key] != rule["const"]:
                raise Deny("v1 task packet frozen field mismatch: " + key)
    selection = packet.get("mutation_base_selection")
    selection_rule = properties.get("mutation_base_selection")
    writer = packet.get("assigned_writer")
    writer_rule = properties.get("assigned_writer")
    writer_fields = {"thread_id", "host_id", "worktree_path", "branch", "base_sha"}
    if (not isinstance(selection, dict) or not isinstance(selection_rule, dict)
            or selection_rule.get("type") != "object"
            or selection_rule.get("additionalProperties") is not False
            or any(key not in selection_rule.get("required", []) for key in selection)
            or any(key not in selection_rule.get("properties", {}) for key in selection)):
        raise Deny("v1 mutation-base selection schema is malformed")
    for key, rule in selection_rule.get("properties", {}).items():
        if isinstance(rule, dict) and "const" in rule and selection.get(key) != rule["const"]:
            raise Deny("v1 mutation-base selection mismatch: " + key)
    if (not isinstance(writer, dict) or set(writer) != writer_fields
            or not isinstance(writer_rule, dict)
            or writer_rule.get("additionalProperties") is not False
            or set(writer_rule.get("required", [])) != writer_fields
            or set(writer_rule.get("properties", {})) != writer_fields):
        raise Deny("v1 assigned-writer schema is not an exact identity")
    for field in writer_fields:
        rule = writer_rule["properties"].get(field)
        if (not isinstance(writer[field], str) or not writer[field]
                or not isinstance(rule, dict) or "const" not in rule
                or rule["const"] != writer[field]):
            raise Deny("v1 assigned-writer identity is not frozen")
    if writer.get("branch") != branch or writer.get("base_sha") != packet.get("base_sha"):
        raise Deny("v1 assigned writer differs from task branch/base")
    base = packet.get("mutation_base_sha")
    if (not isinstance(base, str) or not re.fullmatch(r"[0-9a-f]{40}", base)
            or any(packet.get(key) != base for key in
                   ("base_sha", "implementation_base_sha"))
            or slot.get("base_sha") != base or slot.get("mutation_base_sha") != base):
        raise Deny("mutation base is incompatible with the immutable implementation base")
    if (selection.get("source_ref") != "refs/remotes/origin/main"
            or selection.get("commit_sha") != base
            or selection.get("policy") != "VERIFIED_CANONICAL_MAIN_ONLY_NO_UNACCEPTED_PR"
            or selection.get("observed_after_fresh_fetch") is not True
            or not isinstance(selection.get("selected_at"), str)):
        raise Deny("v1 base selection is not an explicit canonical-main snapshot")
    kind = _run(["cat-file", "-t", base])
    tree = _run(["rev-parse", base + "^{tree}"])
    if (kind.returncode or kind.stdout.strip() != "commit" or tree.returncode
            or tree.stdout.strip() != selection.get("tree_sha")
            or _run(["merge-base", "--is-ancestor", base, "HEAD"]).returncode):
        if kind.returncode or kind.stdout.strip() != "commit" or tree.returncode:
            raise Deny("mutation base is incompatible with the immutable implementation base")
        raise Deny("mutation base is not an ancestor of the candidate HEAD")
    flags = {"implementation_authorized": True,
             "current_implementation_write_authorized": True,
             "direct_product_mutation_authorized": True,
             "historical_source_presence_authorized": False,
             "canonical_main_integration_authorized": False,
             "gate_promotion_authorized": False,
             "wildcard_source_grants_authorized": False}
    for key, expected in flags.items():
        if (packet.get(key) is not expected
                or (key in slot and slot.get(key) is not expected)):
            raise Deny("v1 authority flag mismatch: " + key)
    if (packet.get("exclusive_write_paths_or_domains_state") != "EXACT_PATHS_ONLY"
            or domains != slot.get("exclusive_write_paths_or_domains")
            or not isinstance(packet.get("product_paths"), list)
            or not isinstance(packet.get("test_paths"), list)):
        raise Deny("v1 exact task ownership disagrees with root slot")
    _validated_current_write_domains(domains)
    return slot, packet, base


def _validate_mutation_packet(manifest, root_id, admin_commit, branch):
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        raise Deny("mutation root/branch/goal slot is absent or ambiguous")
    packet, _ = load_validated_packet(slot, admin_commit, require_domains=True)
    version = packet.get("mutation_base_schema")
    if version == MUTATION_V1_SCHEMA:
        return _validate_mutation_packet_v1(manifest, root_id, admin_commit, branch)
    if version == MUTATION_V2_SCHEMA:
        return _validate_mutation_packet_v2(manifest, root_id, admin_commit,
                                            branch, packet, slot)
    raise Deny("task packet has no supported explicit mutation-base schema")


def source_mutation_authorization(manifest, record, root_id, admin_commit, branch,
                                  transfers):
    """Admit source edits only against a validated v1 or v2 task snapshot."""
    if not root_id or not branch:
        canonical = _run(["rev-parse", "--verify", "refs/remotes/origin/main^{commit}"])
        if canonical.returncode:
            return _mutation_failure("canonical-main comparison base is unavailable")
        base = canonical.stdout.strip()
        if _run(["merge-base", "--is-ancestor", base, "HEAD"]).returncode:
            return _mutation_failure("canonical-main comparison base is not an ancestor")
        try:
            paths = _source_mutation_paths(base)
        except Deny as denial:
            return _mutation_failure(denial)
        if paths:
            for path in paths:
                _mutation_emit("path", "%s status=UNAUTHORIZED" % json.dumps(path))
            return _mutation_failure(
                "source mutations exist without an exact current root", len(paths))
        _mutation_emit("status", "PASS")
        _mutation_emit("changed-path-count", 0)
        _mutation_emit("unauthorized-change-count", 0)
        _mutation_emit("write-authority", "NONE_NO_MUTATIONS_OBSERVED")
        _mutation_emit("read-only-comparison-base-sha", base)
        return True
    try:
        slot, packet, base = _validate_mutation_packet(
            manifest, root_id, admin_commit, branch)
        paths = _source_mutation_paths(base)
    except (Deny, AttributeError, TypeError, KeyError, ValueError) as denial:
        return _mutation_failure(denial)
    unauthorized = []
    for path in paths:
        allowed = current_authorized(manifest, record, root_id, admin_commit,
                                     path, branch, transfers,
                                     packet.get("goal_id"))
        status = "AUTHORIZED_CURRENT" if allowed else "UNAUTHORIZED"
        if not allowed:
            unauthorized.append(path)
        sys.stdout.write("SOURCE-MUTATION-AUTH path=%s status=%s\n" %
                         (json.dumps(path), status))
    _mutation_emit("mutation-base-sha", base)
    _mutation_emit("changed-path-count", len(paths))
    _mutation_emit("unauthorized-change-count", len(unauthorized))
    _mutation_emit("status", "FAIL" if unauthorized else "PASS")
    if unauthorized:
        return _mutation_failure("source paths exceed exact task ownership",
                                 len(unauthorized))
    return True


def _mutation_emit(key, value):
    sys.stdout.write("SOURCE-MUTATION-AUTH %s=%s\n" % (key, value))


def _mutation_failure(reason, count="UNKNOWN"):
    _mutation_emit("status", "FAIL")
    _mutation_emit("unauthorized-change-count", count)
    _mutation_emit("reason", json.dumps(str(reason)))
    sys.stderr.write("FAIL  source mutation authorization: %s\n" % str(reason))
    return False


def _validate_v2_accepted_dependency(manifest, admin_commit, selection,
                                     observation, task_paths):
    trust = manifest.get("root_h_mutation_base_v2")
    if not isinstance(trust, dict):
        raise Deny("v2 trust index is absent")
    if trust.get("accepted_mutation_base_schema_path") != MUTATION_V2_ACCEPTANCE_SCHEMA_PATH:
        raise Deny("accepted mutation-base schema path is not fixed")
    schema = _v2_schema(admin_commit, MUTATION_V2_ACCEPTANCE_SCHEMA_PATH,
                        "root-h-accepted-mutation-base.v2")
    if (not selection.get("accepted_record_path")
            or not selection.get("accepted_record_blob_sha")):
        raise Deny("accepted dependency acceptance record is absent")
    record_path = _v2_admin_path(selection.get("accepted_record_path"),
                                 "accepted dependency record path")
    record_blob = selection.get("accepted_record_blob_sha")
    if not isinstance(record_blob, str) or not re.fullmatch(r"[0-9a-f]{40}", record_blob):
        raise Deny("accepted dependency acceptance record is absent")
    if _run(["cat-file", "-e", "%s:%s" % (admin_commit, record_path)]).returncode:
        raise Deny("accepted dependency acceptance record is absent")
    if (_commit_blob(admin_commit, record_path) != record_blob
            or observation.get("accepted_record_path") != record_path
            or observation.get("accepted_record_blob_sha") != record_blob):
        raise Deny("accepted dependency record blob pin mismatch")
    acceptance = load_json(_commit_text(admin_commit, record_path),
                           "accepted dependency record")
    _v2_validate_object(acceptance, schema, "accepted dependency record")
    if (acceptance.get("record_type") != "ACCEPTED_AS_MUTATION_BASE"
            or acceptance.get("decision") != "ACCEPT"
            or acceptance.get("status") != "ACTIVE"):
        raise Deny("accepted dependency record is not active Owner acceptance")
    if sorted(acceptance.get("consumer_source_paths") or []) != task_paths:
        raise Deny("Owner acceptance consumer source paths differ from exact task paths")
    expected = {
        "candidate_root_id": selection.get("dependency_root_id"),
        "candidate_goal_id": selection.get("dependency_goal_id"),
        "candidate_branch": selection.get("dependency_branch"),
        "candidate_commit_sha": selection.get("commit_sha"),
        "candidate_tree_sha": selection.get("tree_sha"),
        "consumer_root_id": observation.get("root_id"),
        "consumer_goal_id": observation.get("goal_id"),
        "consumer_branch": observation.get("branch"),
    }
    for key, value in expected.items():
        if acceptance.get(key) != value:
            raise Deny("accepted mutation-base registry identity mismatch: " + key)
    registry = trust.get("accepted_mutation_bases")
    if not isinstance(registry, list):
        raise Deny("accepted mutation-base registry is malformed")
    matches = []
    for entry in registry:
        if not isinstance(entry, dict):
            raise Deny("accepted mutation-base registry entry is malformed")
        path = _v2_admin_path(entry.get("record_path"),
                              "accepted registry record path")
        blob = entry.get("record_blob_sha")
        if not isinstance(blob, str) or not re.fullmatch(r"[0-9a-f]{40}", blob):
            raise Deny("accepted registry blob pin is malformed")
        if _commit_blob(admin_commit, path) != blob:
            raise Deny("accepted registry record blob mismatch")
        if path == record_path and blob == record_blob:
            matches.append(entry)
    if len(matches) != 1:
        raise Deny("accepted dependency is not uniquely pinned in trust registry")
    _validate_v2_owner_decision_witness(
        admin_commit, trust, acceptance, expected, task_paths)


def _validate_mutation_packet_v2(manifest, root_id, admin_commit, branch,
                                 packet, slot):
    trust = manifest.get("root_h_mutation_base_v2")
    if not isinstance(trust, dict):
        raise Deny("v2 mutation trust index is absent")
    fixed_paths = {
        "task_packet_schema_path": MUTATION_V2_PACKET_SCHEMA_PATH,
        "observation_schema_path": MUTATION_V2_OBSERVATION_SCHEMA_PATH,
        "accepted_mutation_base_schema_path": MUTATION_V2_ACCEPTANCE_SCHEMA_PATH,
        "owner_decision_witness_schema_path": MUTATION_V2_OWNER_WITNESS_SCHEMA_PATH,
        "owner_decision_witness_registry_path": MUTATION_V2_OWNER_WITNESS_REGISTRY_PATH,
        "owner_decision_witness_registry_schema_path": MUTATION_V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH,
    }
    if (trust.get("schema_version") != "root-h-mutation-base-v2-trust-index.v1"
            or any(trust.get(key) != value for key, value in fixed_paths.items())):
        raise Deny("v2 trust index or fixed schema paths are unsupported")
    packet_path = packet.get("mutation_base_schema_path")
    if packet.get("mutation_base_schema") != MUTATION_V2_SCHEMA \
            or packet_path != MUTATION_V2_PACKET_SCHEMA_PATH:
        raise Deny("task packet is not an explicit mutation-base v2 packet")
    packet_schema = _v2_schema(admin_commit, packet_path,
                               "root-h-mutation-task-packet.v2")
    _v2_validate_object(packet, packet_schema, "v2 task packet")
    required_authority = {
        "schema_version", "task_id", "portfolio_id", "root_id", "goal_id",
        "branch", "root_branch", "base_sha", "root_base_sha",
        "implementation_base_sha", "mutation_base_sha", "mutation_base_schema",
        "mutation_base_schema_path", "mutation_base_selection",
        "exclusive_write_paths_or_domains", "exclusive_write_paths_or_domains_state",
        "authorized_by_owner_on", "authorization_ref", "assigned_writer",
        "implementation_authorized", "current_implementation_write_authorized",
        "direct_product_mutation_authorized", "historical_source_presence_authorized",
        "canonical_main_integration_authorized", "gate_promotion_authorized",
        "wildcard_source_grants_authorized", "product_paths", "test_paths",
        "source_mutation_scope",
    }
    if not required_authority.issubset(set(packet_schema.get("required", []))):
        raise Deny("v2 packet schema omits required authority fields")
    properties = packet_schema["properties"]
    selection_schema = properties.get("mutation_base_selection")
    if not isinstance(selection_schema, dict) or not isinstance(selection_schema.get("oneOf"), list):
        raise Deny("v2 selection schema has no closed snapshot alternatives")
    _v2_validate_value(packet.get("mutation_base_selection"), selection_schema,
                       "v2 mutation-base selection")
    snapshot_types = set()
    for alternative in selection_schema["oneOf"]:
        observation_rule = ((alternative.get("properties") or {})
                            .get("observation_type")) if isinstance(alternative, dict) else None
        if isinstance(observation_rule, dict) and isinstance(observation_rule.get("const"), str):
            snapshot_types.add(observation_rule["const"])
    if snapshot_types != {"CANONICAL_REF_SNAPSHOT", "ACCEPTED_DEPENDENCY_SNAPSHOT"}:
        raise Deny("v2 schema omits an approved snapshot alternative")
    for key, expected in (("root_id", root_id), ("goal_id", slot.get("goal_id")),
                          ("branch", branch), ("root_branch", branch)):
        if packet.get(key) != expected:
            raise Deny("v2 task packet identity mismatch: " + key)
    for field, required in (("implementation_authorized", True),
                            ("current_implementation_write_authorized", True),
                            ("direct_product_mutation_authorized", True),
                            ("historical_source_presence_authorized", False),
                            ("canonical_main_integration_authorized", False),
                            ("gate_promotion_authorized", False),
                            ("wildcard_source_grants_authorized", False)):
        if packet.get(field) is not required or slot.get(field) is not required:
            raise Deny("v2 authority flag is absent or contradictory: " + field)
    writer = packet.get("assigned_writer")
    writer_schema = properties.get("assigned_writer")
    writer_fields = {"thread_id", "host_id", "worktree_path", "branch", "base_sha"}
    if (not isinstance(writer, dict) or set(writer) != writer_fields
            or not isinstance(writer_schema, dict)
            or writer_schema.get("type") != "object"
            or writer_schema.get("additionalProperties") is not False
            or set(writer_schema.get("required", [])) != writer_fields
            or set(writer_schema.get("properties", {})) != writer_fields
            or writer.get("branch") != branch
            or writer.get("base_sha") != packet.get("base_sha")):
        raise Deny("assigned writer does not match branch and base")
    for key in writer_fields:
        field_schema = writer_schema["properties"][key]
        if (not isinstance(writer[key], str) or not writer[key]
                or not isinstance(field_schema, dict)
                or ("const" in field_schema
                    and field_schema.get("const") != writer[key])
                or ("const" not in field_schema
                    and field_schema.get("type") != "string")):
            raise Deny("v2 assigned writer schema has an invalid field: " + key)
    domains = packet.get("exclusive_write_paths_or_domains")
    product_paths, test_paths = packet.get("product_paths"), packet.get("test_paths")
    if (packet.get("exclusive_write_paths_or_domains_state") != "EXACT_PATHS_ONLY"
            or not isinstance(domains, list) or not isinstance(product_paths, list)
            or not isinstance(test_paths, list) or domains != slot.get("exclusive_write_paths_or_domains")):
        raise Deny("v2 exact write ownership is malformed or disagrees with slot")
    raw_task_paths = product_paths + test_paths
    task_paths = _v2_exact_paths(raw_task_paths, "v2 task paths")
    validated_domains = _v2_exact_paths(domains, "v2 write domains")
    if len(task_paths) != len(raw_task_paths) or validated_domains != task_paths:
        raise Deny("v2 product/test paths do not equal exact task ownership")
    selection = packet.get("mutation_base_selection")
    if not isinstance(selection, dict):
        raise Deny("v2 mutation-base selection is malformed")
    observation_path = _v2_admin_path(selection.get("observation_record_path"),
                                      "v2 observation path")
    observation_blob = selection.get("observation_record_blob_sha")
    if not isinstance(observation_blob, str) or _commit_blob(admin_commit, observation_path) != observation_blob:
        raise Deny("v2 observation blob does not match task selection")
    observation = load_json(_commit_text(admin_commit, observation_path),
                            "v2 immutable observation")
    observation_schema = _v2_schema(admin_commit, MUTATION_V2_OBSERVATION_SCHEMA_PATH,
                                    "root-h-mutation-base-observation.v1")
    _v2_validate_object(observation, observation_schema, "v2 observation")
    for key in ("observation_id", "observation_type", "commit_sha", "tree_sha",
                "source_ref", "issuer_id"):
        if observation.get(key) != selection.get(key):
            raise Deny("v2 observation/task selection mismatch: " + key)
    for key, expected in (("root_id", root_id), ("goal_id", packet.get("goal_id")),
                          ("branch", branch), ("mutation_base_sha", packet.get("mutation_base_sha"))):
        if observation.get(key) != expected:
            raise Deny("v2 observation is not bound to task: " + key)
    if sorted(observation.get("source_paths") or []) != task_paths:
        raise Deny("v2 observation paths disagree with exact task paths")
    observation_type = selection.get("observation_type")
    if observation_type == "CANONICAL_REF_SNAPSHOT":
        if (observation.get("source_ref") != "refs/remotes/origin/main"
                or any(key in observation for key in (
                    "dependency_root_id", "dependency_goal_id", "dependency_branch",
                    "accepted_record_path", "accepted_record_blob_sha"))):
            raise Deny("canonical observation carries dependency acceptance fields")
    elif observation_type == "ACCEPTED_DEPENDENCY_SNAPSHOT":
        if any(not observation.get(key) for key in (
                "dependency_root_id", "dependency_goal_id", "dependency_branch",
                "accepted_record_path", "accepted_record_blob_sha")):
            raise Deny("accepted-dependency observation lacks dependency identity")
    observations = trust.get("observations")
    if not isinstance(observations, list):
        raise Deny("v2 trusted observation index is malformed")
    indexed = [item for item in observations if isinstance(item, dict)
               and item.get("observation_id") == selection.get("observation_id")]
    if len(indexed) != 1:
        raise Deny("v2 observation is not uniquely pinned by trust index")
    pin = indexed[0]
    for key, expected_value in (
            ("record_path", observation_path), ("record_blob_sha", observation_blob),
            ("record_type", selection.get("observation_type")),
            ("commit_sha", selection.get("commit_sha")),
            ("tree_sha", selection.get("tree_sha")),
            ("issuer_id", selection.get("issuer_id")),
            ("root_id", root_id), ("goal_id", packet.get("goal_id")),
            ("branch", branch)):
        if pin.get(key) != expected_value:
            raise Deny("v2 observation trust pin mismatch: " + key)
    if (observation.get("writer_thread_id") != writer.get("thread_id")
            or observation.get("writer_worktree") != writer.get("worktree_path")
            or observation.get("implementation_base_sha") != packet.get("implementation_base_sha")):
        raise Deny("v2 observation is not bound to the exact assigned writer")
    issuer_path = _v2_admin_path(selection.get("issuer_authority_path"),
                                 "v2 observation issuer path")
    if issuer_path != observation.get("owner_authorization_ref"):
        raise Deny("v2 observation issuer reference mismatch")
    issuer_blob = selection.get("issuer_authority_blob_sha")
    if not isinstance(issuer_blob, str) or _commit_blob(admin_commit, issuer_path) != issuer_blob:
        raise Deny("v2 observation issuer blob is not pinned")
    issuer = load_json(_commit_text(admin_commit, issuer_path), "v2 observation issuer")
    if (issuer.get("schema_version") != EXPANSION_SCHEMA
            or issuer.get("record_type") != EXPANSION_TYPE
            or issuer.get("portfolio_id") != EXPANSION_PORTFOLIO):
        raise Deny("v2 observation issuer is not a trusted owner expansion")
    roots = issuer.get("roots")
    if not isinstance(roots, list) or not any(
            isinstance(root, dict) and root.get("root_id") == root_id
            and root.get("goal_id") == packet.get("goal_id")
            and root.get("branch") == branch for root in roots):
        raise Deny("v2 issuer does not authorize this exact task identity")
    if selection.get("issuer_id") != "portfolio-worktree-admin":
        raise Deny("v2 observation issuer identity is unsupported")
    base, tree_sha = selection.get("commit_sha"), selection.get("tree_sha")
    if packet.get("mutation_base_sha") != base or packet.get("implementation_base_sha") != base \
            or packet.get("base_sha") != base or slot.get("base_sha") != base \
            or slot.get("mutation_base_sha") != base:
        raise Deny("v2 selected base disagrees with task or manifest slot")
    _v2_commit_tree(base, tree_sha)
    root_base = packet.get("root_base_sha")
    if not isinstance(root_base, str) or root_base != slot.get("root_base_sha"):
        raise Deny("v2 historical root base disagrees with manifest slot")
    root_tree = _run(["rev-parse", root_base + "^{tree}"])
    if root_tree.returncode:
        raise Deny("v2 historical root base is unavailable")
    _v2_commit_tree(root_base, root_tree.stdout.strip())
    if _run(["merge-base", "--is-ancestor", root_base, base]).returncode:
        raise Deny("v2 historical root base is not an ancestor of selected base")
    if selection.get("observation_type") == "CANONICAL_REF_SNAPSHOT":
        if selection.get("source_ref") != "refs/remotes/origin/main":
            raise Deny("canonical v2 snapshot is not bound to origin/main")
    elif selection.get("observation_type") == "ACCEPTED_DEPENDENCY_SNAPSHOT":
        _validate_v2_accepted_dependency(manifest, admin_commit, selection,
                                         observation, task_paths)
    else:
        raise Deny("v2 observation type is unsupported")
    return slot, packet, base


def main():
    # Any authority-shape problem is fail-closed. A malformed record must never
    # produce a truncated report: D1/D6.
    shape_errors = (Deny, AttributeError, TypeError, KeyError, ValueError)
    try:
        commit = resolve_admin()
        manifest, record, amendments = load_authority(commit)
        transfers = validated_current_write_transfers(
            manifest, record, amendments, commit)
        frozen = baseline(record)
        post = post_baseline_authorized_paths(record)
    except shape_errors as denial:
        sys.stdout.write("SOURCE-AUTH DENY reason=%s\n" % str(denial))
        _mutation_failure("source authorization context unavailable: " + str(denial))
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
    mutation_ok = source_mutation_authorization(
        manifest, record, root_id, commit, branch, transfers)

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
                                    branch, transfers):
                classification = "AUTHORIZED_CURRENT"
            elif root_id and dependency_authorized(
                    manifest, record, root_id, commit, path, branch, transfers):
                classification = "AUTHORIZED_DEPENDENCY"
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
    return 1 if unauthorized or not mutation_ok else 0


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
