# Controller-B measurement table

| mode | useful children | IDs | interval overlap | recovery | evidence |
|---|---:|---|---|---|---|
| single | 3 | `B-B-01` … `B-B-03` | true from interval intersections | `synthetic_checkpoint_restore`, recovered | MEASURED |
| two | 6 | `A-B-01` … `B-B-03`, unique | true from interval intersections | `synthetic_checkpoint_restore`, recovered | MEASURED |

The canonical command was run twice for each mode against the checked-in
fixture. Repeated runs produced the same sorted task-ID projection and terminal
statuses. Nanosecond intervals and the derived `overlap_pairs` predicate are
the primary evidence; span/duration values are supplemental only.
