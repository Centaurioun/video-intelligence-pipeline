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

import json
import math
import os
import re
import stat
import subprocess
import sys
import datetime
import uuid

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
TRANSFER_SCHEMA = "portfolio-current-write-transfer.v1"
TRANSFER_TYPE = "OWNER_AUTHORIZED_CURRENT_WRITE_TRANSFER"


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
    p = _run_bytes(["cat-file", "blob", "%s:%s" % (commit, path)])
    if p.returncode != 0:
        raise Deny("authority artifact unreadable: " + path)
    return p.stdout


def blob_exists(sha):
    return _run(["cat-file", "-e", sha + "^{blob}"]).returncode == 0


def blob_text(sha):
    p = _run_bytes(["cat-file", "blob", sha])
    if p.returncode != 0:
        raise Deny("cited blob is not resolvable: " + sha)
    return p.stdout


MAX_JSON_BYTES = 1 << 20


def _strict_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON object key: %r" % (key,))
        out[key] = value
    return out


def _strict_constant(token):
    raise ValueError("non-finite JSON constant: %s" % token)


def _reject_non_finite_numbers(value):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite JSON number: %r" % value)
    elif isinstance(value, dict):
        for item in value.values():
            _reject_non_finite_numbers(item)
    elif isinstance(value, list):
        for item in value:
            _reject_non_finite_numbers(item)


def _reject_lone_surrogates(value):
    if isinstance(value, str):
        for char in value:
            if 0xD800 <= ord(char) <= 0xDFFF:
                raise ValueError("JSON string contains a lone surrogate")
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_lone_surrogates(key)
            _reject_lone_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_lone_surrogates(item)


def load_json(text, what):
    """P6 (WIT-05/FAIL-06): strict JSON admission for authority input.

    Duplicate object keys, non-finite constants, lone surrogates, non-UTF-8
    bytes, and documents over one MiB are denied. None of these shapes are
    producible by the owner publication lane, so denying them can only remove
    ambiguity an attacker could use to make different parsers disagree.
    """
    if isinstance(text, bytes):
        if len(text) > MAX_JSON_BYTES:
            raise Deny(what + " exceeds 1 MiB")
        try:
            text = text.decode("utf-8", "strict")
        except UnicodeDecodeError:
            raise Deny(what + " is not valid UTF-8")
    elif isinstance(text, str):
        if len(text.encode("utf-8")) > MAX_JSON_BYTES:
            raise Deny(what + " exceeds 1 MiB")
    else:
        raise Deny(what + " is not JSON text")
    try:
        value = json.loads(text, object_pairs_hook=_strict_pairs,
                           parse_constant=_strict_constant)
        _reject_lone_surrogates(value)
        _reject_non_finite_numbers(value)
    except (json.JSONDecodeError, ValueError) as exc:
        raise Deny(what + " is not valid JSON: %s" % (exc,))
    return value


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
    amendment_denials = []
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

        # P5 (FAIL-01/ADM-13): one malformed or forged record must not abort
        # authority loading before later records are inspected. Each record is
        # validated independently; the aggregate denial below still fails the
        # whole admission closed and names the count.
        try:
            actual = _commit_blob(commit, apath)
            if actual != adeclared:
                raise Deny("amendment digest mismatch")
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
        except Deny as denial:
            amendment_denials.append("amendment %d: %s" % (index + 1, denial))
            continue

        amendments.append({"index": index + 1, "blob": actual, "record": loaded})
    if amendment_denials:
        raise Deny("authority amendment records denied: %d (%s)"
                   % (len(amendment_denials), "; ".join(amendment_denials)))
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
    """Legacy source-cited domain interpretation for historical evidence only.

    A directory-marked citation (trailing ``/`` or ``/**``) still covers its
    descendants. A bare citation is an exact file and never covers descendants.
    Conditional wording never grants. Non-string citations fail closed.
    """
    if not isinstance(domain, str):
        raise Deny("historical write-domain citation is malformed")
    if " if justified" in domain:
        return False
    d = domain.strip()
    directory = d.endswith("/") or d.endswith("/**")
    if d.endswith("/**"):
        d = d[:-3]
    elif d.endswith("/"):
        d = d[:-1]
    if not d:
        return False
    if directory:
        return path == d or path.startswith(d + "/")
    return path == d


def _validated_current_write_domains(domains):
    """Parse prospective write domains as exact repository paths only.

    A literal domain authorizes only that exact repository path. Recursive
    ``/**`` markers, wildcards, directories, and conditional wording are
    malformed and grant nothing.
    """
    if not isinstance(domains, (list, tuple)) or not domains:
        raise Deny("current write domains are missing")
    parsed = []
    seen = set()
    for domain in domains:
        if not isinstance(domain, str) or not domain or domain.strip() != domain:
            raise Deny("current write domain is malformed")
        base = domain
        parts = base.split("/")
        if (domain.endswith("/**")
                or not base.startswith(("src/", "tests/", "schemas/", "scripts/", "docs/"))
                or "\\" in base or "//" in base
                or any(part in ("", ".", "..") for part in parts)
                or any(char in base for char in "*?[]")
                or any(ord(char) < 32 for char in base)
                or " if justified" in domain or domain in seen):
            raise Deny("current write domain is malformed")
        seen.add(domain)
        parsed.append((base, False))
    return parsed


def _current_write_domain_matches(path, domains):
    """Match a canonical repository path against parsed prospective domains."""
    if (not isinstance(path, str) or not path
            or "\\" in path or "//" in path
            or any(part in ("", ".", "..") for part in path.split("/"))
            or any(char in path for char in "*?[]")):
        return False
    for base, _recursive in domains:
        if path == base:
            return True
    return False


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
    source_denials = []
    for index, source in enumerate(
        presence.get("post_baseline_authority_sources") or []
    ):
        # P5 (FAIL-01/FAIL-07): a malformed post-baseline source denies only
        # itself; later sources are still validated and a denied source never
        # contributes partial authorization.
        try:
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
                raise Deny("cited write-domain preimage is not resolvable: "
                           + cited_sha)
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
        except Deny as denial:
            source_denials.append("source %d: %s" % (index + 1, denial))
    if source_denials:
        raise Deny("post-baseline authority sources denied: %d (%s)"
                   % (len(source_denials), "; ".join(source_denials)))
    return authorized


def enumerate_sources():
    p = _run(["ls-files", "-z", "--cached", "--others", "--exclude-standard",
              "--", "src"])
    ignored = _run(["ls-files", "-z", "--others", "--ignored",
                    "--exclude-standard", "--", "src"])
    if p.returncode != 0 or ignored.returncode != 0:
        raise Deny("source enumeration failed")
    return sorted({n for n in (p.stdout + ignored.stdout).split("\0") if n})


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


def _exact_identity(value):
    if not isinstance(value, dict):
        raise Deny("current-write transfer identity is malformed")
    if set(value) != {"root_id", "goal_id", "branch"}:
        raise Deny("current-write transfer identity has unsupported fields")
    identity = {key: value.get(key) for key in ("root_id", "goal_id", "branch")}
    if any(not isinstance(item, str) or not item for item in identity.values()):
        raise Deny("current-write transfer identity is incomplete")
    return identity


def _exact_transfer_paths(value):
    if not isinstance(value, list) or not value:
        raise Deny("current-write transfer paths are missing")
    paths = []
    for path in value:
        if (not isinstance(path, str)
                or not path.startswith(("src/", "tests/", "schemas/", "scripts/", "docs/"))
                or path.endswith("/") or any(char in path for char in "*?[]")
                or "\\" in path or "//" in path
                or any(part in ("", ".", "..") for part in path.split("/"))
                or path in paths):
            raise Deny("current-write transfer path is malformed or non-exact")
        paths.append(path)
    return paths


def _validated_transfer_domains(value):
    """Parse predecessor ownership for exact transfer-overlap calculation.

    Historical task packets may include exact .orchestration/ ownership paths.
    Those paths can be validated here to compute whether a successor test path
    overlaps a predecessor domain; they are never admitted by the source-write
    resolver. Keep the prospective source-domain parser unchanged, and disallow
    wildcard administrative domains so this compatibility path cannot widen a
    transfer.
    """
    if not isinstance(value, (list, tuple)) or not value:
        raise Deny("current-write transfer predecessor domain is malformed")
    source_domains = []
    orchestration_domains = []
    seen = set()
    for domain in value:
        if not isinstance(domain, str) or not domain or domain in seen:
            raise Deny("current-write transfer predecessor domain is malformed")
        seen.add(domain)
        if domain.startswith(".orchestration/"):
            parts = domain.split("/")
            if (domain.endswith("/") or "\\" in domain or "//" in domain
                    or any(part in ("", ".", "..") for part in parts)
                    or any(char in domain for char in "*?[]")
                    or any(ord(char) < 32 for char in domain)
                    or " if justified" in domain):
                raise Deny("current-write transfer predecessor domain is malformed")
            orchestration_domains.append((domain, False))
        else:
            source_domains.append(domain)
    try:
        return (_validated_current_write_domains(source_domains)
                if source_domains else []) + orchestration_domains
    except Deny as denial:
        raise Deny("current-write transfer predecessor domain is malformed") from denial


