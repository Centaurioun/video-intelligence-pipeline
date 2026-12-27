# ADR-0005: Repository publication visibility

## Status

Accepted under Owner ruling 13. The Owner confirmed that the GitHub repository
`Centaurioun/video-intelligence-pipeline` is intentionally PUBLIC.

## Decision

The workspace verifier compares the observed GitHub visibility with the
versioned expectation in `repository-publication-policy.json`. It accepts
PUBLIC or PRIVATE only when the repository identity and GitHub's
`isPrivate` value agree with the declared expectation. Missing, malformed,
unavailable, or conflicting metadata fails verification.

This decision replaces the verifier's historical assumption that this
repository must be private. Public visibility does not grant permission to
publish private media, credentials, local evidence, or third-party material.
Existing publication and secret checks continue to apply. A future change
of expected visibility requires an explicit Owner decision and a policy update.
