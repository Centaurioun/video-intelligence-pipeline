# F23 path-level composition manifest

- Status: `PROJECTED`; exact accepted blobs projected and verified in the F23 worktree. This manifest was established before product source writes; import-closure supplements record newly demonstrated compatibility dependencies.
- F23 parent: `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`
- D22 product source candidate: `7e3d59fd001966842cc12d5ada2afc0a391c0235` (tree `9cf5efcb0ab6bfcc12112a317564c0f1988e9adc`).
- Composition rulings: VIP-RUL-225 and VIP-RUL-226.
- Method: copy selected exact accepted blobs from Git objects; do not read predecessor worktree files.
- Each `PROJECT` blob is pinned by source commit and Git blob ID. `BASE_REUSE` records an identical blob already present at F23 parent.

## Candidate and acceptance evidence

| Component | Source commit | Acceptance evidence |
|---|---|---|
| A12 | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38 (A12 receipt in D22 tree)` |
| A21 | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `0746f00887bace676626c219fad8a5f1c4693253` |
| B21 | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `5e31465ab6ac31ac4267184995576eeaf597c203` |
| B22 | `964c681df6b6dfe50321e45bbfb9eba710bf7bff` | `0d293431251610f8ceaab1f0b1ddb2c4459c4aa3` |
| D13 | `3eddeba261d3e34fbd73f7ff55d417c5db714778` | `D13 accepted candidate 3eddeba261d3e34fbd73f7ff55d417c5db714778` |
| D21 | `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` | `bd08fb060c6b69bfb5c55868665fd51f334a0f19` |
| D22 | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d6cb73d2c1e836b358b3e78ed0c980fc65fa5fc3` |
| C21 | `c370967e87dd732e24b267807e18c2bfe98f090a` | `5173dd1d574561f1bebf0a566ff049a763b1fa46` |
| C21-C1 | `18d491711fba02302275a86172e28134a8d06eb1` | `5173dd1d574561f1bebf0a566ff049a763b1fa46` (`docs/agent-runs/2026-12-17-vip-fin-26/C21-C1/ACCEPTANCE.md`; exact receipt at same directory `RECEIPT.md`) |
| E12-C2 | `3213050daeef45defc88079d99455b74bfd07e8e` | `0d7f19c0bb899ee4a38ee8d11277b425bf3208e7` |
| F21-C1 implementation candidate | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | F21-C1 acceptance receipt successor `65cf7fbd1e521459da9004a8d4d728847d1521a1` |