def validated_current_write_transfers(manifest, record, amendments, commit):
    """Validate prospective transfers carried by owner-authorized amendments.

    Amendment blob digests and amendment ordinals are pinned by load_authority.
    The transfer chain adds exact predecessor/successor identity and path overlap,
    and a previous-record blob link. It does not participate in historical
    source-presence derivation.
    """
    transfers = []
    previous_blob = None
    expected_sequence = 1
    seen_pairs = set()
    seen_predecessor_paths = set()
    roots = (record.get("current_implementation_write_authority") or {}).get("roots") or []
    for amendment in amendments:
        transfer = amendment["record"].get("current_write_transfer")
        if transfer is None:
            continue
        if not isinstance(transfer, dict):
            raise Deny("current-write transfer is malformed")
        if set(transfer) != {
                "schema_version", "record_type", "effective_scope", "sequence",
                "previous_transfer_record_blob_sha", "owner_authorization",
                "predecessor", "successor", "write_paths"}:
            raise Deny("current-write transfer has unsupported fields")
        if transfer.get("schema_version") != TRANSFER_SCHEMA:
            raise Deny("unsupported current-write transfer schema")
        if transfer.get("record_type") != TRANSFER_TYPE:
            raise Deny("unsupported current-write transfer type")
        if transfer.get("effective_scope") != "PROSPECTIVE_CURRENT_WRITE_ONLY":
            raise Deny("current-write transfer is not prospective-only")
        if type(transfer.get("sequence")) is not int or transfer["sequence"] != expected_sequence:
            raise Deny("current-write transfer sequence is stale or out of order")
        if transfer.get("previous_transfer_record_blob_sha") != previous_blob:
            raise Deny("current-write transfer previous-record digest mismatch")
        owner = transfer.get("owner_authorization")
        if (not isinstance(owner, dict)
                or set(owner) != {"decision_id", "prospective"}
                or not isinstance(owner.get("decision_id"), str)
                or not owner["decision_id"]
                or owner.get("prospective") is not True):
            raise Deny("current-write transfer lacks prospective owner authorization")

        predecessor = _exact_identity(transfer.get("predecessor"))
        successor = _exact_identity(transfer.get("successor"))
        if predecessor == successor or predecessor["root_id"] == successor["root_id"]:
            raise Deny("current-write transfer predecessor and successor collide")
        pair = (tuple(sorted(predecessor.items())), tuple(sorted(successor.items())))
        if pair in seen_pairs:
            raise Deny("current-write transfer pair is replayed")
        paths = _exact_transfer_paths(transfer.get("write_paths"))
        claims = [(tuple(sorted(predecessor.items())), path) for path in paths]
        if any(claim in seen_predecessor_paths for claim in claims):
            raise Deny("current-write transfer predecessors overlap on an exact path")

        def matching_slots(identity):
            return [slot for slot in manifest.get("root_slots") or []
                    if slot.get("root_id") == identity["root_id"]
                    and slot.get("root_branch") == identity["branch"]
                    and slot.get("goal_id") == identity["goal_id"]]

        old_slots = matching_slots(predecessor)
        new_slots = matching_slots(successor)
        if len(old_slots) != 1 or len(new_slots) != 1:
            raise Deny("current-write transfer root/goal/branch binding is unresolved")

        old_packet, old_domains = load_validated_packet(
            old_slots[0], commit, require_domains=True)
        if old_packet.get("goal_id") != predecessor["goal_id"]:
            raise Deny("current-write transfer predecessor task goal mismatch")
        packet, domains = load_validated_packet(new_slots[0], commit, require_domains=True)
        if packet.get("goal_id") != successor["goal_id"]:
            raise Deny("current-write transfer successor task goal mismatch")
        new_exact_paths = set(_exact_transfer_paths(domains))
        predecessor_domains = _validated_transfer_domains(old_domains)
        expected_overlap = {
            path for path in new_exact_paths
            if any(_current_write_domain_matches(path, [domain])
                   for domain in predecessor_domains)
        }
        already_transferred = {
            path for prior in transfers
            if prior["predecessor"] == predecessor
            for path in prior["paths"]
        }
        remaining_overlap = expected_overlap - already_transferred
        if not remaining_overlap or set(paths) != remaining_overlap:
            raise Deny("current-write transfer must cover the exact predecessor/successor overlap")

        old_authorities = [entry for entry in roots
                           if entry.get("root_id") == predecessor["root_id"]]
        if old_authorities:
            if (len(old_authorities) != 1
                    or old_authorities[0].get("implementation_authorized") is not True
                    or old_authorities[0].get("denial_class") == "HARD_DENIAL"):
                raise Deny("current-write transfer predecessor has no prior positive grant")
        elif not all(positive_current_witness(
                manifest, old_slots[0], commit, required_path=path)
                for path in paths):
            raise Deny("current-write transfer predecessor has no validated owner witness")

        transfers.append({"predecessor": predecessor, "successor": successor,
                          "paths": paths, "blob": amendment["blob"]})
        seen_pairs.add(pair)
        seen_predecessor_paths.update(claims)
        previous_blob = amendment["blob"]
        expected_sequence += 1
    return transfers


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
    # Some older, Owner-authorized test-only roots use a single-root record
    # rather than the later `roots` expansion array. Accept that witness only
    # for an exact path explicitly listed by the record; this is used when
    # validating a prospective transfer from such a predecessor. It cannot
    # grant verifier/source writes or wildcard domains.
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
                or any(char in path for char in "*?[]")
                or any(ord(char) < 32 for char in path)
                or not path.startswith(("src/", "tests/", "schemas/", "scripts/",
                                        "docs/", ".orchestration/"))
                or path in seen):
            return False
        seen.add(path)
    return required_path in seen
    return False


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
    goal_id = slot.get("goal_id")
    for transfer in transfers or []:
        if transfer["predecessor"] == {
                "root_id": root_id, "goal_id": goal_id, "branch": branch}:
            if path in transfer["paths"]:
                return False
    try:
        packet, domains = load_validated_packet(slot, commit, require_domains=True,
                                                expected_goal_id=goal_id)
    except Deny:
        return False
    allowed_paths = set()
    narrowed = False
    for key in ("product_paths", "test_paths"):
        if key not in packet:
            continue
        value = packet[key]
        if (not isinstance(value, list)
                or any(not isinstance(item, str) for item in value)):
            return False
        narrowed = True
        allowed_paths.update(value)
    if narrowed and path not in allowed_paths:
        return False
    if not positive_current_witness(manifest, slot, commit,
                                    required_path=path):
        return False
    try:
        current_domains = _validated_current_write_domains(domains)
    except Deny:
        return False
    return _current_write_domain_matches(path, current_domains)


