# Threshold sensitivity

The table reports native VDF duplicate groups and the number of distinct source IDs appearing in those groups. It does not count a group of N files as N(N−1)/2 measured pairwise matches; VDF CLI does not export a pairwise edge list.

| Profile | T100 | T098 | T096 | T095 | T090 | T085 | T080 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_GRAYSCALE | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 3 groups / 6 sources | 17 groups / 43 sources | 21 groups / 107 sources |
| B_PHASH | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources |
| C_COMBINED | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 3 groups / 6 sources | 17 groups / 43 sources | 21 groups / 107 sources |
| D_RELAXED_DURATION | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 0 groups / 0 sources | 3 groups / 7 sources | 18 groups / 64 sources | 12 groups / 116 sources |


**Observed:** A and C have identical group and source membership at each standard-duration threshold. In C, native flags identify grayscale matches; no pHash-only or both-algorithm match flag was observed. B reported no groups at any tested threshold through 80% under this configuration. The 1-frame sensitivity run and 7-frame C run both returned zero groups at 96%; this is one operating point only.

The largest classic expansion is from 85% to 80%: grayscale memberships rise 43→107 (2.49×), unique sources likewise 43→107, while groups rise 17→21. Co-membership pair incidences rise 39→713 because some groups become very large. Those incidences are group-derived combinatorics, not observed direct pair decisions. This clustering behavior is a reason to avoid interpreting groups as a calibrated graph.

No matches were returned at T100/T098/T096/T095. Therefore, there are no T096-but-not-T098 groups in this corpus under the measured configurations. Owner-reported expectations about 96% and 85% remain a hypothesis; only the lower threshold was productive here.

At T080 in D, group count falls to 12 while source memberships rise to 116. Group count is not monotonic because VDF emits groups, not independent pair edges; relaxed eligibility changes connected/grouped structure. It does not mean fewer relations were measured.
