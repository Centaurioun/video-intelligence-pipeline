#!/bin/bash
# Re-run every lane-falsify-def4 probe twice; record exit codes.
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
cd /tmp/falsify-def4
for run in 1 2; do
  for p in p1_lock_refused p1b_race p1c_second_writer_window p2_side_effects p3_lock_ordering \
           p4_retry_reopen p5_vector_tail p6_manifest p7_committed_preservation \
           x_fd_leak x_lock_equiv x_path_norm; do
    out=out_${p}_run${run}.json
    timeout 600 env PYTHONPATH=src:experiments $PY $p.py > $out 2>&1
    echo "$p run$run rc=$?" >> run_all.log
  done
  timeout 1200 $PY x_base_compare.py > out_x_base_compare_run${run}.json 2>&1
  echo "x_base_compare run$run rc=$?" >> run_all.log
done
echo DONE >> run_all.log