## Path-level inventory

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| A11-C3 | `src/vip_fvs/multi_source_index.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `d6011bb7ccbfdb03f45543ced74643fa4d77f125` | PROJECT |
| A11 base reuse | `tests/vip_fvs/integration/test_multi_source_indexing.py` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | `df65e396450139914376e812ab90d262b29b8ced` | BASE_REUSE |
| A12 | `src/vip_fvs/personal_local_library_snapshot.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `2adc12c1a559e4092bd93081fd3009322de8cd3b` | PROJECT |
| A12 | `src/vip_fvs/personal_local_library_session.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `ece17a4e5f0699d5eac98caf5b79507af2202611` | PROJECT |
| A12 | `tests/vip_fvs/integration/test_personal_local_library_snapshot.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `8df4057a2b12aaa65c51f4a5f48deb6c9742a5da` | PROJECT |
| A12 | `tests/vip_fvs/unit/test_personal_local_library_snapshot.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `e3e9f0d9acb9af24a3f294f9508b7ce1d09239fe` | PROJECT |
| A12 | `tests/vip_fvs/unit/test_personal_local_library_session.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `c1ec78303350ae4ac7034911435450e7f2279609` | PROJECT |
| A12 | `tests/vip_fvs/unit/test_personal_local_library_artifacts.py` | `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` | `5284159e93b99e6cbc385b9db3cab9f3d5337edc` | PROJECT |
| A21 | `src/vip_fvs/cli_personal_local_library.py` | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `8aa7a8cf050a27bf253ed60349f0d9eac5f25c8c` | PROJECT |
| A21 | `src/vip_fvs/personal_local_video.py` | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `5b4926d4029ead7daffd0b14412ca916a750efec` | PROJECT |
| A21 | `tests/vip_fvs/integration/test_multi_source_operator.py` | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `89c548d7329361c58105349617362dd7d0468226` | BASE_REUSE |
| A21 | `tests/vip_fvs/integration/test_personal_local_library_cli.py` | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `62bb475370aabdfeafff0664056781c00090f0d1` | PROJECT |
| A21 | `tests/vip_fvs/unit/test_personal_local_video.py` | `92782d8d1d4ca57a4aedb106da282d59c8c54a44` | `d4509a31b170f402b2bbf95ead643aba23d2b57c` | PROJECT |
| B21 | `src/vip_fvs/terminology_catalog.py` | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `3808ba8018b8fde2a12a8e063faf0c0a3c18bc86` | PROJECT |
| B21 | `src/vip_fvs/multi_query.py` | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `01f30d958d77cb845fcd5dadd7638f529fc5510a` | PROJECT |
| B21 | `src/vip_fvs/data/ballet_terminology_v1.json` | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `d40583384b61d06a5fb4595046b2c5c85ca16c68` | PROJECT |
| B21 | `tests/vip_fvs/unit/test_query_terminology.py` | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `c444340f91afe388532c46bf55416d5ad477eecc` | PROJECT |
| B21 | `tests/vip_fvs/unit/test_search_intelligence_surfaces.py` | `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2` | `6eba3e37b630d69af92880a95bbc094fc394fa97` | PROJECT |
| B22 | `src/vip_fvs/personal_local_library_search.py` | `964c681df6b6dfe50321e45bbfb9eba710bf7bff` | `e8ffb6dfc0de8ce4ba103fddd2b0c55428622587` | PROJECT |
| B22 | `src/vip_fvs/video_retrieval.py` | `964c681df6b6dfe50321e45bbfb9eba710bf7bff` | `34e7f69379e1410e67468d972df1c5225b7e5a89` | PROJECT |
| B22 | `tests/vip_fvs/integration/test_personal_local_library_search.py` | `964c681df6b6dfe50321e45bbfb9eba710bf7bff` | `085deced0172a5353d005ef9c22146e1aaa14b08` | PROJECT |
| B22 | `tests/vip_fvs/unit/test_personal_local_library_search.py` | `964c681df6b6dfe50321e45bbfb9eba710bf7bff` | `aefe05427a0627e2e796a9cc80117397300972ac` | PROJECT |
| D11-D12 | `src/vip_fvs/media_catalog_projection.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `8da0c779825517157e79fee6bb095c1e673509cb` | PROJECT |
| D11-D12 | `src/vip_fvs/preview_cache.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `81386e8e0567b0311c5708b5edf0e924ce537d95` | PROJECT |
| D11-D12 | `apps/macos/VIPDesktop/Sources/LibraryPageState.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `09bb9ec70d0c38ad761caf46a9ffcf74da5ac19e` | PROJECT |
| D11-D12 | `apps/macos/VIPDesktop/Sources/MediaImageCache.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d7b75c3905d61632c93d251ae392d4ea3e3dca09` | PROJECT |
| D11-D12 | `tests/vip_fvs/unit/test_media_catalog_projection.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `4e433af46c6cb98ac24ce01bd798e472cc92a195` | PROJECT |
| D11-D12 | `tests/vip_fvs/unit/test_preview_cache.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `7108b2dd874e156edae1b4ae4a27c2030c708b18` | PROJECT |
| D11-D12 | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/LibraryPageStateTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `e2d9e3ffca530fdb78b04a105e2bc024b9062bda` | PROJECT |
| D11-D12 | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaImageCacheTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `66de270d8351675f34133eb78b1fd303634871ba` | PROJECT |
| D13 | `src/vip_fvs/collections.py` | `3eddeba261d3e34fbd73f7ff55d417c5db714778` | `976eb66b9c7bb4419ba869356236a21b6e36b895` | PROJECT |
| D13 | `src/vip_fvs/source_playback_policy.py` | `3eddeba261d3e34fbd73f7ff55d417c5db714778` | `5906110cd9bab5cdaca101cbe2c7453c3adda488` | PROJECT |
| D13 | `tests/vip_fvs/unit/test_media_window_collections.py` | `3eddeba261d3e34fbd73f7ff55d417c5db714778` | `cc9f39b26af74aa056089ac3c02bf25eb52d577d` | PROJECT |
| D13 | `tests/vip_fvs/unit/test_source_playback_policy.py` | `3eddeba261d3e34fbd73f7ff55d417c5db714778` | `ed077593ed44663f3e8c69a87c7e2caa7ef80a46` | PROJECT |
| D21 | `src/vip_fvs/bridge.py` | `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` | `413616ea243d6a2ae7d8939a95e4975637dccc6c` | PROJECT |
| D21 | `src/vip_fvs/desktop_workspace.py` | `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` | `b04990f83223e7f160c577737cb0df96cb8f520d` | PROJECT |
| D21 | `tests/vip_fvs/integration/test_media_daily_use_bridge.py` | `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` | `18784540b4c10c1b02fabaca2865664a9159ec25` | PROJECT |
| D21 | `tests/vip_fvs/integration/test_personal_local_bridge.py` | `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` | `a89471c5ce8dac6f0614fe7ba4ed9def1c2506e8` | PROJECT |
| C21 | `src/vip_fvs/retrieval_study_adapter.py` | `c370967e87dd732e24b267807e18c2bfe98f090a` | `b6dfafcfaf6d69202641f75048736d91c9d9f7bd` | PROJECT |
| C21 | `src/vip_fvs/retrieval_study_run.py` | `c370967e87dd732e24b267807e18c2bfe98f090a` | `cf53fc91ec6f5269f8dd458135efbc0b94b6c0a4` | PROJECT |
| C21 | `tests/vip_fvs/unit/test_retrieval_study_adapter.py` | `c370967e87dd732e24b267807e18c2bfe98f090a` | `d4ed23ca403db0c8cb28c3264da6f9ad0bd362f9` | PROJECT |
| C21-C1 | `tests/vip_fvs/integration/test_c21_personal_local_retrieval_to_study.py` | `18d491711fba02302275a86172e28134a8d06eb1` | `847b866094aef20d1265d9f1cf5082e8404f8b17` | PROJECT |
| C21 | `tests/vip_fvs/unit/test_retrieval_study_run.py` | `c370967e87dd732e24b267807e18c2bfe98f090a` | `967b5ae34d39985d5894ec502471e5d946cbeb55` | PROJECT |
| C21 | `tests/vip_fvs/integration/test_c21_personal_local_retrieval_to_study.py` | `18d491711fba02302275a86172e28134a8d06eb1` | `847b866094aef20d1265d9f1cf5082e8404f8b17` | `PROJECT` |
| E12-C2 | `src/vip_fvs/discovery_service.py` | `3213050daeef45defc88079d99455b74bfd07e8e` | `0046fb0adc67681b87463a35e8063310a3c6c87e` | PROJECT |
| E12-C2 | `src/vip_fvs/source_adapter.py` | `3213050daeef45defc88079d99455b74bfd07e8e` | `082a4d1fd5fa6a884a4e30a53a552605cc8b3304` | PROJECT |
| E12-C2 | `tests/vip_fvs/integration/test_mcp_shared_parity.py` | `3213050daeef45defc88079d99455b74bfd07e8e` | `897efb895db5bccac0a5c586452a2a4ed37df9f9` | PROJECT |
| F21-C1 | `tests/vip_fvs/integration/test_multi_source_recovery.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `83d04af2c1eb5cef3f03d589bc4a4697f553a84c` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Package.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `bc2076e68579bf68557b33be8335c7fc9d132953` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Resources/Info.plist` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2e0cf3e20dcfcdd5b8932c225d612d3ac7f7c41f` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/AdaptiveWorkspaceViews.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `35e46f4a3d400f173c2f70ffede344d63cc08f2c` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/BridgeContracts.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `b8f952638c363e638f795f89aed3c4cf7f1f20da` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `48c65161febd7f1538903a1980d6a94fe010167b` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/BridgeTransport.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `ab4b5758c0731c7e2f1415cdd15b81bcb2d53fcf` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/DiscoveryQueryPresentation.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `00be1cec6eb2d5238faf72ee92250f0c791c9a87` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/LibraryPageState.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `09bb9ec70d0c38ad761caf46a9ffcf74da5ac19e` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `173c05bcb85c735406e0733ef63950dcf928ab7a` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/MediaImageCache.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d7b75c3905d61632c93d251ae392d4ea3e3dca09` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/MediaPresentationContracts.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d11f209a66d4840954a1e08643076ed14ffd279b` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/MediaPresentationState.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `126ef8d4e580f215fecfce95343f25414a2b6fe8` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/MediaPresentationViews.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d1e0a21d03f61dadbb11c93710478f02d371707a` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `e632064ee362c23ce0b8cc2d46cc71d49eac9608` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `ae5cb007bd2bda16db1f5d071b726eacaac98b31` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/ResearchFocusPresentation.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `b36ad9a34f6d4824fdb016692d20f8c851ad46a3` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/SharedRetrievalViews.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `dddb44bfcf22b35ad31545105a0447546d50c50f` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `9116d32293738b97cbb9113c1a68f824838a7a86` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Sources/WorkspacePresentation.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `396aacc74043cd38c75b3a714bb38ad35530608d` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `6960a0232d1a3e0b1c0778524e7a20072965340d` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `66e895412346e532be78e1d285e112af54504d63` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeRecoveryTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `a696b9f20f4487d98a15ec6a1a0c064533352dbf` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/DiscoveryQueryPresentationTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d8eef7e95d431245bf58693c5f80e8925524ebbc` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/LibraryPageStateTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `e2d9e3ffca530fdb78b04a105e2bc024b9062bda` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaBridgeContractTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `45a6126307d43ae66c09dd33d0beff353b9b53b5` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaImageCacheTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `66de270d8351675f34133eb78b1fd303634871ba` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaPresentationContractsTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `288c077df689839dd2b1e57954930cb648e7ab62` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaPresentationStateTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `dcaa7fdc9fb5b76e6a8b10d1851c77fb590f4fdc` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `46f91124fcf5c5963993fd2b3dd1e60becd2137f` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `ab29006d2640960ca6b5710387fb3cfe65137a19` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/ResearchFocusPresentationTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `1d0b9775f9cf0d961ca5ba9fa83ccc46e136dfb0` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/SharedRetrievalTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2ccbddd939e5fa6e830e936920ae67f7ad97403b` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/WorkspacePresentationTests.swift` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `fdaa39d645d7c3acf4bcc1a0c171de8482b09f5c` | PROJECT |
| D22 complete Swift target/build | `apps/macos/VIPDesktop/build_app.sh` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `78423a3b55bca1c2338adf5ef707cf8df9aa55f4` | PROJECT |

