# Manifest-v2 T4R Publication State Machine

## Scope

This state machine supersedes only the Manifest-v2 T4 publication transaction semantics. It does not change v2 schema semantics, candidate identity, admission, selection authority, license/use authority, or protected/runtime execution authority.

## States

```text
PRIVATE_STAGING
    |
    | complete private staged-set verification succeeds
    v
PRIVATE_VERIFIED
    |
    | atomic no-replace rename attempt
    v
COMMIT_ATTEMPT
    |                    \
    | success             \ destination exists / race lost
    v                      v
PUBLISHED          PUBLICATION_RACE_REFUSED
```

Pre-publication refusal states:

- `PRECOMMIT_REFUSED`
- `UNSUPPORTED_PUBLICATION_PRIMITIVE`
- `PUBLICATION_RACE_REFUSED`

Post-commit observational state:

- `PUBLISHED_DIAGNOSTIC_FAILURE`

## Transition rules

### PRIVATE_STAGING → PRIVATE_VERIFIED

Requires all fallible content/integrity work to complete successfully against the private staged generation, including:

- exact closed path set;
- exact role/size/digest bindings;
- source-to-stage byte checks;
- source identity stability;
- no symlink/hardlink/special-file violations;
- exact release-set digest;
- exact full release manifest digest;
- fresh final generation name;
- confirmed supported atomic no-replace primitive on the target filesystem.

Any failure transitions to `PRECOMMIT_REFUSED` or `UNSUPPORTED_PUBLICATION_PRIMITIVE`; the final destination remains absent.

### PRIVATE_VERIFIED → COMMIT_ATTEMPT

Before entering the commit attempt:

- the staged generation remains inside the same release-root/filesystem namespace as the final target;
- the implementation write phase is logically closed;
- no further content or manifest mutation is permitted.

### COMMIT_ATTEMPT → PUBLISHED

The only successful commit transition is atomic no-replace rename of the already verified staged generation to the fresh final generation name.

This rename is the publication transaction commit point.

### COMMIT_ATTEMPT → PUBLICATION_RACE_REFUSED

If a destination already exists or another writer wins the race:

- refuse;
- do not replace or mutate the occupant;
- do not relabel the staged generation as published.

## Post-commit semantics

No rollback transition exists after `PUBLISHED`.

A post-commit diagnostic may re-open/re-read the published generation for observability or later admission evidence. It does not gate the already committed publication transaction.

If that diagnostic detects mutation, identity mismatch, or other integrity failure:

```text
PUBLISHED → PUBLISHED_DIAGNOSTIC_FAILURE
```

This transition means:

- namespace remains unchanged;
- no automatic withdrawal occurs;
- no integrity/admission success is claimed;
- downstream admission/consumption by this workflow remains blocked;
- any removal/recovery operation requires separate authority.

## Admission boundary

`PUBLISHED` means the namespace publication transaction committed.

It does **not** mean:

- model candidate admitted;
- model/license/use approved;
- runtime execution allowed;
- selection authority satisfied;
- protected/archive execution allowed;
- Gate promoted.

Those remain separate downstream authorities.
