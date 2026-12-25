# Duration tolerance

The current VDF build applies duration eligibility using the larger configured tolerance of the two items. With the observed default 20% setting, **1,107 / 8,385** source pairs satisfy the standard duration filter. With `PercentDurationDifference=100`, **8,385 / 8,385** satisfy the relaxed filter; for positive durations this admits every possible pair. The formula and tested configuration are recorded in the effective settings and pair coverage.

Compared with standard combined matching, relaxed-duration group counts/memberships were: T090 3 / 7 versus 3 / 6; T085 18 / 64 versus 17 / 43; T080 12 / 116 versus 21 / 107. Group-derived co-membership pair incidences at those thresholds were 5, 126, and 819 under relaxed duration versus 3, 39, and 713 under standard duration. These are not direct pairwise match counts.

The relaxed candidate filter demonstrates that duration exclusion materially changes the group output. It does not establish correct temporal alignment between different-length performances. A configured 100% duration difference is broad and yields a large candidate space; keep it as a discovery mode rather than a production acceptance rule.