## Complete accepted component deltas

| Component | Correct baseline → candidate | Required delta paths |
|---|---|---|
| C21-C1 | `c370967e → 18d49171` | `tests/vip_fvs/integration/test_c21_personal_local_retrieval_to_study.py` |
| E12-C2 | `6d56b432 → 3213050d` | `src/vip_fvs/discovery_service.py`, `src/vip_fvs/source_adapter.py`, `tests/vip_fvs/integration/test_mcp_shared_parity.py` |
| F21-C1 | `e5587832 → 7ffc43d0` | `tests/vip_fvs/integration/test_multi_source_recovery.py` |

## Transitive Python module import closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| Python import closure | `src/vip_fvs/activation_catalog.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `aa7d627903b0ab50371a4f6cd1156dd211097c69` | PROJECT |
| Python import closure | `src/vip_fvs/attestation_trust.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `da44c4f48e0e54fa0c79c58e112c54c4bb93cd6b` | PROJECT |
| Python import closure | `src/vip_fvs/eg2_candidate_identity.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2973b292bdecf9b9ef444c873753d83366c6f4bd` | PROJECT |
| Python import closure | `src/vip_fvs/eg2_model_loader.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `3408dccc81acdfb4f42f43ed9ec1cc5716653c26` | PROJECT |
| Python import closure | `src/vip_fvs/eg2_qualification.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `a2bcb8dc443da1c505c9bcbb449b2611bc321563` | PROJECT |
| Python import closure | `src/vip_fvs/eg2_runtime.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `7cedc34cd443bfe4cdcb05503aaaf11faf7ee43a` | PROJECT |
| Python import closure | `src/vip_fvs/hybrid_product_serving.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `f26acc94cc960a6bcbd68fea51a30abc051f91ab` | PROJECT |
| Python import closure | `src/vip_fvs/hybrid_retrieval.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `3f2d86c29ef8984fde20a0aa860511d9dd807eec` | PROJECT |
| Python import closure | `src/vip_fvs/lexical_sidecar.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `67361538eda32eca2e52efe40683840855db66c0` | PROJECT |
| Python import closure | `src/vip_fvs/local_v2_authority.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `43789142fbfd724cfee23d2a97e6a89c5ca1c145` | PROJECT |
| Python import closure | `src/vip_fvs/local_v2_session.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `cebfbdf173c2da4371c9a6b111a1949ead237fa2` | PROJECT |
| Python import closure | `src/vip_fvs/mcp_tools.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `201e2cb69241ee03d137ab68204b31831c37d548` | PROJECT |
| Python import closure | `src/vip_fvs/media_derivatives.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `ecec2ea93c6ba770b90d43f4eb538371593200e6` | PROJECT |
| Python import closure | `src/vip_fvs/media_presentation.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2b67ace8aade6f226a8533f5a3798d6b314962b9` | PROJECT |
| Python import closure | `src/vip_fvs/media_presentation_contracts.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `fd55cb1a7eac1733b4d4870f5204e00d72e326ce` | PROJECT |
| Python import closure | `src/vip_fvs/ordinary_v2_admission.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `0aec1f0ff2af633bc238f231ddf7f550d6e14bf6` | PROJECT |
| Python import closure | `src/vip_fvs/ordinary_v2_build.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `714ce6f9a5477cbd0092ebe7a8eeb19a06f4f659` | PROJECT |
| Python import closure | `src/vip_fvs/ordinary_v2_build_authority.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `bc64731b0d7823f065030877a719a589f7dc8fa0` | PROJECT |
| Python import closure | `src/vip_fvs/ordinary_v2_output_evidence.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2473cbedc8a6d66b0696c5fee55770f4792ddd5c` | PROJECT |
| Python import closure | `src/vip_fvs/personal_local_library_artifacts.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `671a469865b6e45aeac278f58c942ae9d38a9a47` | PROJECT |
| Python import closure | `src/vip_fvs/personal_local_search.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `7b423ed802ceea1a6638e03a54ace1c66acc5c3e` | PROJECT |
| Python import closure | `src/vip_fvs/personal_local_search_session.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `5db27d1bf4721edf48fe647a1c8416707507dedc` | PROJECT |
| Python import closure | `src/vip_fvs/personal_local_search_transport.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `eb479c35b07262ce7495dc1f166a5aabe9f338a6` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_authority.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `33e49e2fec175e98718bfb9c8e889dee0c7b3831` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_execution.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `def37c6ea31ad4b109e4f0da52fd6ffc91472d86` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_index.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `952b15621ab22483b2e1ea4cba30ce855fcc937f` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_operational_status.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `47753340a3aff217b6ffa71246bc09f7bc8fafda` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_output_evidence.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `74f04b6f613d71a5db06c7b900f1a27549019131` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_retrieval.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `a50a8b326fb5083c6f90ef2a5292a5a2d1504751` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_runtime.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `36d0c14e71ade2836bb5f1b41aa72535126e502f` | PROJECT |
| Python import closure | `src/vip_fvs/pilot_trust_config.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `0d68ec5e5db7a970c017601866b0ea2f76076ef7` | PROJECT |
| Python import closure | `src/vip_fvs/point_metadata_snapshot.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `5afe2de03d60a8ce6dacb5123d8bf0c5b1b7d3fc` | PROJECT |
| Python import closure | `src/vip_fvs/preview_catalog.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `fb539890800fabd2dd2ae83fef8b84497c60863f` | PROJECT |
| Python import closure | `src/vip_fvs/public_projection.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `83925a6c28bb54daf44fc1d9028ffbf7f4f6dae3` | PROJECT |
| Python import closure | `src/vip_fvs/reference_admission.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `6b71c0d5d959284350d77ad87dfdd6001823bac8` | PROJECT |
| Python import closure | `src/vip_fvs/representation_admission.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `a26c33e073e8e691c3a6207cd08ed0515fe84a5d` | PROJECT |
| Python import closure | `src/vip_fvs/trusted_discovery_context.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `591b1de42f281120ee42500963ebc1ea13107ceb` | PROJECT |
| Python import closure | `src/vip_fvs/video_reference_session.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `5a9f838379ee1e746bbfbdbe7d3c34eab4791b21` | PROJECT |
| Python import closure | `src/vip_fvs/video_serving.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `9de5f13f7828011d0dad13b6837eb205307d829a` | PROJECT |
| Python import closure | `src/vip_fvs/visual_rag_contracts.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `5eb42b036f2fb14220ed4a27311177ee918e274e` | PROJECT |
| Python import closure | `src/vip_fvs/visual_rag_evidence.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `8a433f0dbbd3c6c377fcb0f81b24b063c2f67533` | PROJECT |

