# Performer Capture, Consent & Session Logistics Checklist
*(For Shoot Coordinators, Studio Partners, Photographers, and Videographers)*

**Why This Checklist Exists:**  
To build a legally clean, respectful, adult-only ballet pilot dataset, **every single photo or video session** must pass four simple checks before the camera turns on, during filming, and right after files are copied.  
You do **not** need engineering training to run this checklist. Follow each box in order, and **never** put a dancer's real name in filenames or spreadsheets.

> **Hard Safety Rules (No Exceptions):**
> 1. **Adults Only (`18+`):** Every person appearing on camera must be verified **18 or older** on the day of the shoot. **Never** keep copies or photos of their passport/ID card—only check it in person and sign the age-check line.
> 2. **Explicit Written Consent:** Every dancer and photographer/videographer must sign the written release **before** shooting starts (covering commercial software/AI research, evaluation, and trained model weights).
> 3. **Keep Dancers Separated Across Test Groups:** Every dancer (`performer_group_id`) and studio session (`session_id`) gets a **code number**, not a name. Photos from one dancer or one shoot day stay together as one independent group so our tests never "peek" at the same dancer during training and testing.

---

## Part A — Before Shoot Day (Coordinator & Legal Prep)

- [ ] **1. Ballet Concept Sheet Approved:** Confirm the ballet instructor has signed `01_ballet_sme_concept_review_worksheet.md`.
- [ ] **2. Assign Opaque Code IDs Ahead of Time (Zero Real Names):**
  - Assign each dancer a **Performer Code** (example: `perf_pilot_001`, `perf_pilot_002`).
  - Assign each shoot session a **Session Code** (example: `sess_pilot_001`).
  - Assign each logical group/day a **Group Code** (example: `grp_pilot_001`).
  - **Keep the real-name-to-code lookup sheet in a locked/separate folder**, NEVER inside the dataset folder or CSV/JSON files.
- [ ] **3. Prepare Paper/Digital Release Forms (GDPR & Commercial ML Clearances):**
  Confirm every dancer's form includes **all four** checkboxes separately:
  1. **Copyright / Recording Rights:** Photographer/videographer & studio grant full commercial + research license (or work-for-hire assignment).
  2. **Performer Consent & Model Weights:** Dancer consents to recording, evaluation, and training machine-learning models (`training_cleared = true`, `derived_artifact_cleared = true`).
  3. **Cloud Processing Choice (Optional Separate Toggle):** Dancer explicitly checks **Yes** or **No** for whether encrypted files may be processed on cloud GPUs (`cloud_transfer_cleared`). *(If "No", files stay strictly local on our own computers!)*
  4. **Withdrawal & Deletion Notice (GDPR Art. 13 & 17):** Dancer receives written instructions on how to request deletion of their raw photos/videos at any time, plus plain-language notice that already-trained mathematical model weights cannot be "un-learned" piece by piece (only excluded from all future runs).
- [ ] **4. Studio & Prop Check:**
  - Confirm at least **2–3 different lighting/background setups** across different days/dancers (bright daylight studio with mirror/barre, darker stage-style lighting, clean plain wall).
  - Ask dancers to bring **varied outfits** (fitted leotard + tights, practice skirt, classical or romantic tutu, warm-up legwarmers/sweater) so the model learns ballet form rather than memorizing one tutu or leotard color.

---

## Part B — On Set Before Turning On the Camera

- [ ] **5. In-Person `18+` Government ID Check (Data Minimization):**
  - Coordinator visually checks a valid government photo ID confirming the dancer is **18 years or older** on today's date (`YYYY-MM-DD`).
  - **DO NOT photograph, scan, or store the ID document.**
  - Coordinator records `age_verified_18_plus = true` and their initials/role in the off-dataset consent log (`06_asset_rights_and_training_permission_checklist.csv`).
- [ ] **6. Confirm Signed Forms & No Unconsented Bystanders:**
  - Confirm **100%** of people who might appear in frame (even in a mirror reflection!) are 18+ and have signed consent.
  - Cover or angle away from mirrors if unconsented staff, students, or studio visitors are walking behind the camera.
- [ ] **7. Camera, Framing & Multi-View Setup:**
  - **Full Body + Floor Contact Rule:** Frame head-to-toe with **extra margin below the feet** so the floor line is always visible (essential for *tendu* vs. *dégagé*, *plié* heels, and *pointe/demi-pointe*).
  - **Angles:** Capture **front**, **45-degree oblique**, and **side profile** views (especially profile/oblique for *arabesque* and *attitude derrière* so the rear knee bend or straightness is unmistakable).
  - **Multi-Camera Lock:** If running two cameras at once (e.g., front + side), clap or use a slate at the start and tag **all** simultaneous cameras with the exact same `session_id` and `performer_group_id`.
  - **Camera Settings:** Shoot crisp shutter speed (e.g., `1/500s+` for holds/transitions to avoid motion blur), native aspect ratio, and avoid heavy beauty filters or AI upscaling.
- [ ] **8. Slate Each Shot Block Using Codes (Never Real Names):**
  - Write the `session_id` and pose code on a small whiteboard/slate held briefly at the start of a block, or log shot numbers on `03_pose_by_pose_shot_list.md`.

---

## Part C — Immediately After the Shoot (Ingestion & Safety)

- [ ] **9. Offload to Access-Controlled Raw Vault (Zero Public Cloud / Zero Repo Commits):**
  - Copy raw files onto encrypted local storage. **Never** upload raw photos/videos into Git or unapproved shared drives.
  - Rename/map each kept still image to an opaque ID (`smp_p001_0001`, etc.) with zero dancer names, studio addresses, or dates in the `sample_id`.
- [ ] **10. Record File Fingerprints & Derived Links:**
  - Compute SHA-256 checksum of each original file (`source_revision_sha256`).
  - If you crop or extract a still frame from a video clip, record the parent ID in `derived_from_asset_id` so the crop can **never** end up in a different train/test split from its parent video.
- [ ] **11. Log Rights & Retention Policy Per Asset:**
  - Fill one row per cleared asset in `06_asset_rights_and_training_permission_checklist.csv`, including the versioned deletion/retention policy ID (`retention_deletion_ref`, e.g., `RETENTION-POLICY-V1`).
- [ ] **12. Quick Quality Gate Before Sending to Reviewers:**
  - Remove accidental blinks, extreme motion blur, or mirror bystanders.
  - Keep **intentional** near-neighbor hard-negative shots (e.g., flat feet in pointe shoes, bent-leg vs. straight-leg behind, hovering toe vs. floor-touching toe) and tag nothing with model predictions before blind human review.

---

## Quick On-Set Signoff Card (One Per Shoot Session)

| Field | Entry |
|---|---|
| **Session Code (`session_id`)** | `_____________________` |
| **Performer Code(s) (`performer_group_id`)** | `_____________________` |
| **Group Code (`group_id`)** | `_____________________` |
| **Shoot Date (`YYYY-MM-DD`)** | `_____________________` |
| **Environment (`studio_daylight` / `studio_tungsten` / `stage_dark`)** | `_____________________` |
| **18+ ID Checked Visually (Zero ID Copies Stored)?** | `[ ] YES (Verifier Role: ___________)` |
| **Written Copyright + ML Weight Consent Signed?** | `[ ] YES (Ref: ___________)` |
| **Cloud GPU Transfer Cleared?** | `[ ] YES` / `[ ] NO (Local-Only Vault)` |
| **Mirror / Bystanders Checked Clear?** | `[ ] YES` |
| **Coordinator Initials** | `_____________________` |