def dependency_authorized(manifest, record, root_id, commit, path, branch,
                          transfers=None):
    """Recognize an exact committed dependency source without granting writes.

    A task may consume source already present in its immutable dependency base.
    Admission requires the task packet to bind the exact dependency commit and
    source blob, the dependency commit to be reachable from the dependency's
    named branch and the current task HEAD, and the named dependency root to
    retain positive current-write authority for that exact path. The result is
    deliberately separate from both historical presence and current write.
    """
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        return False
    try:
        packet, write_domains = load_validated_packet(slot, commit,
                                                       require_domains=True)
        current_domains = _validated_current_write_domains(write_domains)
    except Deny:
        return False
    if _current_write_domain_matches(path, current_domains):
        return False
    refs = packet.get("source_dependency_refs")
    if refs is None:
        return False
    if not isinstance(refs, list):
        raise Deny("source dependency refs are malformed")
    dependencies = packet.get("dependencies")
    if not isinstance(dependencies, list):
        raise Deny("source dependency refs have no dependency list")
    dependency_commits = []
    for item in dependencies:
        candidate_sha = item.get("candidate_sha") if isinstance(item, dict) else None
        if (not isinstance(candidate_sha, str) or len(candidate_sha) != 40
                or any(ch not in "0123456789abcdef" for ch in candidate_sha)):
            raise Deny("source dependency list contains malformed entries")
        dependency_commits.append(candidate_sha)
    matching = []
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {
                "candidate_sha", "root_id", "goal_id", "branch", "paths"}:
            raise Deny("source dependency ref has unsupported fields")
        candidate = ref.get("candidate_sha")
        dependency_root = ref.get("root_id")
        dependency_goal = ref.get("goal_id")
        dependency_branch = ref.get("branch")
        paths = ref.get("paths")
        if (not isinstance(candidate, str) or len(candidate) != 40
                or any(ch not in "0123456789abcdef" for ch in candidate)
                or dependency_commits.count(candidate) != 1
                or not isinstance(dependency_root, str) or not dependency_root
                or dependency_root == root_id
                or not isinstance(dependency_goal, str) or not dependency_goal
                or not isinstance(dependency_branch, str) or not dependency_branch
                or not isinstance(paths, list) or not paths):
            raise Deny("source dependency ref identity is incomplete or unbound")
        if _run(["check-ref-format", "refs/heads/" + dependency_branch]).returncode != 0:
            raise Deny("source dependency branch is not a valid ref")
        candidate_object = _run(["cat-file", "-e", candidate + "^{commit}"])
        current_lineage = _run(["merge-base", "--is-ancestor", candidate, "HEAD"])
        if candidate_object.returncode != 0 or current_lineage.returncode != 0:
            raise Deny("source dependency candidate is absent from task lineage")
        branch_refs = ("refs/heads/" + dependency_branch,
                       "refs/remotes/origin/" + dependency_branch)
        branch_heads = []
        for ref in branch_refs:
            resolved = _run(["rev-parse", "--verify", ref + "^{commit}"])
            if resolved.returncode == 0:
                branch_heads.append(resolved.stdout.strip())
        if not branch_heads or not any(
                _run(["merge-base", "--is-ancestor", candidate, head]).returncode == 0
                for head in branch_heads):
            raise Deny("source dependency candidate is not on its bound branch")
        owner_slots = [item for item in manifest.get("root_slots") or []
                           if item.get("root_id") == dependency_root
                           and item.get("goal_id") == dependency_goal
                           and item.get("root_branch") == dependency_branch]
        if not owner_slots:
            raise Deny("source dependency owner identity is unresolved")
        if len(owner_slots) != 1:
            raise Deny("source dependency owner identity is ambiguous")
        owner_slot = owner_slots[0]
        try:
            owner_packet, _ = load_validated_packet(
                owner_slot, commit, expected_goal_id=dependency_goal)
        except Deny as exc:
            raise Deny("source dependency owner task packet identity is invalid") from exc
        if owner_packet.get("goal_id") != dependency_goal:
            raise Deny("source dependency owner task packet goal_id mismatch")
        for entry in paths:
            if not isinstance(entry, dict) or set(entry) != {"path", "blob_sha"}:
                raise Deny("source dependency path entry is malformed")
            dependency_path = entry.get("path")
            blob_sha = entry.get("blob_sha")
            if (not isinstance(dependency_path, str)
                    or not dependency_path.startswith("src/")
                    or dependency_path.endswith("/")
                    or "\\" in dependency_path or "//" in dependency_path
                    or any(part in ("", ".", "..")
                           for part in dependency_path.split("/"))
                    or not isinstance(blob_sha, str) or len(blob_sha) != 40
                    or any(ch not in "0123456789abcdef" for ch in blob_sha)):
                raise Deny("source dependency path identity is malformed")
            if dependency_path != path:
                continue
            if not current_authorized(manifest, record, dependency_root, commit,
                                     dependency_path, dependency_branch, transfers,
                                     dependency_goal):
                raise Deny("source dependency owner is not authorized for exact path")
            dependency_blob = _run(["rev-parse", candidate + ":" + path])
            current_blob = _run(["rev-parse", "HEAD:" + path])
            if (dependency_blob.returncode == 0 and current_blob.returncode == 0
                    and dependency_blob.stdout.strip() == blob_sha
                    and current_blob.stdout.strip() == blob_sha):
                matching.append((candidate, dependency_root, blob_sha))
    if len(matching) > 1:
        raise Deny("source dependency path has ambiguous positive owners")
    return len(matching) == 1


MUTATION_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-mutation-task-packet.v1.schema.json"
)
MUTATION_BASE_SCHEMA = "root-h-mutation-base.v1"
MUTATION_BASE_POLICY = "VERIFIED_CANONICAL_MAIN_ONLY_NO_UNACCEPTED_PR"
MUTATION_V2_SCHEMA = "root-h-mutation-base.v2"
MUTATION_V2_PACKET_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-mutation-task-packet.v2.schema.json"
)
MUTATION_V2_OBSERVATION_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-mutation-base-observation.v1.schema.json"
)
MUTATION_V2_ACCEPTANCE_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-accepted-mutation-base.v2.schema.json"
)
MUTATION_V2_OWNER_WITNESS_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-owner-decision-witness.v1.schema.json"
)
MUTATION_V2_OWNER_WITNESS_REGISTRY_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "root-h-owner-decision-witness-registry-20261023-v1.json"
)
MUTATION_V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/"
    "schemas/root-h-owner-decision-witness-registry.v1.schema.json"
)


def _mutation_emit(key, value):
    sys.stdout.write("SOURCE-MUTATION-AUTH %s=%s\n" % (key, value))


def _mutation_failure(reason, count="UNKNOWN"):
    _mutation_emit("status", "FAIL")
    _mutation_emit("unauthorized-change-count", count)
    _mutation_emit("reason", json.dumps(str(reason)))
    sys.stderr.write("FAIL  source mutation authorization: %s\n"
                     % str(reason).replace("%", "%%"))
    return False