## F21-C1 consumed recovery dependency closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| A11-C3 | `src/vip_fvs/multi_source_lifecycle.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `9b009ab4a3133136e1d4577e328f736945891e37` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/multi_source_recovery.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `ebac6ae9a455cec61374b3bbdb79e139b0705e0b` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/multi_source_retrieval.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `f5c86af72d169922860b3cf64aff0d3596cab1ac` | PROJECT |
| A11-C3 | `src/vip_fvs/real_source_service.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `4d5ca80ee8527f55077d0aac9fc2cbac4547aa28` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/semantic_index.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `3b212c327ab2931fef0209590e656f6ba4660009` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/source_authority/contracts.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `0be949f4833f6fd02e022d6646744f29f82e1e73` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/source_authority/macos.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `516d732c0714a37614ddc5c62ea1c5669c25c56c` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/source_authority/macos_identity.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `39ae6ee4c8f84e685ab589f019ddc5ca3224cb39` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/source_authority/macos_protocol.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `285f16b225b7419ccf79a667088bfd15d7b5191e` | PROJECT |
| F21-C1 consumed recovery dependency | `src/vip_fvs/source_authority/macos_runtime.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `86ebabb3fefd86afbfed82ae530ec1117cb99e3b` | PROJECT |

## F21-C1 consumed persistent-index dependency closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| F21-C1 consumed persistent-index dependency | `experiments/persistent_local_index/generation_provenance.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `8464edaa5185c652b79ebf2d60fd079cef1e7ca6` | PROJECT |
| F21-C1 consumed persistent-index dependency | `experiments/persistent_local_index/search.py` | `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` | `29b7bdeef772952ac974097cad18907763b343ee` | PROJECT |
| F21-C1 consumed persistent-index dependency | `experiments/persistent_local_index/video_persistence.py` | `65cf7fbd1e521459da9004a8d4d728847d1521a1` | `7c23ebbdf1c6afb9a01877291aab586babf64e6e` | PROJECT |

