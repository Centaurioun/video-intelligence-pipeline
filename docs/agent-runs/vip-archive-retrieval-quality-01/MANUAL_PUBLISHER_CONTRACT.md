# Retrieval Quality Review Bundle — Manual Publisher Contract

This procedure applies to each separately authorized real run. The present implementation task only verifies the state transitions with synthetic fixtures; it does not publish any pilot evidence.

1. Preserve each unique run's complete `LOCAL_FULL_EVIDENCE` archive under its approved local root. Never overwrite a prior run or treat the remote bundle as the authoritative full archive.
2. Build a separate `GITHUB_REVIEW_BUNDLE` from an explicit manifest allowlist. Do not stage directories wholesale. Keep raw video, embedding stores, model weights, source crosswalks, credentials, absolute local paths, sensitive logs, and PR #274 material out of the bundle.
3. Review every selected image and text file for pilot authorization, source/PTS pairing, privacy, secrets, local paths/user identifiers, EXIF/GPS, unnecessary metadata, repository size and Git-history exposure. Enforce the run's approved size budget; if evidence does not fit, preserve it locally and record what was excluded and why.
4. Run the repository verifier and secret audit. Create a signed commit on a separate review branch, push it, and open a PR. Never auto-merge.
5. Read back the exact commit SHA and every allowlisted file through the authenticated GitHub API. Verify the signature, image bytes, rendered gallery links and current private-repository visibility. A link resolving is not proof that a reviewer can decode the image.
6. Transition `LOCAL_ONLY` to `READY_FOR_REVIEW` only after the allowlist review. Transition to `PUBLISHED` only after successful signed push and exact-SHA API content readback. A push/readback failure or mismatch is `BLOCKED`; no local-only receipt may claim publication.

Expected evidence roles are declared at PRE-RUN without future hashes. POST-RUN records only hashes for files that actually exist and marks absent roles incomplete. Publication and experiment execution are separate states; a missing remote bundle never invalidates the preserved local evidence.

The synthetic publisher state validator requires an allowlist review digest before `READY_FOR_REVIEW`; its `PUBLISHED` transition requires a pushed commit SHA, verified signature, matching readback commit SHA, and an affirmative exact-file readback result. These test inputs model the receipt fields; they do not themselves call GitHub or prove that any real bundle was published.