def _validate_mutation_packet_v1(manifest, root_id, admin_commit, branch):
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        raise Deny("mutation root/branch/goal slot is absent or ambiguous")
    packet, _ = load_validated_packet(slot, admin_commit, require_domains=True,
                                      expected_goal_id=slot.get("goal_id"))
    if packet.get("mutation_base_schema") != MUTATION_BASE_SCHEMA:
        raise Deny("task packet has no supported immutable mutation-base schema")
    if packet.get("mutation_base_schema_path") != MUTATION_SCHEMA_PATH:
        raise Deny("task packet mutation-base schema path is not the fixed authority path")
    schema = load_json(_commit_text(admin_commit, MUTATION_SCHEMA_PATH),
                       "mutation-base task-packet schema")
    if (schema.get("$id") != "root-h-mutation-task-packet.v1"
            or schema.get("type") != "object"
            or schema.get("additionalProperties") is not False):
        raise Deny("mutation-base task-packet schema is unsupported or open-ended")
    required = schema.get("required")
    properties = schema.get("properties")
    if not isinstance(required, list) or not isinstance(properties, dict):
        raise Deny("mutation-base task-packet schema shape is malformed")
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
    if not authority_fields.issubset(set(required)):
        raise Deny("mutation-base schema omits required authority identity fields")
    if any(key not in packet for key in required):
        raise Deny("task packet omits a required mutation-base schema field")
    if any(key not in properties for key in packet):
        raise Deny("task packet contains a field outside its mutation-base schema")
    if any(not isinstance(properties.get(key), dict)
           or "const" not in properties[key]
           for key in authority_fields - {"mutation_base_selection", "assigned_writer"}):
        raise Deny("mutation-base schema does not freeze an authority field")
    for key, rule in properties.items():
        if isinstance(rule, dict) and "const" in rule:
            if key in packet and packet[key] != rule["const"]:
                raise Deny("task packet schema constant mismatch: " + key)
    selection_rule = properties.get("mutation_base_selection")
    selection = packet.get("mutation_base_selection")
    if not isinstance(selection_rule, dict) or not isinstance(selection, dict):
        raise Deny("task packet mutation-base selection is malformed")
    selection_required = selection_rule.get("required")
    selection_properties = selection_rule.get("properties")
    if (not isinstance(selection_required, list)
            or not isinstance(selection_properties, dict)
            or selection_rule.get("additionalProperties") is not False
            or any(key not in selection for key in selection_required)
            or any(key not in selection_properties for key in selection)):
        raise Deny("mutation-base selection schema binding is malformed")
    for key, rule in selection_properties.items():
        if isinstance(rule, dict) and "const" in rule:
            if key in selection and selection[key] != rule["const"]:
                raise Deny("mutation-base selection schema constant mismatch: " + key)

    writer_schema = properties.get("assigned_writer")
    writer = packet.get("assigned_writer")
    writer_fields = {"thread_id", "host_id", "worktree_path", "branch", "base_sha"}
    if (not isinstance(writer_schema, dict)
            or writer_schema.get("type") != "object"
            or writer_schema.get("additionalProperties") is not False
            or set(writer_schema.get("required") or []) != writer_fields
            or not isinstance(writer_schema.get("properties"), dict)
            or set(writer_schema["properties"]) != writer_fields
            or not isinstance(writer, dict)
            or set(writer) != writer_fields):
        raise Deny("assigned_writer schema is not a closed exact identity")
    if any(not isinstance(writer[field], str) or not writer[field] for field in writer_fields):
        raise Deny("assigned_writer identity field is malformed")
    for field in writer_fields:
        field_schema = writer_schema["properties"].get(field)
        if (not isinstance(field_schema, dict)
                or "const" not in field_schema
                or writer.get(field) != field_schema["const"]):
            raise Deny("assigned_writer schema does not freeze exact writer identity")
    if (writer.get("branch") != branch
            or writer.get("base_sha") != packet.get("base_sha")):
        raise Deny("assigned_writer identity does not match the task branch and base")

    base = packet.get("mutation_base_sha")
    implementation_base = packet.get("implementation_base_sha")
    if (not isinstance(base, str) or len(base) != 40
            or any(ch not in "0123456789abcdef" for ch in base)):
        raise Deny("mutation_base_sha is missing or malformed")
    if (base != implementation_base or base != packet.get("base_sha")
            or base != slot.get("base_sha") or base != slot.get("mutation_base_sha")):
        raise Deny("mutation base is incompatible with the immutable implementation base")
    if (selection.get("source_ref") != "refs/remotes/origin/main"
            or selection.get("commit_sha") != base
            or selection.get("policy") != MUTATION_BASE_POLICY
            or selection.get("observed_after_fresh_fetch") is not True
            or selection.get("selected_at") != "2026-10-23"):
        raise Deny("mutation-base selection is not the verified canonical-main snapshot")
    object_type = _run(["cat-file", "-t", base])
    if object_type.returncode != 0 or object_type.stdout.strip() != "commit":
        raise Deny("mutation_base_sha is not an available Git commit")
    tree = _run(["rev-parse", base + "^{tree}"])
    if (tree.returncode != 0
            or tree.stdout.strip() != selection.get("tree_sha")):
        raise Deny("mutation-base tree does not match its immutable selection")
    ancestor = _run(["merge-base", "--is-ancestor", base, "HEAD"])
    if ancestor.returncode != 0:
        raise Deny("mutation base is not an ancestor of the candidate HEAD")
    # P1 (SNAP-04): the declarative `source_ref` is not trusted as a label. The
    # selection must be reproducible from a concrete commit/tree, and a
    # repointed mutable ref is a hard denial even when the recorded
    # commit_sha/tree_sha are internally consistent.
    source_ref = selection.get("source_ref")
    resolved_commit = _run(["rev-parse", "--verify", source_ref + "^{commit}"])
    if resolved_commit.returncode != 0:
        raise Deny("mutation-base selection source ref is not resolvable")
    if resolved_commit.stdout.strip() != selection.get("commit_sha"):
        raise Deny("mutation-base selection source ref is repointed")
    resolved_tree = _run(["rev-parse", "--verify", source_ref + "^{tree}"])
    if (resolved_tree.returncode != 0
            or resolved_tree.stdout.strip() != selection.get("tree_sha")):
        raise Deny("mutation-base selection source tree is repointed")
    if packet.get("current_implementation_write_authorized") is not True:
        raise Deny("task packet has no prospective current-write authority")
    if packet.get("historical_source_presence_authorized") is not False:
        raise Deny("historical source-presence authority must remain false")
    if packet.get("canonical_main_integration_authorized") is not False:
        raise Deny("canonical-main integration is outside this task")
    if packet.get("gate_promotion_authorized") is not False:
        raise Deny("Gate promotion is outside this task")
    if packet.get("wildcard_source_grants_authorized") is not False:
        raise Deny("wildcard source grants are outside this task")
    if packet.get("implementation_authorized") is not True:
        raise Deny("task packet does not explicitly authorize implementation")
    if packet.get("direct_product_mutation_authorized") is not True:
        raise Deny("task packet does not explicitly authorize direct mutation")
    if packet.get("exclusive_write_paths_or_domains_state") != "EXACT_PATHS_ONLY":
        raise Deny("task packet does not bind an exact write-path state")
    if (slot.get("exclusive_write_paths_or_domains")
            != packet.get("exclusive_write_paths_or_domains")):
        raise Deny("manifest slot and task packet write domains disagree")
    for flag, expected in (
        ("current_implementation_write_authorized", True),
        ("historical_source_presence_authorized", False),
        ("canonical_main_integration_authorized", False),
        ("gate_promotion_authorized", False),
        ("wildcard_source_grants_authorized", False),
    ):
        if slot.get(flag) is not expected:
            raise Deny("manifest slot authority flag mismatch: " + flag)
    return slot, packet, base


def _v2_schema(admin_commit, path, schema_id):
    schema = load_json(_commit_text(admin_commit, path), "Root-H v2 schema")
    if (schema.get("$id") != schema_id or schema.get("type") != "object"
            or schema.get("additionalProperties") is not False
            or not isinstance(schema.get("required"), list)
            or not isinstance(schema.get("properties"), dict)):
        raise Deny("Root-H v2 schema is not a closed supported object: " + path)
    return schema


def _v2_schema_object(value, schema, label):
    if not isinstance(value, dict):
        raise Deny(label + " is not an object")
    required = schema.get("required")
    props = schema.get("properties")
    if (not isinstance(required, list) or not isinstance(props, dict)
            or schema.get("additionalProperties") is not False
            or any(key not in value for key in required)
            or any(key not in props for key in value)):
        raise Deny(label + " violates its closed schema")
    for key, rule in props.items():
        if key not in value or not isinstance(rule, dict):
            continue
        if "const" in rule and value[key] != rule["const"]:
            raise Deny(label + " constant mismatch: " + key)
        if "enum" in rule and value[key] not in rule["enum"]:
            raise Deny(label + " enum mismatch: " + key)
        kind = rule.get("type")
        if isinstance(kind, list):
            kind_ok = any((candidate == "null" and value[key] is None)
                          or (candidate == "string" and isinstance(value[key], str))
                          or (candidate == "object" and isinstance(value[key], dict))
                          or (candidate == "array" and isinstance(value[key], list))
                          or (candidate == "boolean" and type(value[key]) is bool)
                          or (candidate == "integer" and type(value[key]) is int)
                          for candidate in kind)
            if not kind_ok:
                raise Deny(label + " field has an unsupported type: " + key)
            if isinstance(value[key], str):
                if (len(value[key]) < rule.get("minLength", 0)
                        or ("pattern" in rule
                            and not re.fullmatch(rule["pattern"], value[key]))):
                    raise Deny(label + " string constraint mismatch: " + key)
        elif kind == "string" and not isinstance(value[key], str):
            raise Deny(label + " field is not a string: " + key)
        elif kind == "boolean" and type(value[key]) is not bool:
            raise Deny(label + " field is not a boolean: " + key)
        elif kind == "integer" and type(value[key]) is not int:
            raise Deny(label + " field is not an integer: " + key)
        if kind == "array" and not isinstance(value[key], list):
            raise Deny(label + " field is not an array: " + key)
        if kind == "object" and isinstance(value[key], dict):
            _v2_schema_object(value[key], rule, label + "." + key)
        if kind == "array" and isinstance(value[key], list):
            items = rule.get("items")
            if (len(value[key]) < rule.get("minItems", 0)
                    or (rule.get("uniqueItems") is True
                        and len({json.dumps(item, sort_keys=True) for item in value[key]})
                        != len(value[key]))):
                raise Deny(label + " array cardinality/uniqueness mismatch: " + key)
            if isinstance(items, dict):
                for index, item in enumerate(value[key]):
                    _v2_schema_value(item, items, "%s.%s[%s]" % (label, key, index))
        if kind == "string":
            if len(value[key]) < rule.get("minLength", 0):
                raise Deny(label + " string is too short: " + key)
            if "pattern" in rule and not re.fullmatch(rule["pattern"], value[key]):
                raise Deny(label + " string pattern mismatch: " + key)
            if rule.get("format") == "uuid":
                try:
                    uuid.UUID(value[key])
                except (ValueError, AttributeError):
                    raise Deny(label + " UUID format mismatch: " + key)
            elif rule.get("format") == "date":
                try:
                    datetime.date.fromisoformat(value[key])
                except ValueError:
                    raise Deny(label + " date format mismatch: " + key)
            elif rule.get("format") == "date-time":
                try:
                    observed = datetime.datetime.fromisoformat(
                        value[key].replace("Z", "+00:00"))
                    if observed.tzinfo is None:
                        raise ValueError("timezone absent")
                except ValueError:
                    raise Deny(label + " date-time format mismatch: " + key)
    return value