## Reconciliation and exclusion rules

- A11-C3 receipt `A11-C3-RECEIPT.md` records an interim `NEEDS_CHANGES` state pending exact-candidate review and criteria accounting. Later signed acceptance `a0e2f5c68f0a7e7a56eef5d6ea6f46f34e725f9b` accepts exact C3 candidate `5db57b9943684772422ea3cc10d851a8c1b4a93b`; it is its direct child and D22 descends from C3. D22 has byte-identical blobs for all four A11-C3 changed paths. Project those accepted C3 blobs. Keep F21-C1’s distinct `test_multi_source_recovery.py` regression; C3 and F21 deltas do not conflict after exact blob comparison.
- Exclude predecessor receipts, private fixtures, qualification-only artifacts, generated build outputs, unaccepted successors and unrelated history. F23 creates only its own receipt/manifest records.
- Apply complete C21-C1, E12-C2 and F21-C1 deltas from their proper feature baselines.
- Use the accepted F21-C1 candidate’s exact recovery test and source dependency blobs for the changed-revision regression. Exclude unaccepted A11-C3-only blobs. E12-C2 and C21-C1 delta path sets are distinct from the F21 recovery dependency set.
- Static EG2-related repository source/configuration and injected model-free tests are eligible under RUL-226. Protected environment/model assets, actual model construction and inference remain held.

