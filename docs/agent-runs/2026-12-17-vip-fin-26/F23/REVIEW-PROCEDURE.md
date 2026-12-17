# F23 read-only composition review procedure

Check out the exact frozen F23 candidate in a clean worktree, confirm its commit/tree/parent, then run the procedure with its source Git objects available. This procedure reads Git objects and documentation only; it does not run product tests, build the app, load a model, inspect protected paths, or access media/providers.

## 1. Pin the comparison

Record `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, `git rev-parse HEAD^`, remote, branch, and `git status --short --branch`. The intended pre-review candidate is `50589cf5bd56f240ad3303724a958ee94f9c6858`, tree `4bfe3b85a95a66a6d091ef0a3c8fd24e8923559f`, parent `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`. After a documentation successor is frozen, use its exact SHA/tree/parent from its commit receipt and verify that all changed paths are the authorized F23 documentation paths below.

## 2. Recompute provenance rows and source commit:path blobs

Save this as a temporary script outside the repository or run it inline. Set `MANIFEST` and `CANDIDATE` to the exact checkout manifest and candidate commit. It parses five-cell provenance rows (`component | path | source commit | blob | disposition`), verifies every source Git object, detects duplicate attributions, counts PROJECT rows and unique paths, and prints paths with more than one legitimate provenance source for manual disposition review.

```python
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

MANIFEST = Path("docs/agent-runs/2026-12-17-vip-fin-26/F23/COMPOSITION-MANIFEST.md")
CANDIDATE = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

candidate = git("rev-parse", f"{CANDIDATE}^{{commit}}")
candidate_tree = git("rev-parse", f"{candidate}^{{tree}}")
print(f"candidate={candidate} tree={candidate_tree}")

expected_final = {
    "src/vip_fvs/mcp_tools.py": "3ee0732f0dae7c9bf9bca04d7636a017fd19e15c",
    "src/vip_fvs/semantic_index.py": "14b347d14f51085b18fca2a9cdcb52b6865b4893",
}
for path, expected_blob in expected_final.items():
    actual_blob = git("rev-parse", f"{candidate}:{path}")
    if actual_blob != expected_blob:
        raise SystemExit(f"candidate overlay mismatch {path}: expected {expected_blob}, got {actual_blob}")
accepted_e12 = git("rev-parse", "3213050daeef45defc88079d99455b74bfd07e8e:src/vip_fvs/mcp_tools.py")
candidate_e12 = subprocess.check_output(["git", "show", f"{candidate}:src/vip_fvs/mcp_tools.py"])
accepted_e12_bytes = subprocess.check_output(["git", "show", "3213050daeef45defc88079d99455b74bfd07e8e:src/vip_fvs/mcp_tools.py"])
if accepted_e12 != "515ab9d27359fba21753850eda852285d334f560" or candidate_e12 + b"\n" != accepted_e12_bytes:
    raise SystemExit("E12-C2 content relationship or exact one-LF difference changed")
receipt_path = "0d7f19c0bb899ee4a38ee8d11277b425bf3208e7:docs/agent-runs/2026-12-17-vip-fin-26/E12/RECEIPT.md"
receipt_blob = git("rev-parse", receipt_path)
if receipt_blob != "610a5a41f7b467383ede3bf51e81a2f0e4c661f4":
    raise SystemExit(f"E12 receipt blob mismatch: {receipt_blob}")

rows = []
project_rows = []
for line_no, line in enumerate(MANIFEST.read_text().splitlines(), 1):
    if not line.startswith("|"):
        continue
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    if len(cells) != 5 or cells[4] not in {"PROJECT", "BASE_REUSE"}:
        continue
    path = cells[1].strip("`")
    source = cells[2].strip("`")
    blob = cells[3].strip("`")
    if not re.fullmatch(r"[0-9a-f]{40}", source) or not re.fullmatch(r"[0-9a-f]{40}", blob):
        raise SystemExit(f"invalid source/blob at manifest line {line_no}")
    actual = git("rev-parse", f"{source}:{path}")
    if actual != blob:
        raise SystemExit(f"blob mismatch at line {line_no}: {source}:{path} expected {blob}, got {actual}")
    row = (line_no, cells[0], path, source, blob, cells[4])
    rows.append(row)
    if cells[4] == "PROJECT":
        project_rows.append(row)

