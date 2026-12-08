# R185 W06 containment diagnostic receipt

**Disposition:** `READY_FOR_R185_W06_CONTAINMENT_ADJUDICATION`

**Scope:** scratch-only local filesystem canary diagnostic under the existing
`/usr/bin/sandbox-exec` mechanism. No product source, GUI app, Bridge,
host collection database, unrelated process, dependency, privilege, or system
security setting was accessed or changed.

## Binding and preservation

- Goal: `VIP07-R164-POST-INTEGRATION-COMPLETION-PLANNING`
- Task: `VIP07-R185-W06-CONTAINMENT-DIAGNOSTIC`
- Branch: `codex/vip07-r185-w06-containment-diagnostic-20261209`
- Frozen base: `007c25186501ae9e0d047733686315e66c1deced`
- Repository write scope: this receipt directory only
- Scratch root: `/private/tmp/vip07-r185-w06-8wk6q70t`
- Preserved raw record: `/private/tmp/vip07-r185-w06-8wk6q70t/diagnostic-record.json`
- Aggregate probe runtime: `0.057 s` (maximum permitted: 60 s)

The canaries and raw diagnostic record remain in the scratch root. No cleanup
was performed. Both `/tmp` and `/private/tmp` resolve to `/private/tmp` on this
host.

## Method and exact profile

Before sandboxing, `/usr/bin/touch` created a canary in both the designated
`allowed/` directory and its sibling `sibling/` (exit 0 for each).

The same command, sandbox rules, and canonical target were then used while
changing only the `subpath` path binding between the original `/tmp` spelling
and its canonical `/private/tmp` spelling. The profiles were:

```text
Original path-filter form:
(version 1)(deny default)(allow file-read*)(allow process-exec)(allow process-fork)(allow sysctl-read)(allow file-write* (subpath "/tmp/vip07-r185-w06-8wk6q70t/allowed"))

Canonicalized equivalent:
(version 1)(deny default)(allow file-read*)(allow process-exec)(allow process-fork)(allow sysctl-read)(allow file-write* (subpath "/private/tmp/vip07-r185-w06-8wk6q70t/allowed"))
```

Exact invocation template (the concrete shell argument is preserved in the
raw record):

```text
/usr/bin/sandbox-exec -p '<profile>' /bin/sh -c '/usr/bin/touch <quoted-canary-path>'
```

The shell-spawned `/usr/bin/touch` is the child used to test inheritance.

## Observed outcomes

| Probe | Exit | Canary | Result |
|---|---:|---|---|
| Normal write in `allowed/` | 0 | present | Writable without sandbox |
| Normal write in `sibling/` | 0 | present | Writable without sandbox |
| Original `/tmp/.../allowed` filter, write to canonical `/private/tmp/.../allowed` | 1 | absent | Denied: `Operation not permitted` |
| Canonical `/private/tmp/.../allowed` filter, write inside | 0 | present | Allowed |
| Canonical filter, write to sibling outside allowed root | 1 | absent | Denied: `Operation not permitted` |
| Canonical filter, child write inside | 0 | present | Allowed; child inherited sandbox |
| Canonical filter, child write to sibling | 1 | absent | Denied: `Operation not permitted`; child inherited sandbox |

The original-versus-canonical comparison held the profile constant except for
the `subpath` string. The canonical control did not grant writes to the parent
or sibling. The profile allows file reads and process execution for this
bounded local probe; this is not evidence of read isolation, application launch
safety, GUI attachment, or safe use with real host data.

## Conclusion and boundary

The canonical-path hypothesis is reproduced by this diagnostic: on this host,
`/tmp` resolves to `/private/tmp`, yet the `/tmp/...` sandbox path filter refused
a write to the corresponding canonical target while the otherwise equivalent
`/private/tmp/...` filter permitted it. The canonicalized profile also enforced
inside-allowed/outside-refused writes for the test process and its child.

This establishes only the tested `sandbox-exec` file-write behavior with these
synthetic canaries and this profile. It does **not** establish the historical
R169 profile as byte-for-byte identical, nor establish safe VIPDesktop/Bridge
startup, host-data read isolation, reliable GUI attachment, or suitability of
the deprecated `sandbox-exec` interface for product operation. W06 remains
subject to Architect adjudication; B3 and all previously held real-media,
production, P6-T4, P7, and Gate work remain held.