## Transitive closure

- Static Python import closure of selected source seams: parsed without executing code. The closure adds the D22 product sources, fixture dependencies, and the F21-C1 candidate’s exact `persistent_local_index` consumed modules absent or incompatible at F23 parent. Model-free import checks resolved from this worktree. Runtime/config/lock files are repository source only; no model assets or environment roots were accessed.
- Final focused verification in the F23 worktree: 96 passed using the existing Python 3.13.18 A12 environment with pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, jsonschema 4.26.0, torch 2.15.0. Pytest cache and bytecode disabled; basetemp/TMPDIR isolated under the private F23 attempt root.
- Any path without an attributable accepted blob remains isolated as a path-level blocker; unrelated paths continue.

- Direct path rows without source blob in the cited candidate: 0. The previous count was an unexplained bookkeeping artifact and is superseded by the exact accepted-path reconciliation below.
- Exact Git blob validation: superseded by the completed shared Bridge wire fixture closure below; final validation count is recorded after all projection rows.
- Test evidence: `/Users/yusuf/.codex/private/vip-fin-26/F23/pytest-run-11.log`; 96 passed, 0 failed.

## Runtime import compatibility dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 runtime import compatibility | `src/vip_fvs/local_semantic.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `dbab706d8bcf9dd82868108c337894f3a04b0868` | PROJECT |
| D22 runtime import compatibility | `src/vip_fvs/cli.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `e6340ff3b6605faa0116485f3fcf71f80d71ecb3` | PROJECT |
| D22 runtime import compatibility | `src/vip_fvs/query_modality.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `a390dc5a78a034877c31d68e929213a7cf24094c` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `92b74dd9121fc77e36006cd476b8d5d0622d7d98` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_ordinary_v2_build_authority.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `82c19d61068a5324edfa4d3054a8a3a8f96297e3` | PROJECT |

