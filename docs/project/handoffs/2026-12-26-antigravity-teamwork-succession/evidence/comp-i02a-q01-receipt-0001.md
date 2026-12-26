# COMP-I02A Q01 registry characterization receipt

**Rulings:** VIP-COMPLETION-RUL-013, refined by VIP-COMPLETION-RUL-014  
**Disposition:** `IMPORT_COLLECTION_ERROR`; one authorized attempt consumed; no retry  
**Independent receipt review:** pending

## Frozen candidate and inputs

- Candidate commit: `e1f41b043b684b537605b9bd81bc954fb0f5770e`
- Candidate tree: `127ee1de38380e1df00bdf8be6facebf020bf49f`
- Parent: `3eed6239a395006409554325b6b256a6f59b1c26`
- Registry blob: `21f5bae94ffae50d86feb301cfdae0154309246c`
- Test blob: `cf1b474e1d42e6e9ba034dd4252494c8389415d4`
- Worktree: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a`
- Status after run: clean; HEAD/tree and both blobs unchanged.

## Import-time preflight after RUL-014

The normal import resolves the tested registry under the candidate `src` tree, then executes `vip_fvs/__init__.py`, which imports `coordinator`. The transitive project import declarations include `local_semantic`, `retrieval_adapter`, `semantic_index`, corpus/authorization helpers and NumPy. Existing NumPy 2.5.5 and pytest 8.3.3 are from the primary checkout venv's site-packages. The only `.pth` file observed is `distutils-precedence.pth`; no `sitecustomize.py` or `usercustomize.py` was found. Root `conftest.py` only registers its FFmpeg skip guard when `VIP_REQUIRE_FFMPEG` is truthy; the test-local conftest defines a fixture and does not alter import paths.

Static AST/source inspection of the project import chain found module-level constants, regex construction, class/function definitions and dataclass/protocol decorators. Process launch, file access/write, model/runtime invocation and other operational behavior occur inside function/method bodies; those bodies were not called during static inspection. `coordinator.py` imports `subprocess`, but the import itself does not launch a process. No package initializer edit, `sys.modules` substitution or direct-file import bypass was used.

The focused command's exact minimal `PYTHONPATH` did not include the repository's `experiments` directory. Read-only `find_spec("persistent_local_index")` under that exact minimal environment returned `None`. The source package is in `experiments/persistent_local_index`, but no installed distribution or current venv package was found. This predicts the collection failure that occurred. The authorized command was retained unchanged; no path was added and no dependency was installed.

## Execution

One command was run, on the frozen candidate, using the exact RUL-013 selector and timeout shape. It invoked only `tests/vip_fvs/unit/test_personal_library_registry.py`, with `PYTHONPATH=$WT/src`, Python 3.13.18, pytest 8.3.3, plugin autoload disabled, bytecode/cache disabled, 60-second CPU limit and GNU timeout 115 seconds plus 5-second kill escalation.

Observed pytest result:

```text
ERROR collecting tests/vip_fvs/unit/test_personal_library_registry.py
...
src/vip_fvs/__init__.py:9: in <module>
    from .coordinator import CoordinatorNotConfigured, run_vertical_slice
...
src/vip_fvs/semantic_index.py:9: in <module>
    from persistent_local_index import indexer, model_space, search
E   ModuleNotFoundError: No module named 'persistent_local_index'
=========================== short test summary info ============================
ERROR tests/vip_fvs/unit/test_personal_library_registry.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 1.39s
```

- Attempt count: `1/1`
- Collected: `0`
- Passed: `0`
- Failed test cases: `0`
- Collection errors: `1`
- Skipped: `0`
- Pytest exit: `1`
- Elapsed: `1.39s` (pytest-reported; wrapper total was about 2.1s)
- Scratch: the campaign basetemp was absent after collection failed before fixture use; no generated test databases were observed.
- No test body ran. No network/provider/model/media operation was instrumented or observed; uninstrumented activity is `NOT_OBSERVED`.

The outer zsh command used a post-execution variable named `status`, reserved by zsh; after pytest had already emitted its exit-1 collection result, zsh printed `read-only variable: status`. This wrapper bookkeeping error did not cause or alter the pytest collection failure. The authoritative test outcome is the pytest error above. The attempt remains consumed.

## Limits and next disposition

This is not a registry behavioral PASS or a registry assertion failure. It is a main-derived import/dependency integration failure in the exact authorized environment. No tests may be rerun under Q01. Candidate remains immutable and unintegrated. An independent reviewer should check the exact candidate, command/result evidence, attempt count, scratch and source status. Any further qualification requires a new explicit Architect decision and a newly specified dependency path or package-level correction; none is inferred here.

## Exact command and preserved output

Exact execution command used (the trailing wrapper bookkeeping afterward was not part of pytest):

```zsh
WT=/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
SCRATCH=/Users/yusuf/.codex/vip-autonomous-product-completion-01/q01-run-0001
cd "$WT" || exit 1
/bin/zsh -c '
  ulimit -t 60 || exit 1
  exec /opt/homebrew/bin/timeout \
    --signal=TERM \
    --kill-after=5s \
    115s \
    /usr/bin/env -i \
      PATH=/opt/homebrew/bin:/usr/bin:/bin \
      PYTHONDONTWRITEBYTECODE=1 \
      PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      PYTHONNOUSERSITE=1 \
      PYTHONPATH="$1/src" \
      "$2" -m pytest \
        -q \
        -p no:cacheprovider \
        --basetemp="$3" \
        "$1/tests/vip_fvs/unit/test_personal_library_registry.py"
' q01 "$WT" "$PY" "$SCRATCH"
status=$?
printf 'Q01_EXIT_CODE=%s\n' "$status"
exit "$status"
```

The command transcript is preserved at `q01-run-0001.stdout.txt`. The final three shell lines are the post-command exit capture; zsh's reserved readonly `status` variable caused the reported wrapper diagnostic. Pytest itself emitted its standard collection error and exit code 1 before that diagnostic. This capture issue does not justify another attempt.

**Timeout correction provenance:** RUL-012's earlier draft used Perl `alarm` and is superseded. RUL-013 explicitly replaced it with the GNU timeout wrapper above (`115s`, TERM, `--kill-after=5s`); that is the command actually invoked. `q01-run-0001.stdout.txt` was preserved after the first reviewer pass and contains the observed pytest error plus the zsh post-command diagnostic. The raw test output was present in the original tool result at execution time; this file now provides durable textual evidence.
