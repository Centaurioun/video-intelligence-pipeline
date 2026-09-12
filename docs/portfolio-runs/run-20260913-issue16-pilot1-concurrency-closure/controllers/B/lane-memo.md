# Controller-B Issue 16 lane memo

The historical sequential fixture was replaced in this run-scoped cone by a
standard-library threaded fixture. Three task threads per controller start
after a controller barrier, record monotonic start/end intervals, and are
sorted by controller/task ID before JSON emission. Worker, barrier, and
duplicate-accounting failures fail closed.

The fixture is local-only and has no product imports, media access, provider
calls, or network path. Controller A was not rerun.
