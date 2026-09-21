# Portable verification

## Exact target

Required repository target:
`BASE_MAIN=12e3b199591511f46c9e885008ad69237f462fb7`.

The portable-execution contract requires an exact commit snapshot materialized into the ChatGPT sandbox
before repository tests may be reported as executed.

## Sandbox identity

Observed in this run:

```text
OS/kernel: Linux localhost 6.18.44 #1 SMP Sat Sep 12 15:35:21 UTC 2026
architecture: x86_64
Python: 3.13.5
Git: 2.47.3
```

## Acquisition attempts

1. GitHub connector access successfully resolved exact repository refs/files.
2. Direct sandbox Git acquisition was attempted with:
   `git ls-remote https://github.com/Centaurioun/video-intelligence-pipeline.git HEAD`
   and failed:
   `Could not resolve host: github.com`.
3. An exact-SHA GitHub archive download was attempted. The container download facility required a
   separately viewable URL; the archive URL could not be fetched by the web layer, so no archive was
   materialized.
4. No partial manually reconstructed file set was relabeled as an exact repository snapshot.

Therefore:

`EXACT_BASE_MAIN_SNAPSHOT_MATERIALIZED = NO`

`BASE_MAIN_REPOSITORY_TEST_EXECUTION = NOT_OBSERVED`

No pytest/schema/verifier PASS is claimed by this lane.

## Safe synthetic checks actually executed

These checks validate tool semantics behind known plan defects. They are **not** repository-suite tests.

### S-1 — Git `mktree` nested-path semantics

In a throwaway local Git repository:

```text
plain path -> git mktree exit 0
nested/dir/deep.txt -> exit 128
fatal: path nested/dir/deep.txt contains slash
```

Observed plain tree:
`a924662ee3f39155893aade97972535a37bae523`.

This independently confirms the tool-semantic premise of plan blocker PB-1: the frozen plan's
`create_tree` cannot send full nested paths directly to a single `git mktree` invocation.

### S-2 — Git object-id vs content-SHA256 domains

For identical content `x` in the same throwaway repository:

```text
git blob object id = c1b0730e0133447badcfd47fd144e254807b06e1
sha256(content)    = 2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881
```

The frozen plan text separately shows `_preimage_exists(..., digest)` comparing a recorded content
digest to Git blob ids. S-2 confirms these are distinct identity domains on the observed Git runtime,
supporting PB-5's hash-domain diagnosis. It does not execute the frozen plan module itself.

## Static repository checks

Fresh GitHub evidence additionally established:

- current `main` remained exactly `12e3b199591511f46c9e885008ad69237f462fb7`;
- controller remained `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`;
- the owned branch remained at `12e3b199591511f46c9e885008ad69237f462fb7` before this package commit;
- evidence-DAG spec/plan/ruling/closeout paths exist on the controller lineage but return 404 at
  `BASE_MAIN`;
- the eight controller commits after the final Gate-0 plan reconciliation modify only generic
  handoff/orchestration files and do not remediate the frozen Gate-0 plan.

## Result

`PORTABLE_EXECUTION = EXACT_REPOSITORY_EXECUTION_NOT_OBSERVED; SYNTHETIC_GIT_SEMANTICS_CONFIRMED`.

This wording is deliberate: unavailable exact execution is not converted into PASS.
