# VIP local registry operations

The registry database belongs under the canonical repository's `.git/vip-local/` directory. Set `VIP_CONTROL_REGISTRY_PATH` and `VIP_CONTROL_GIT_COMMON_DIR` from H0; the CLI verifies the path, stored Git common directory, and exact `origin` URL before opening or migrating the database.

Use `vip-registry inventory` to inspect records and `vip-registry plan-remove --completed --plan-id <id> --observed-utc <utc>` to produce a read-only removal plan. The plan preserves every candidate pending separate authority.

Removal execution is disabled in this candidate with `TRUSTED_OWNER_APPROVAL_PROVIDER_UNAVAILABLE`. A free-form instruction reference and caller-supplied safety booleans cannot establish Owner authorization. Do not add approval events or remove worktrees until a trusted approval and evidence provider is available. No real worktree is removed by registry inventory or planning.
