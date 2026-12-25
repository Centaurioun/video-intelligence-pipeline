# Independent documentation, data and privacy review

**Review lane:** `VDF-EMPIRICAL-20261115 / REVIEW-DOC-DATA-PRIVACY-01`  
**Reviewed base:** `cbf07d575e12eb39765d8e5b7cbe758021c130fe`  
**Scope:** Read-only review of the publication candidate and controlling owner request.

The reviewer found generally cautious result claims, confirmed the 8,385 pair rows and 38 comparison configurations in sampled structural checks, and found no absolute personal filesystem paths or source videos/model binaries in the candidate. Findings and parent disposition:

- **Identifiable people in images:** retained under the owner's explicit written authorization in request section 3 (derived visual publication to the private repository; stated social-media appearance). Added `VISUAL_PRIVACY_AND_ACCESS.md`, linked from the package README/report. The risk is explicit: keep private and do not redistribute.
- **Digest-derived source fingerprints:** retained to preserve exact input identity and full numerical evidence under the same private access scope. Added an explicit known-file matching/cross-publication linkage notice. Original paths and crosswalk remain local-only.
- **Command/export path mismatch:** recorded command destinations are preserved as execution evidence; normalized publication result paths may differ. Added an explicit machine-readable mapping status to every run and a limitation note.
- **Missing checksums:** resolved by the package-level `checksums/SHA256SUMS` file. The file lists every other package file by relative path; it excludes itself.
- **`.DS_Store` metadata:** removed from the publication candidate.

**Parent disposition:** The reviewer’s initial disposition was NEEDS WORK. The required package corrections and owner-scope rationale above are now recorded. This documents a technical privacy review and owner-authorized access boundary; it is not legal consent verification or a formal privacy certification.