def _v2_schema_value(value, schema, label):
    if not isinstance(schema, dict):
        raise Deny(label + " schema rule is malformed")
    if "const" in schema and value != schema["const"]:
        raise Deny(label + " constant mismatch")
    kind = schema.get("type")
    if kind == "string" and not isinstance(value, str):
        raise Deny(label + " is not a string")
    if kind == "string":
        if len(value) < schema.get("minLength", 0):
            raise Deny(label + " is too short")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            raise Deny(label + " pattern mismatch")
        if schema.get("format") == "uuid":
            try:
                uuid.UUID(value)
            except ValueError:
                raise Deny(label + " UUID format mismatch")
        elif schema.get("format") == "date":
            try:
                datetime.date.fromisoformat(value)
            except ValueError:
                raise Deny(label + " date format mismatch")
        elif schema.get("format") == "date-time":
            try:
                parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    raise ValueError("timezone absent")
            except ValueError:
                raise Deny(label + " date-time format mismatch")
    elif kind == "array":
        if not isinstance(value, list) or len(value) < schema.get("minItems", 0):
            raise Deny(label + " array shape mismatch")
        if schema.get("uniqueItems") is True and len(value) != len(
                {json.dumps(item, sort_keys=True) for item in value}):
            raise Deny(label + " array duplicates")
        if isinstance(schema.get("items"), dict):
            for index, item in enumerate(value):
                _v2_schema_value(item, schema["items"], "%s[%s]" % (label, index))
    elif kind == "object":
        if not isinstance(value, dict):
            raise Deny(label + " is not an object")
        # JSON Schema permits an object with no `properties` declaration to
        # carry application-defined keys. The v2 packet's dependency entries
        # intentionally use that shape; closed objects remain closed wherever
        # the schema explicitly declares `additionalProperties: false`.
        if ("properties" in schema or "required" in schema
                or schema.get("additionalProperties") is False):
            _v2_schema_object(value, schema, label)


def _v2_commit_tree(commit, expected_tree):
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise Deny("v2 selected commit is malformed")
    object_type = _run(["cat-file", "-t", commit])
    if object_type.returncode != 0 or object_type.stdout.strip() != "commit":
        raise Deny("v2 selected commit is not an available Git commit")
    tree = _run(["rev-parse", commit + "^{tree}"])
    if tree.returncode != 0 or tree.stdout.strip() != expected_tree:
        raise Deny("v2 selected commit tree does not match the pinned observation")
    ancestor = _run(["merge-base", "--is-ancestor", commit, "HEAD"])
    if ancestor.returncode != 0:
        raise Deny("v2 selected commit is not an ancestor of candidate HEAD")


def _v2_admin_path(path, label):
    if (not isinstance(path, str) or not path.startswith(AUTHORITY_DIR + "/")
            or "\\" in path or any(ord(ch) < 32 for ch in path)
            or any(part in ("", ".", "..") for part in path.split("/"))):
        raise Deny(label + " is outside the canonical authority namespace")
    return path


def _validate_mutation_packet_v2(manifest, root_id, admin_commit, branch, packet):
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        raise Deny("v2 mutation root/branch slot is absent or ambiguous")
    trust = manifest.get("root_h_mutation_base_v2")
    if (not isinstance(trust, dict)
            or trust.get("schema_version") != "root-h-mutation-base-v2-trust-index.v1"
            or trust.get("task_packet_schema_path") != MUTATION_V2_PACKET_SCHEMA_PATH
            or trust.get("observation_schema_path") != MUTATION_V2_OBSERVATION_SCHEMA_PATH
            or trust.get("accepted_mutation_base_schema_path") != MUTATION_V2_ACCEPTANCE_SCHEMA_PATH
            or trust.get("owner_decision_witness_schema_path") != MUTATION_V2_OWNER_WITNESS_SCHEMA_PATH
            or trust.get("owner_decision_witness_registry_schema_path")
                != MUTATION_V2_OWNER_WITNESS_REGISTRY_SCHEMA_PATH
            or trust.get("owner_decision_witness_registry_path")
                != MUTATION_V2_OWNER_WITNESS_REGISTRY_PATH):
        raise Deny("v2 trust index or fixed schema paths are absent or unsupported")
    if packet.get("mutation_base_schema") != MUTATION_V2_SCHEMA:
        raise Deny("task packet is not an explicit mutation-base v2 packet")
    if packet.get("mutation_base_schema_path") != MUTATION_V2_PACKET_SCHEMA_PATH:
        raise Deny("v2 task packet schema path is not the fixed trusted path")
    packet_schema = _v2_schema(admin_commit, MUTATION_V2_PACKET_SCHEMA_PATH,
                               "root-h-mutation-task-packet.v2")
    _v2_schema_object(packet, packet_schema, "v2 task packet")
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
    if not required_authority.issubset(set(packet_schema["required"])):
        raise Deny("v2 packet schema omits required authority identity fields")
    for key, expected in (("schema_version", PACKET_SCHEMA),
                          ("portfolio_id", EXPANSION_PORTFOLIO),
                          ("root_id", root_id), ("goal_id", slot.get("goal_id")),
                          ("branch", branch), ("root_branch", branch)):
        if not isinstance(packet.get(key), str) or packet.get(key) != expected:
            raise Deny("v2 task packet identity mismatch: " + key)
    writer = packet.get("assigned_writer")
    writer_schema = packet_schema["properties"].get("assigned_writer")
    _v2_schema_object(writer, writer_schema, "v2 assigned writer")
    writer_fields = {"thread_id", "host_id", "worktree_path", "branch", "base_sha"}
    if set(writer) != writer_fields:
        raise Deny("v2 assigned writer identity is not exact")
    if writer["branch"] != branch or writer["base_sha"] != packet.get("base_sha"):
        raise Deny("v2 assigned writer does not match branch and base")
    for key in ("thread_id", "host_id", "worktree_path"):
        if not isinstance(writer[key], str) or not writer[key]:
            raise Deny("v2 assigned writer has an empty identity: " + key)

    for key, expected in (("implementation_authorized", True),
                          ("current_implementation_write_authorized", True),
                          ("direct_product_mutation_authorized", True),
                          ("historical_source_presence_authorized", False),
                          ("canonical_main_integration_authorized", False),
                          ("gate_promotion_authorized", False),
                          ("wildcard_source_grants_authorized", False)):
        if packet.get(key) is not expected or slot.get(key) is not expected:
            raise Deny("v2 authority flag is absent or contradictory: " + key)
    domains = packet.get("exclusive_write_paths_or_domains")
    if (packet.get("exclusive_write_paths_or_domains_state") != "EXACT_PATHS_ONLY"
            or not isinstance(domains, list) or not domains
            or domains != slot.get("exclusive_write_paths_or_domains")):
        raise Deny("v2 exact write paths disagree with the root slot")

    selection_schema = packet_schema["properties"].get("mutation_base_selection")
    selection = packet.get("mutation_base_selection")
    if not isinstance(selection_schema, dict) or not isinstance(selection, dict):
        raise Deny("v2 mutation-base selection schema or value is malformed")
    alternatives = selection_schema.get("oneOf")
    if not isinstance(alternatives, list):
        raise Deny("v2 selection schema has no closed snapshot alternatives")
    snapshot_types = set()
    for alternative in alternatives:
        if not isinstance(alternative, dict):
            continue
        observation_rule = ((alternative.get("properties") or {})
                            .get("observation_type"))
        if isinstance(observation_rule, dict) and isinstance(
                observation_rule.get("const"), str):
            snapshot_types.add(observation_rule["const"])
    if snapshot_types != {"CANONICAL_REF_SNAPSHOT", "ACCEPTED_DEPENDENCY_SNAPSHOT"}:
        raise Deny("v2 schema does not define the two approved snapshot alternatives")
    matched = []
    for alternative in alternatives:
        try:
            _v2_schema_object(selection, alternative, "v2 mutation-base selection")
            matched.append(alternative)
        except Deny:
            pass
    if len(matched) != 1:
        raise Deny("v2 mutation-base selection does not match exactly one snapshot type")

    observation_path = _v2_admin_path(
        selection.get("observation_record_path"), "v2 observation path")
    observed_blob = _commit_blob(admin_commit, observation_path)
    if observed_blob != selection.get("observation_record_blob_sha"):
        raise Deny("v2 observation blob does not match immutable task selection")
    index = trust.get("observations")
    if not isinstance(index, list):
        raise Deny("v2 trusted observation index is malformed")
    indexed = [item for item in index if isinstance(item, dict)
               and item.get("observation_id") == selection.get("observation_id")]
    if len(indexed) != 1:
        raise Deny("v2 observation is not uniquely pinned by the trust index")
    pin = indexed[0]
    for key, expected in (("record_path", observation_path),
                          ("record_blob_sha", observed_blob),
                          ("record_type", selection.get("observation_type")),
                          ("commit_sha", selection.get("commit_sha")),
                          ("tree_sha", selection.get("tree_sha")),
                          ("issuer_id", selection.get("issuer_id")),
                          ("root_id", root_id), ("goal_id", packet.get("goal_id")),
                          ("branch", branch)):
        if pin.get(key) != expected:
            raise Deny("v2 observation trust pin mismatch: " + key)

    observation_schema = _v2_schema(
        admin_commit, MUTATION_V2_OBSERVATION_SCHEMA_PATH,
        "root-h-mutation-base-observation.v1")
    observation = load_json(_commit_text(admin_commit, observation_path),
                            "v2 immutable observation")
    _v2_schema_object(observation, observation_schema, "v2 observation")
    for key in ("observation_id", "observation_type", "observed_at", "source_ref",
                "commit_sha", "tree_sha", "issuer_id"):
        if observation.get(key) != selection.get(key):
            raise Deny("v2 observation/task selection mismatch: " + key)
    if (observation.get("root_id") != root_id
            or observation.get("goal_id") != packet.get("goal_id")
            or observation.get("branch") != branch
            or observation.get("writer_thread_id") != writer.get("thread_id")
            or observation.get("writer_worktree") != writer.get("worktree_path")
            or observation.get("implementation_base_sha") != packet.get("implementation_base_sha")
            or observation.get("mutation_base_sha") != packet.get("mutation_base_sha")):
        raise Deny("v2 observation is not bound to this task and exact writer")
    product_paths = packet.get("product_paths")
    test_paths = packet.get("test_paths")
    if not isinstance(product_paths, list) or not isinstance(test_paths, list):
        raise Deny("v2 product/test path ownership is malformed")
    raw_task_paths = product_paths + test_paths
    task_paths = sorted(set(raw_task_paths))
    if (not task_paths or len(task_paths) != len(raw_task_paths)
            or task_paths != _v2_exact_paths(raw_task_paths, "v2 task write paths")
            or sorted(observation.get("source_paths") or []) != task_paths
            or sorted(domains) != task_paths):
        raise Deny("v2 observation source paths do not match exact task ownership")

    issuer_path = _v2_admin_path(selection.get("issuer_authority_path"),
                                 "v2 issuer authority path")
    if issuer_path != observation.get("owner_authorization_ref"):
        raise Deny("v2 observation issuer reference mismatch")
    issuer_blob = _commit_blob(admin_commit, issuer_path)
    if issuer_blob != selection.get("issuer_authority_blob_sha"):
        raise Deny("v2 issuer authority blob is not pinned")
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

    base = selection.get("commit_sha")
    root_base = packet.get("root_base_sha")
    if (packet.get("mutation_base_sha") != base
            or packet.get("implementation_base_sha") != base
            or packet.get("base_sha") != base
            or slot.get("base_sha") != base
            or not isinstance(root_base, str)
            or slot.get("root_base_sha") != root_base
            or slot.get("implementation_base_sha", base) != base
            or slot.get("mutation_base_sha") != base):
        raise Deny("v2 pinned base disagrees with task, root slot, or implementation base")
    _v2_commit_tree(base, selection.get("tree_sha"))
    root_tree = _run(["rev-parse", root_base + "^{tree}"])
    if root_tree.returncode != 0:
        raise Deny("v2 historical root base is not an available Git commit")
    _v2_commit_tree(root_base, root_tree.stdout.strip())
    root_ancestor = _run(["merge-base", "--is-ancestor", root_base, base])
    if root_ancestor.returncode != 0:
        raise Deny("v2 historical root base is not an ancestor of the selected base")
    if selection.get("observation_type") == "CANONICAL_REF_SNAPSHOT":
        if selection.get("source_ref") != "refs/remotes/origin/main":
            raise Deny("canonical v2 snapshot has an unsupported source ref")
        if any(key in selection for key in ("dependency_root_id", "dependency_goal_id",
                                             "dependency_branch")) or \
                selection.get("accepted_record_path") is not None or \
                selection.get("accepted_record_blob_sha") is not None:
            raise Deny("canonical v2 snapshot carries dependency acceptance fields")
    elif selection.get("observation_type") == "ACCEPTED_DEPENDENCY_SNAPSHOT":
        _validate_v2_accepted_dependency(manifest, admin_commit, selection,
                                         observation, task_paths)
    else:
        raise Deny("v2 observation type is unsupported")
    return slot, packet, base