## D22 test import closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 test helper dependency | `tests/vip_fvs/unit/test_video_retrieval.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `243ccb56b61a6efa47c04cf389539d77c92336e2` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_ordinary_v2_build.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `060f282c90b4f44ec10fab664b0780b456f610db` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_eg2_candidate_identity.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `f5944eca4a20d2004aedda27c8f7f272035d9347` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_personal_local_search_session.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `028cddd2b02cb4649e1a09938ab70a015db854b8` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/fixtures/synthetic_corpus_separation.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `d547a5d36698e2f2d7834fffc1ab46c84d24a0ec` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `7fb2712ace654dbfdeee98a9df42965a7369fb6d` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/unit/test_personal_local_search.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `5c716f17558764898b82f8aab20d0374beb638ba` | PROJECT |
| D22 test helper dependency | `tests/vip_fvs/integration/test_personal_local_search.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `43dcfa4cbf49533411fb01993eb07a8b01e13737` | PROJECT |

## D22 synthetic fixture configuration dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 synthetic fixture configuration | `config/runtime/eg2-mps-py313-darwin-arm64-v2.json` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `b5d36d6a6910157ca14361f16f1c1da73adacb12` | PROJECT |

## D22 model-free identity fixture dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 synthetic identity fixture configuration | `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `4eb493e596f95785e533f6d918ff0b0d4595f299` | PROJECT |


## A11-C3 acceptance reconciliation

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| A11-C3 | `src/vip_fvs/multi_source_index.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `d6011bb7ccbfdb03f45543ced74643fa4d77f125` | PROJECT |
| A11-C3 | `src/vip_fvs/multi_source_lifecycle.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `9b009ab4a3133136e1d4577e328f736945891e37` | PROJECT |
| A11-C3 | `src/vip_fvs/real_source_service.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `4d5ca80ee8527f55077d0aac9fc2cbac4547aa28` | PROJECT |
| A11-C3 | `tests/vip_fvs/integration/test_multi_source_lifecycle.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `b155e916bf6cef3cfe74d071ec40822369abf060` | PROJECT |

- Implementation `5db57b9943684772422ea3cc10d851a8c1b4a93b` is a direct parent of signed acceptance commit `a0e2f5c68f0a7e7a56eef5d6ea6f46f34e725f9b`; exact acceptance record states independent exact-candidate review PASS and AC-01–AC-07 PASS. The earlier implementation receipt’s NEEDS_CHANGES text explicitly awaited that review and original criteria accounting.
- D22 is a descendant of the accepted C3 implementation. The four accepted C3 changed files are byte-identical in D22: `src/vip_fvs/multi_source_index.py` (`d6011bb7...`), `src/vip_fvs/multi_source_lifecycle.py` (`9b009ab4...`), `src/vip_fvs/real_source_service.py` (`4d5ca80e...`) and `tests/vip_fvs/integration/test_multi_source_lifecycle.py` (`b155e916...`). F21-C1 changes the separate recovery test; preserve it.
- No separate C3 code delta beyond the D22 accepted path projection is required. The exact signed acceptance object is locally present; remote HTTP 404 does not invalidate this local immutable evidence.

