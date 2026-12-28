# VIP Teamwork recovery from #677 and #678

11 taslak PR yayımlandı. Birleştirme kararı bekliyor. Gate 0 özeti korundu. Canlı kullanıcı arayüzü, gerçek arşiv ve bağımsız ikinci inceleme doğrulanmadı. CodeScene ve GitHub kontrolleri tamamlanmadan toplu birleştirme önerilmiyor.

## Candidate review

Base d80949e19277580417ff2f52105d217fe2743fc7. Recovered four local commit series and six work in progress directories in isolated copies. Added generation lock checks. The pilot configuration work was completed in the original module. Review the exact heads below. No merge or closure performed.

Review #679 before #674 because their stable read implementations overlap. Keep the opening stat, ctime, link checks, final pathname identity and byte limits. Review #680 desktop cancellation and settings separately with a native smoke test. #681 exercises existing video grouping and preserves moment ranking. #689 limits relative path disclosure and needs comparison with the historical #612. Check #683 before #682 for generation provenance. Keep #684 independent from #687. Review #685, #686 and #688 separately after the correctness patches. Roll back via individual PR reverts in reverse dependency order and check persisted index compatibility before deployment.

## Local evidence

- Combined product tree from the listed changes after removing frozen Gate 0 changes. Python with src, experiments, project and scripts on PYTHONPATH, generated timing fixtures, pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration tests/vip_fvs/unit yielded 3616 passed and 2 skipped. The final #684 CLI test relocation was outside that suite. The first run had three frozen-tree failures.
- Combined pytest experiments/persistent_local_index/tests yielded 483 passes. Four new lock cases failed on base and passed after repair.
- #684 pytest tests/gate2 yielded 868 passes with the tracked H3-F03 measurement files restored locally from HEAD and experiments on PYTHONPATH. Earlier CI exposed a historical test count dependency. The CLI case was moved to test_cli.py. Gate 0 probe timeouts remain deferred.
- #680 xcrun swift test --package-path apps/macos/VIPDesktop with isolated scratch yielded 511 passes and 11 skips. #687 focused verifier suite yielded 67 passes. Its new assertion distinguishes a redundant identity diagnostic from valid carrier diagnostics.
- Local cs check scores for source_adapter went from 2.20 to 7.55, bridge 1.38 to 2.23, Gate 2 verify 4.07 to 6.82 and pilot transport 1.13 to 1.16. Multiple hosted CodeScene checks remain red, including test cohesion findings on #679, #681, #682, #685 and #686. Review live checks before adoption. Local verification was run by the recovering agent. Independent certification and live media behavior are NOT_OBSERVED.

## PR hygiene

Git merge-base --is-ancestor confirmed the following 30 open heads in main. Check downstream references before closing. No conclusion about the other historical branches follows from this check.

#664 #663 #662 #661 #659 #658 #657 #656 #653 #652 #650 #648 #642 #640 #633 #631 #625 #624 #623 #601 #600 #598 #597 #596 #595 #594 #593 #592 #591 #573

## Recovered heads

- https://github.com/Centaurioun/video-intelligence-pipeline/pull/679 853c39dff02cda2378132d9f7ac33c5b30b8e25c
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/680 014fc7edbd6f7fc455c4d6fd62b78e15409da435
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/681 46bb265e196622c64a4bbb7b7d9a5da808f8ed54
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/682 c27518e57e21407e1484d1bfb77dfd1828400b68
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/683 8007cae3a9040697390eeb6862180f57a3ab7eac
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/684 5d1afb8aa5680bcea574f9a1bd0be6d50dd5bb44
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/685 a5b7ec982461a28d7f065f99b9f37db09d357f20
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/686 6e7870c1f8ab765e51bf7eb1ca63ed63d13d67cc
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/687 8b17d4e933d8e72c2102d016ecf07471d1a1ed1c
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/688 6b4e8b6d168e6b4d280efc3588bd79730e0bcd41
- https://github.com/Centaurioun/video-intelligence-pipeline/pull/689 1e734558cc08fc9a834066af6fa233a4eaa127d2