def _v2_exact_paths(paths, label):
    if not isinstance(paths, list) or not paths:
        raise Deny(label + " must be a nonempty path list")
    result = []
    for path in paths:
        if (not isinstance(path, str) or not path or path.startswith("/")
                or "\\" in path or any(ord(ch) < 32 for ch in path)
                or any(ch in path for ch in "*?[]")
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise Deny(label + " contains a non-canonical or wildcard path")
        result.append(path)
    return sorted(result)


def _validate_v2_owner_decision_witness(admin_commit, trust, acceptance,
                                       expected, task_paths):
    """Fail closed until Owner identity is independently authenticated.

    Current admin-pinned witness records can bind bytes and scope, but the
    resolver has no independent issuer proof. A free-text source reference or
    a matching admin-authored expansion is not Owner authentication.
    """
    raise Deny("independent Owner issuer authentication is unavailable")

def _validate_v2_accepted_dependency(manifest, admin_commit, selection,
                                     observation, task_paths):
    path = _v2_admin_path(selection.get("accepted_record_path"),
                          "accepted dependency record path")
    blob = selection.get("accepted_record_blob_sha")
    if not isinstance(path, str) or not isinstance(blob, str):
        raise Deny("accepted dependency snapshot lacks its acceptance record")
    try:
        actual = _commit_blob(admin_commit, path)
    except Deny:
        raise Deny("accepted dependency acceptance record is absent")
    if actual != blob or observation.get("accepted_record_path") != path \
            or observation.get("accepted_record_blob_sha") != blob:
        raise Deny("accepted dependency acceptance record blob is mismatched")
    dependency_identity = {
        "dependency_root_id": "candidate_root_id",
        "dependency_goal_id": "candidate_goal_id",
        "dependency_branch": "candidate_branch",
    }
    if any(observation.get(key) != selection.get(key)
           for key in dependency_identity):
        raise Deny("accepted dependency observation identity mismatch")
    expected_ref = "refs/remotes/origin/" + str(selection.get("dependency_branch"))
    if selection.get("source_ref") != expected_ref:
        raise Deny("accepted dependency source ref is not bound to its branch")
    trust = manifest.get("root_h_mutation_base_v2") or {}
    registry = trust.get("accepted_mutation_bases")
    if not isinstance(registry, list):
        raise Deny("accepted mutation-base registry is malformed")
    schema_path = trust.get("accepted_mutation_base_schema_path")
    if schema_path != MUTATION_V2_ACCEPTANCE_SCHEMA_PATH:
        raise Deny("accepted mutation-base schema path is not fixed")
    schema = _v2_schema(admin_commit, schema_path,
                        "root-h-accepted-mutation-base.v2")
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
    matching_acceptances = []
    requested_path_record = None
    for item in registry:
        if not isinstance(item, dict):
            raise Deny("accepted mutation-base registry entry is malformed")
        item_path, item_blob = item.get("record_path"), item.get("record_blob_sha")
        try:
            item_path = _v2_admin_path(item_path, "accepted registry record path")
        except Deny:
            raise Deny("accepted mutation-base registry path is not canonical")
        if not isinstance(item_blob, str):
            raise Deny("accepted mutation-base registry pin is incomplete")
        actual_item_blob = _commit_blob(admin_commit, item_path)
        if actual_item_blob != item_blob:
            raise Deny("accepted mutation-base registry blob mismatch")
        item_record = load_json(_commit_text(admin_commit, item_path),
                                "accepted mutation-base registry record")
        _v2_schema_object(item_record, schema, "accepted mutation-base registry record")
        if item.get("record_id") != item_record.get("record_id"):
            raise Deny("accepted mutation-base registry record identity mismatch")
        for key in ("candidate_root_id", "candidate_goal_id", "candidate_branch",
                    "candidate_commit_sha", "candidate_tree_sha", "consumer_root_id",
                    "consumer_goal_id", "consumer_branch"):
            if key in item and item.get(key) != item_record.get(key):
                raise Deny("accepted mutation-base registry identity mismatch: " + key)
        same_candidate = all(item_record.get(key) == expected_value for key, expected_value
                             in expected.items())
        if not same_candidate:
            continue
        if item_record.get("decision") == "REVOKE":
            raise Deny("accepted dependency base has a trusted revocation record")
        if item_record.get("decision") != "ACCEPT" or item_record.get("status") != "ACTIVE":
            raise Deny("accepted dependency registry has a conflicting decision")
        matching_acceptances.append((item_path, item_blob, item_record))
        if item_path == path and item_blob == blob:
            requested_path_record = item_record
    if len(matching_acceptances) != 1 or requested_path_record is None:
        raise Deny("dependency has no unique trusted ACCEPTED_AS_MUTATION_BASE decision")
    record = requested_path_record
    if (record.get("record_type") != "ACCEPTED_AS_MUTATION_BASE"
            or record.get("issuer_id") != "portfolio-owner"
            or not isinstance(record.get("issuer_decision_ref"), str)
            or not record.get("issuer_decision_ref")):
        raise Deny("dependency base lacks a typed Owner acceptance decision")
    if (record.get("supersedes_record_path") is not None
            or record.get("supersedes_record_blob_sha") is not None
            or record.get("revocation_reason") is not None):
        raise Deny("accepted mutation-base record has contradictory revocation fields")
    if sorted(record.get("consumer_source_paths") or []) != task_paths:
        raise Deny("Owner acceptance consumer source paths do not match exact task paths")
    _validate_v2_owner_decision_witness(
        admin_commit, trust, record, expected, task_paths)


def _validate_mutation_packet(manifest, root_id, admin_commit, branch):
    slot = resolved_slot(manifest, root_id, branch)
    if slot is None:
        raise Deny("mutation root/branch/goal slot is absent or ambiguous")
    packet, _ = load_validated_packet(slot, admin_commit, require_domains=True,
                                      expected_goal_id=slot.get("goal_id"))
    version = packet.get("mutation_base_schema")
    if version == MUTATION_BASE_SCHEMA:
        return _validate_mutation_packet_v1(manifest, root_id, admin_commit, branch)
    if version == MUTATION_V2_SCHEMA:
        return _validate_mutation_packet_v2(manifest, root_id, admin_commit,
                                            branch, packet)
    raise Deny("task packet has no supported explicit mutation-base schema")


def _nul_src_paths(args):
    p = _run_bytes(args)
    if p.returncode != 0:
        raise Deny("source mutation Git enumeration failed")
    data = p.stdout
    if not data:
        return set()
    if not data.endswith(b"\0"):
        raise Deny("source mutation Git output is not NUL terminated")
    raw_paths = data[:-1].split(b"\0")
    if any(not path for path in raw_paths):
        raise Deny("source mutation Git output contains an empty path record")
    paths = set()
    for raw in raw_paths:
        if not raw.startswith(b"src/"):
            raise Deny("source mutation Git output escaped the src/ domain")
        try:
            path = raw.decode("utf-8", "strict")
        except UnicodeDecodeError:
            raise Deny("source mutation path is not valid UTF-8")
        if (path.startswith("/") or "\\" in path
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise Deny("source mutation path is non-canonical")
        paths.add(path)
    return paths


def _canonical_src_path(raw):
    """Decode and canonicalize one NUL-separated Git path under src/."""
    if not raw.startswith(b"src/"):
        raise Deny("source mutation Git output escaped the src/ domain")
    try:
        path = raw.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Deny("source mutation path is not valid UTF-8")
    if (path.startswith("/") or "\\" in path
            or any(part in ("", ".", "..") for part in path.split("/"))):
        raise Deny("source mutation path is non-canonical")
    return path


def _nul_name_status_paths(args):
    """Enumerate every path on BOTH sides of a rename/copy-aware diff."""
    p = _run_bytes(args)
    if p.returncode != 0:
        raise Deny("source mutation Git enumeration failed")
    data = p.stdout
    if not data:
        return set()
    if not data.endswith(b"\0"):
        raise Deny("source mutation Git output is not NUL terminated")
    tokens = data[:-1].split(b"\0")
    if any(not token for token in tokens):
        raise Deny("source mutation Git output contains an empty path record")
    paths = set()
    index = 0
    while index < len(tokens):
        try:
            status = tokens[index].decode("ascii")
        except UnicodeDecodeError:
            raise Deny("source mutation Git status is malformed")
        if (not status or status[0] not in "ACDMRTUXB"
                or any(ch not in "0123456789" for ch in status[1:])):
            raise Deny("source mutation Git status is malformed")
        width = 2 if status[0] in "RC" else 1
        if index + width >= len(tokens):
            raise Deny("source mutation Git output is truncated")
        for raw in tokens[index + 1:index + 1 + width]:
            paths.add(_canonical_src_path(raw))
        index += 1 + width
    return paths


def _nul_flagged_src_paths(args):
    """Reject src paths whose index flags could hide changes from the inventory.

    `git ls-files -v` marks normal cached entries with `H`, skip-worktree with
    `S`, and assume-unchanged entries with a lowercase tag. Both hidden-state
    flags make the diff-based inventory incomplete, so admission fails closed
    instead of reporting a falsely clean tree.
    """
    p = _run_bytes(args)
    if p.returncode != 0:
        raise Deny("source mutation Git enumeration failed")
    data = p.stdout
    if not data:
        return
    if not data.endswith(b"\0"):
        raise Deny("source mutation Git output is not NUL terminated")
    for raw in data[:-1].split(b"\0"):
        if len(raw) < 3 or raw[1:2] != b" ":
            raise Deny("source mutation index flag output is malformed")
        tag = raw[0:1]
        path = _canonical_src_path(raw[2:])
        if tag != b"H":
            label = {
                b"S": "skip-worktree",
                b"h": "assume-unchanged",
            }.get(tag, "index-flag")
            raise Deny(
                "source mutation inventory is blind to an index-flag path: "
                + json.dumps(path) + " (" + label + ")")


def _source_mutation_inventory(base):
    sources = set()
    plain = set()
    for command in (
        ["diff", "--name-only", "-z", "--no-renames", base, "HEAD", "--", "src/"],
        ["diff", "--cached", "--name-only", "-z", "--no-renames", "--", "src/"],
    ):
        plain.update(_nul_src_paths(command))
    plain.update(_nul_src_paths(
        ["diff", "--name-only", "-z", "--no-renames", "--", "src/"]))
    stable_plain = set()
    for command in (
        ["diff", "--name-only", "-z", "--no-renames", base, "HEAD", "--", "src/"],
        ["diff", "--cached", "--name-only", "-z", "--no-renames", "--", "src/"],
    ):
        stable_plain.update(_nul_src_paths(command))
    rename_aware = set()
    for command in (
        ["diff", "--name-status", "-z", "-M", base, "HEAD", "--", "src/"],
        ["diff", "--cached", "--name-status", "-z", "-M", "--", "src/"],
    ):
        rename_aware.update(_nul_name_status_paths(command))
    # Rename compaction must never lose a side of the change. If the
    # rename-aware enumeration disagrees with the exhaustive no-renames
    # enumeration, admission fails closed rather than trusting either view.
    if rename_aware != stable_plain:
        raise Deny("source mutation rename-aware inventory disagrees with no-renames")
    sources.update(plain)
    sources.update(_nul_src_paths(
        ["ls-files", "--others", "--exclude-standard", "-z", "--", "src/"]))
    sources.update(_nul_src_paths(
        ["ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", "src/"]))
    _nul_flagged_src_paths(["ls-files", "-v", "-z", "--", "src/"])
    return sorted(sources)


def _pinned_canonical_main_base(manifest, admin_commit):
    """Derive the canonical-main comparison base from the pinned admin corpus.

    The mutable tracking ref `refs/remotes/origin/main` is never trusted as the
    admission comparison base: a repointed local ref must not change which
    commit the non-writer tree is compared against. Instead every
    CANONICAL_REF_SNAPSHOT observation pinned by the immutable admin manifest
    must be digest-resolvable, describe the canonical-main ref, and agree on a
    single commit/tree pair. Any missing or inconsistent pin fails closed.
    """
    trust = manifest.get("root_h_mutation_base_v2")
    if not isinstance(trust, dict):
        raise Deny("canonical-main comparison base is unavailable")
    observations = trust.get("observations")
    if not isinstance(observations, list) or not observations:
        raise Deny("canonical-main comparison base is unavailable")
    pins = set()
    for entry in observations:
        if not isinstance(entry, dict):
            raise Deny("canonical-main observation pin is malformed")
        if entry.get("record_type") != "CANONICAL_REF_SNAPSHOT":
            continue
        record_path = entry.get("record_path")
        record_blob = entry.get("record_blob_sha")
        commit_sha = entry.get("commit_sha")
        tree_sha = entry.get("tree_sha")
        if (not isinstance(record_path, str) or not record_path
                or not isinstance(record_blob, str) or not record_blob
                or not isinstance(commit_sha, str) or not commit_sha
                or not isinstance(tree_sha, str) or not tree_sha):
            raise Deny("canonical-main observation pin is malformed")
        if _commit_blob(admin_commit, record_path) != record_blob:
            raise Deny("canonical-main observation pin digest mismatch")
        observation = load_json(_commit_text(admin_commit, record_path),
                                "canonical-main observation")
        if (observation.get("observation_type") != "CANONICAL_REF_SNAPSHOT"
                or observation.get("source_ref") != "refs/remotes/origin/main"
                or observation.get("commit_sha") != commit_sha
                or observation.get("tree_sha") != tree_sha):
            raise Deny("canonical-main observation pin disagrees with its record")
        pins.add((commit_sha, tree_sha))
    if len(pins) != 1:
        raise Deny("canonical-main observations do not agree on one pinned base")
    return pins.pop()


CANDIDATE_CONTENT_CAP = 1 << 20
CONFLICT_MARKER = re.compile(rb"(?m)^(?:<{7}|={7}|>{7})(?: |\r?$)")


def _candidate_data_denial(data):
    if data is None:
        return None
    if len(data) > CANDIDATE_CONTENT_CAP:
        return "candidate exceeds 1 MiB"
    if b"\0" in data:
        return "candidate content is binary"
    if CONFLICT_MARKER.search(data):
        return "candidate content contains conflict markers"
    return None


def _index_blob_bytes(path):
    """Staged content is what a commit would record, so verify it too."""
    size = _run(["cat-file", "-s", ":" + path])
    if size.returncode != 0:
        return None
    try:
        declared = int(size.stdout.strip() or "0")
    except ValueError:
        raise Deny("candidate index entry size is unreadable")
    if declared > CANDIDATE_CONTENT_CAP:
        raise Deny("candidate exceeds 1 MiB")
    blob = _run_bytes(["cat-file", "blob", ":" + path])
    if blob.returncode != 0:
        raise Deny("candidate index content is unreadable")
    return blob.stdout


def _head_tree_entry(path):
    """Return (mode, blob_sha) for a path as committed at HEAD, else None."""
    listing = _run(["ls-tree", "-z", "HEAD", "--", path])
    if listing.returncode != 0 or not listing.stdout.strip():
        return None
    record = listing.stdout.split("\0")[0]
    fields = record.split()
    if len(fields) < 3 or fields[1] != "blob":
        return None
    return fields[0], fields[2]


def _deny_unsafe_head_content(repo_root, real_root, allowed_set, path):
    """HEAD is a commit candidate too: a clean index can hide committed poison."""
    entry = _head_tree_entry(path)
    if entry is None:
        return
    mode, sha = entry
    if mode == "120000":
        blob = _run_bytes(["cat-file", "blob", sha])
        if blob.returncode != 0:
            raise Deny("candidate committed symlink target is unreadable")
        target = os.path.realpath(
            os.path.join(os.path.dirname(os.path.join(repo_root, path)),
                         blob.stdout.decode("utf-8", "strict")))
        if os.path.commonpath([real_root, target]) != real_root:
            raise Deny("candidate symlink escapes the repository")
        if os.path.relpath(target, real_root) not in allowed_set:
            raise Deny("candidate symlink crosses the write domain")
        return
    if mode not in ("100644", "100755"):
        raise Deny("candidate is not a regular file")
    size = _run(["cat-file", "-s", sha])
    if size.returncode != 0:
        raise Deny("candidate committed content is unreadable")
    try:
        declared = int(size.stdout.strip() or "0")
    except ValueError:
        raise Deny("candidate committed content size is unreadable")
    if declared > CANDIDATE_CONTENT_CAP:
        raise Deny("candidate exceeds 1 MiB")
    blob = _run_bytes(["cat-file", "blob", sha])
    if blob.returncode != 0:
        raise Deny("candidate committed content is unreadable")
    denial = _candidate_data_denial(blob.stdout)
    if denial is not None:
        raise Deny(denial)


def _candidate_content_denials(paths, allowed_paths):
    """P5 (ADM-13/FAIL-01): inspect content of unauthorized-path-free candidates.

    Path authorization alone admitted a symlink escaping the repository and a
    conflict-marker blob. Content, file type, symlink target containment, and
    size are part of the write record, so an authorized path must still carry
    admissible content.
    """
    root = _run(["rev-parse", "--show-toplevel"])
    if root.returncode != 0:
        raise Deny("candidate repository root is unresolvable")
    repo_root = root.stdout.strip()
    real_root = os.path.realpath(repo_root)
    allowed_set = set(allowed_paths)
    denials = []
    for path in sorted(paths):
        try:
            recorded = _run(["ls-files", "-s", "--", path])
            if recorded.returncode != 0:
                raise Deny("candidate index entry is unreadable")
            fields = recorded.stdout.split()
            recorded_mode = fields[0] if fields else ""
            full = os.path.join(repo_root, path)
            if recorded_mode == "120000" or os.path.islink(full):
                if os.path.islink(full):
                    target = os.path.realpath(full)
                else:
                    blob = _run_bytes(["cat-file", "blob", ":" + path])
                    if blob.returncode != 0:
                        raise Deny("candidate symlink target is unreadable")
                    target = os.path.realpath(
                        os.path.join(os.path.dirname(full),
                                     blob.stdout.decode("utf-8", "strict")))
                if os.path.commonpath([real_root, target]) != real_root:
                    raise Deny("candidate symlink escapes the repository")
                relative = os.path.relpath(target, real_root)
                if relative not in allowed_set:
                    raise Deny("candidate symlink crosses the write domain")
                continue
            if not os.path.lexists(full):
                continue
            st = os.lstat(full)
            if not stat.S_ISREG(st.st_mode):
                raise Deny("candidate is not a regular file")
            if st.st_size > CANDIDATE_CONTENT_CAP:
                raise Deny("candidate exceeds 1 MiB")
            with open(full, "rb") as handle:
                worktree_data = handle.read(CANDIDATE_CONTENT_CAP + 1)
            for data in (worktree_data, _index_blob_bytes(path)):
                denial = _candidate_data_denial(data)
                if denial is not None:
                    raise Deny(denial)
            if recorded_mode:
                _deny_unsafe_head_content(repo_root, real_root, allowed_set,
                                          path)
        except Deny as denial:
            denials.append("%s: %s" % (path, denial))
        except (OSError, UnicodeDecodeError) as exc:
            denials.append("%s: candidate content is uninspectable: %s"
                           % (path, exc))
    return denials


def source_mutation_authorization(manifest, record, root_id, admin_commit,
                                  branch, transfers):
    if not root_id or not branch:
        # A non-writer has no task packet, so compare against the immutable
        # canonical-main base pinned by the admin corpus. The mutable local
        # tracking ref is deliberately ignored: repointing it must not move the
        # admission comparison base. If no consistent pin exists, fail closed.
        try:
            base, pinned_tree = _pinned_canonical_main_base(manifest, admin_commit)
            base_result = _run(["rev-parse", "--verify", base + "^{commit}"])
            if base_result.returncode != 0:
                raise Deny("canonical-main comparison base is unavailable")
            base = base_result.stdout.strip()
            object_type = _run(["cat-file", "-t", base])
            if object_type.returncode != 0 or object_type.stdout.strip() != "commit":
                raise Deny("canonical-main comparison base is not a commit")
            tree_check = _run(["rev-parse", base + "^{tree}"])
            if (tree_check.returncode != 0
                    or tree_check.stdout.strip() != pinned_tree):
                raise Deny("canonical-main comparison base tree is unavailable")
            ancestor = _run(["merge-base", "--is-ancestor", base, "HEAD"])
            if ancestor.returncode != 0:
                raise Deny("canonical-main comparison base is not an ancestor of HEAD")
            paths = _source_mutation_inventory(base)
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
        paths = _source_mutation_inventory(base)
    except (Deny, AttributeError, TypeError, KeyError, ValueError) as denial:
        return _mutation_failure(denial)
    unauthorized = []
    for path in paths:
        allowed = current_authorized(manifest, record, root_id, admin_commit,
                                     path, branch, transfers,
                                     packet.get("goal_id"))
        status = "AUTHORIZED_CURRENT" if allowed else "UNAUTHORIZED"
        _mutation_emit("path", "%s status=%s" % (json.dumps(path), status))
        if not allowed:
            unauthorized.append(path)
    allowed_paths = [path for path in paths if path not in set(unauthorized)]
    try:
        content_denials = _candidate_content_denials(allowed_paths, allowed_paths)
    except Deny as denial:
        return _mutation_failure(denial, len(unauthorized))
    _mutation_emit("changed-path-count", len(paths))
    _mutation_emit("unauthorized-change-count",
                   len(unauthorized) + len(content_denials))
    _mutation_emit("mutation-base-sha", base)
    if unauthorized or content_denials:
        _mutation_emit("status", "FAIL")
        for path in unauthorized:
            sys.stderr.write("FAIL  unauthorized source mutation: %s\n"
                             % json.dumps(path))
        for denial in content_denials:
            sys.stderr.write("FAIL  unsafe candidate content: %s\n" % denial)
        return False
    _mutation_emit("status", "PASS")
    return True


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
        _mutation_failure("source authority has no validated baseline")
        sys.stderr.write("FAIL  source authorization: empty derived authority set\n")
        return 1

    emit("admin-commit", commit)
    emit("base-record", manifest["authority_normalization_20260925"]["record_blob_sha"])
    for amendment in amendments:
        emit("amendment%d" % amendment["index"], amendment["blob"])
    for index, transfer in enumerate(transfers, 1):
        emit("current-write-transfer%d" % index, transfer["blob"])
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
            elif dependency_authorized(manifest, record, root_id, commit, path,
                                       branch, transfers):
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
