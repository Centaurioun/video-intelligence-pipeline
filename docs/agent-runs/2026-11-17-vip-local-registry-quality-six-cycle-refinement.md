# Six-Cycle Refinement — VIP Registry + Code Health Dual-Lane Programme

**Status:** DESIGN CHALLENGE RECORD / NOT SIX EMPIRICAL RUNS. Evidence grounded in verified main `c40a9336b86b70330fcda317155daa8f6b94dc4a`, CodeScene historical portfolio PR #283 and controller implementation PR #295, plus current Owner direction. Do not confuse previous CodeScene full-scan scores with fresh main measurements.

## Cycle 1 — Storage model and Codex usability

**First proposal:** keep every Codex instance/worktree in a single Git-ignored JSON or CSV file.
**Challenge:** multiple agent processes can lose updates; foreign IDs, lifecycle and history require joins; the Owner does not need to edit files manually.
**Refinement:** one standard-library SQLite database in the canonical admin repo's Git metadata; H0 distributes its exact path to all workers. Atomic event capture, uniqueness, relational IDs, WAL, deterministic schema migrations. No server or UI.
**Failure probe:** two independent workers writing to one DB cannot overwrite the same event or invent a native thread ID.

## Cycle 2 — Lifecycle identity and manual removal

**First proposal:** archive and delete every finished Codex worktree as soon as the chat disappears.
**Challenge:** archive does not prove process shutdown, worktree cleanliness, remote durability or branch deletion. The pilot left four worktrees preserved and did not establish automated host cleanup.
**Refinement:** record separate thread lifecycle, archive observation, worktree presence, task result and branch history. New worktrees register before creation, then resolve exact native ID + absolute Git path. Never auto-remove; the Owner may request one bounded bulk removal of demonstrably eligible new disposable worktrees, preserving all unknown/historical states.
**Failure probe:** archived thread with dirty worktree stays preserved; manually requested safe removal never deletes an unrelated branch or unique untracked file.

## Cycle 3 — Quality data and multi-consumer visibility

**First proposal:** store all CodeScene score histories in another local SQLite database.
**Challenge:** ChatGPT and remote reviewers cannot read the owner's local DB; binary SQLite diffs are poor review artifacts. Conversely storing private worktree paths on GitHub leaks local information.
**Refinement:** local SQLite **only** for local machine/thread/worktree management; immutable CodeScene JSON snapshots and a single-writer backlog **on GitHub**. Import exact historical 8440649 and PR #295 delta as separate analysis types.
**Failure probe:** scanner cannot silently compare PR delta with full main scan or publish absolute Mac paths.

## Cycle 4 — Correct quality priority and performance

**First proposal:** automatically refactor every source file scoring below 7, starting with the lowest score.
**Challenge:** complexity is not proportional to runtime seconds, code health is not defect count, and very low score may belong to an inactive subsystem. Aggressive refactors can break source-native PTS, fail-closed guards or canonical receipt bytes.
**Refinement:** score bands are triage candidates only; combine impact, churn, active ownership, known bugs, tests and benchmark evidence. Require TDD, equivalence and independent review. A performance claim requires profiling, not CodeScene score.
**Failure probe:** low-score but unowned/historical file remains queued; active high-impact file with moderate score can rank ahead.

## Cycle 5 — Parallel controllers and ownership

**First proposal:** two completely autonomous H0s plus a third permanent scanner controller.
**Challenge:** duplicate authorities and lease writers create stale-base/conflicting source edits and empty waiting threads. Third controller increases worktree/token consumption without increasing accepted product milestones.
**Refinement:** one logical H0 with **Product Delivery** and **Code Quality** H1 leads (only when sustained independent work exists). Both use one global scheduler, leases, independent branch ownership, and one non-main integration path. Scanner/reviewer workers are ephemeral.
**Failure probe:** both request the same source path; only one writer is admitted while independent read-only inspection continues.

## Cycle 6 — Product completion and freeze successor

**First proposal:** treat the owner's alpha-complete belief as certified acceptance, remove all historical freeze/decision records, and unleash quality changes everywhere.
**Challenge:** canonical main and the exact A01–A06 receipt do not establish that alpha is accepted; owner scheduling choice and experimental/Gate evidence are distinct. Deleting the freeze erases decision history.
**Refinement:** add an explicit prospective owner scheduling successor: permit quality discovery and permissible remaining-project work in parallel, preserve historic freeze, require actual acceptance proof for any alpha claim, and keep restricted media/model/production/Gate/main authority separate. Execute one continuous Codex Goal with GitHub publication; do not build another orchestration platform.
**Failure probe:** alpha state stays PARTIAL/NOT_OBSERVED on unverified SHA while permitted read-only quality inventory and independent routine tasks proceed.

## Converged design and deferred alternatives

**Preferred:** central private SQLite + immutable public JSON quality snapshots + two H1 leads under one H0 + Owner-triggered bulk cleanup only. **Rejected:** CSV per worker, Git-tracked SQLite, automatic cache deletion, blanket low-score remediation, three independent root schedulers. **Deferred:** unattended scheduler daemon, automated historical branch retirement, CodeScene browser scraping when official read-only exports suffice. Reconsider only after measured need, not convenience.

**Evidence gaps at this document SHA:** actual Mac registry placement and worker native ID API, cross-clone sharing, real CodeScene scanner/export availability, real host bulk cleanup after explicit Owner request, product alpha acceptance. These remain NOT_OBSERVED until implemented/verified.
