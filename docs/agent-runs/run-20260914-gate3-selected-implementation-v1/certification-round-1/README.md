# Certification Round 1 — evidence preservation

**Frozen SHA reviewed by all three certifiers:** `0d539523033e780292b1f9c9258f463ab652983a`
**Preserved by:** Gate-3 root controller, under the owner's bounded remediation authorization.
**Preservation rule:** byte-exact copies, no substantive rewriting. Originals were uncommitted in
detached lane worktrees (memos) and in `/tmp/certb` (lane B probes); this commit is their first
durable form.

## Verdicts

| Lane | Verdict | Original source path |
| --- | --- | --- |
| C-A-authority-spec | `CERT_A_VERDICT: BLOCKERS` | `lanes/C-A-authority-spec/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/C-A-authority-spec.md` |
| C-B-adversarial-falsegreen | `CERT_B_VERDICT: BLOCKERS` (7 exploits) | `lanes/C-B-adversarial-falsegreen/docs/agent-runs/.../lanes/C-B-adversarial-falsegreen.md` |
| C-C-integration-completeness | `CERT_C_VERDICT: ACCEPTABLE` (0 blockers) | `lanes/C-C-integration-completeness/docs/agent-runs/.../lanes/C-C-integration-completeness.md` |

## Preserved files and digests

```
frozen_sha 0d539523033e780292b1f9c9258f463ab652983a
C-A-authority-spec.md                                      sha256=6f13bdde1ffeddd1a65803f86f88b34154c674854172243bfccbe1e21e7967fb bytes=9708
C-B-adversarial-falsegreen.md                              sha256=3ee896c0627486b105198dc8dfe8f4aced85b0f9cdde6be078496d0596649c67 bytes=13020
C-C-integration-completeness.md                            sha256=eb00a0e3730ab3cf5ef5adeae4c2394d1576135a2d2f3cf6bba73defd862fcce bytes=9762
attacks-out.json                                           sha256=8373bf4ec2f5afc829719d71bed4dff3b9e0f182a2ecc156ff3684c0e54899ee bytes=11520
attacks.py                                                 sha256=ac9dbaf0185f37b02f93401c16942a80dcb50e1f6fe35bda633b6a69dfa3f734 bytes=26181
baseline.py                                                sha256=e5a23e2518dca35f3e8030dfbca2bfcde83b79e675957a66f5db042a1db6bf80 bytes=805
bypass-out.json                                            sha256=add95f05dcf479bacd43d0216234cedcee7ce2cf30df0425235c2f358191a134 bytes=796
bypass.py                                                  sha256=563472d17ebaa93be85555a4ed8cebf4397910a70ed6a7314dce21d521dfc5ff bytes=2155
combined-out.json                                          sha256=75e398832c174a20b0c8a1e4a4166e904bc5369385077eb6011a3d7cf527966a bytes=424
combined.py                                                sha256=9f26e51bba17202474f3d29948a89f6a53b10b531b93ae8faed7afe7b5007ebc bytes=3438
materialize.py                                             sha256=8fd5f91c5d4051b067ad60965dc466067a6a6a14e0aa9b773a00072b87087806 bytes=6533
probe1_receipt.py                                          sha256=ef8cc20319b8153cc0dcc72f00ec6d28f5024ea925bb05ee41708f82bc9609f6 bytes=8830
probe2_binding.py                                          sha256=44f8077fe90d724734cc5e0e8391baada53caccc817f13ffb7b74c1d7bee8151 bytes=3631
probe3_t10.py                                              sha256=61e63afe8e11343839e76f5e785911adf0c2dd425577b2e46b2bb1b69076f863 bytes=1872
probe4_qc_verify.py                                        sha256=2317a5cd98a9d2e66d1424a72a595140938aaeb27aa69db8d9ab577a4d6de976 bytes=4962
probe5_plan.py                                             sha256=04d48d0aaff0dae630cc9fcb4d2e4db4cf3b426874055e63cdd31a8ee457379a bytes=5612
probe6_schema.py                                           sha256=1d0be0d68e63cc48dd6ef2cc34ea9999cf2ca8c2f4320792071a6674fbf9a3fe bytes=2808
v1.json                                                    sha256=e07532431f1f61ad23f6dc320d8792112b8483a5172bfd981133289b9ccb37ea bytes=3161
v2.json                                                    sha256=0cd6912cdca4740d1f3a0eda06d6dff0cbc598fab505df31a4583161320128f1 bytes=1825
```

Lane B probe originals: `/tmp/certb/probe*.py` (attacks.py, baseline.py, bypass.py, combined.py,
materialize.py, probe1_receipt.py, probe2_binding.py, plus captured `*-out.json`).

**Not deleted:** all three detached lane worktrees and `/tmp/certb` remain intact pending
independent verification of this preservation.