keys = [(r[2], r[3], r[4], r[5]) for r in rows]
duplicates = [key for key, n in Counter(keys).items() if n > 1]
if duplicates:
    raise SystemExit(f"duplicate source attribution(s): {duplicates}")
by_path = defaultdict(list)
for row in rows:
    by_path[row[2]].append(row)
print(f"verified PROJECT rows={len(project_rows)} PROJECT unique paths={len({r[2] for r in project_rows})}; all dispositions checked={len(rows)}")
print("multi-source paths (review each attribution and final disposition):")
for path, entries in sorted(by_path.items()):
    if len(entries) > 1:
        print(path, [(e[1], e[3], e[4], e[5]) for e in entries])
print("source objects verified; no claim about test execution follows from this check")
```

Expected counts for this corrected manifest are **157 PROJECT rows** and **155 unique paths**. Review every printed multi-source path: preserve distinct component provenance when the source blobs or source commits differ, identify superseded blobs, and ensure one unambiguous final-tree blob is recorded. A repeated identical `(path, source commit, blob, disposition)` is redundant and should not be counted twice.

## 3. Verify final overlays and candidate-tree mapping

For each row under **Final-tree overlay and acceptance closure**, run `git rev-parse <candidate>:<path>` and compare it with the stated final blob. The current final-tree identities are:

- `src/vip_fvs/mcp_tools.py` → F23 blob `3ee0732f0dae7c9bf9bca04d7636a017fd19e15c`; accepted E12-C2 source blob `515ab9d27359fba21753850eda852285d334f560` differs only by one trailing LF. Verify `git show <candidate>:src/vip_fvs/mcp_tools.py` plus one LF equals the accepted source bytes.
- `src/vip_fvs/semantic_index.py` → accepted A11-C3 blob `14b347d14f51085b18fca2a9cdcb52b6865b4893`.

The E12 acceptance receipt is available as immutable commit/path `0d7f19c0bb899ee4a38ee8d11277b425bf3208e7:docs/agent-runs/2026-12-17-vip-fin-26/E12/RECEIPT.md`, blob `610a5a41f7b467383ede3bf51e81a2f0e4c661f4`.

For all other paths with multiple source rows, compare the exact candidate tree blob and record whether the final bytes are an accepted source projection, unchanged F23 parent bytes, or an explicit replacement/exclusion. Do not infer the selected blob from row order. For excluded, deleted, or replaced paths, record the path, source identity, candidate-tree result, reason, and governing acceptance/ruling; absent evidence is `NOT_OBSERVED`.

## 4. Check acceptance closure and applicable verification

Verify each cited acceptance object exists locally with `git cat-file -e <acceptance-commit>^{commit}` and inspect the named receipt blob from that commit, when its exact path is known. Match accepted implementation commit, acceptance successor, exact changed path/blob set, criteria disposition, and any later superseding acceptance. For A11-C3, the signed acceptance commit is `a0e2f5c68f0a7e7a56eef5d6ea6f46f34e725f9b` and explicitly reports independent review PASS and AC-01–AC-07 PASS. E12-C2 is component-verified under RUL-222; its receipt path is currently `NOT_OBSERVED` in this candidate and must be recovered from the frozen E12 evidence chain if receipt-byte inspection is required. A component disposition does not imply F23 acceptance.

Use existing run receipts only to assess whether each verification applies to the exact composed candidate and exact changed/test blobs. Keep test outcomes, import provenance, app/runtime operation, review, and acceptance as distinct claims. This read-only procedure does not rerun tests or independently establish historical test execution.

## 5. Prove documentation-only successor scope

After freezing the documentation successor, run:

```sh
git diff --name-status 50589cf5bd56f240ad3303724a958ee94f9c6858 <successor>
git diff --check 50589cf5bd56f240ad3303724a958ee94f9c6858 <successor>
```

Expected changed files are only:

- `docs/agent-runs/2026-12-17-vip-fin-26/F23/COMPOSITION-MANIFEST.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/F23/SIX_CYCLE_REFINEMENT.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/F23/REVIEW-PROCEDURE.md`

Any other path, especially product, test, runtime, or build content, blocks review. Record candidate and successor tree identities plus the full path comparison in the review receipt. Do not label this deterministic documentation/provenance review as behavioral verification or F23 acceptance.