## D22 direct/MCP and native contract test helper closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 direct/MCP test helper | `tests/vip_fvs/integration/test_video_serving.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `30bb0dfa0b2f904742ee218bb1595ecfaeb426b9` | PROJECT |
| D22 native contract test helper | `tests/vip_fvs/unit/test_media_presentation.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `f5e2c2a02a87ec310c5a21f78fcabee1c38ca56e` | PROJECT |
| D22 direct/MCP test helper | `tests/vip_fvs/integration/test_w2_trust_challenges.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `b1ffd87a2fb61901d4bb71a325c76892fb1f77a4` | PROJECT |

## A11-C3 consumed semantic engine compatibility dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| A11-C3 consumed semantic engine dependency | `src/vip_fvs/semantic_index.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `14b347d14f51085b18fca2a9cdcb52b6865b4893` | PROJECT |

## D22 Bridge test helper dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 Bridge test helper | `tests/vip_fvs/integration/test_desktop_shared_retrieval.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `dc363ea2859bd5c5d39a96f2b939ea6ca29303cb` | PROJECT |

## E12 accepted serializer baseline dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| E12-C2 consumed serializer dependency | `src/vip_fvs/mcp_tools.py` | `3213050daeef45defc88079d99455b74bfd07e8e` | `515ab9d27359fba21753850eda852285d334f560` | PROJECT |

## A11-C3 accepted persistent producer dependency

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| A11-C3 consumed producer dependency | `experiments/persistent_local_index/indexer.py` | `5db57b9943684772422ea3cc10d851a8c1b4a93b` | `0e05014884343a4c321fa5c310b20b5923d87b3f` | PROJECT |

## D22 shared Swift/Python Bridge wire fixture closure

| Component group | Required path | Source commit | Blob | Disposition |
|---|---|---|---|---|
| D22 shared Bridge wire fixture | `tests/contracts/bridge_wire/closure-cases.jsonl` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `bb6452866641d2ef15f9cae401399259e12fffec` | PROJECT |
| D22 shared Bridge wire fixture | `tests/contracts/bridge_wire/contradictory-ok-error-response.jsonl` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `26ac5c89a3559b8dc2c0038fe6f85a072a4c7612` | PROJECT |
| D22 shared Bridge wire fixture | `tests/contracts/bridge_wire/legacy-playback-request.jsonl` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `ed96b9a204488fc90930a62e4df6299a8ba339f4` | PROJECT |
| D22 shared Bridge wire fixture | `tests/contracts/bridge_wire/legacy-playback-response.jsonl` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `76f26d29e541af86ac3062bfb8832dd7611dee69` | PROJECT |
| D22 shared Bridge wire fixture validator | `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `2fde72aabc9c208daaf57e4e64c748306c6f0ff2` | PROJECT |

- Missing accepted test dependency resolved: four shared fixture files used by Swift `BridgeEnvelopeTests` had not been projected. The failure was absent fixture data, not an envelope-contract or implementation failure. Each fixture and its Python cross-language validator now comes from the exact accepted D22 tree.
- Final manifest verification records 164 PROJECT source rows across 155 unique paths; cited commit:path blobs are verified against Git objects. For F21-C1, `7ffc43d043887c9a1a3b1b16dd64af53d11dc313` is the implementation candidate and `65cf7fbd1e521459da9004a8d4d728847d1521a1` is its acceptance receipt successor; this row uses the acceptance successor's tree, which contains the exact cited `video_persistence.py` blob. The two intentional compatibility overlays are separately attributed: `src/vip_fvs/mcp_tools.py` ends at E12-C2 blob `515ab9d27359fba21753850eda852285d334f560`, and `src/vip_fvs/semantic_index.py` ends at accepted A11-C3 blob `14b347d14f51085b18fca2a9cdcb52b6865b4893`; the older D22/F21 blobs remain provenance rows, not the final bytes.
