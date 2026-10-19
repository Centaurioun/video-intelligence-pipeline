import os
import sys
import time
import tempfile

# Ensure src/ is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src")))

from gate3.lease import directory_mib

def run_benchmark(num_dirs=10, files_per_dir=500, iterations=50):
    with tempfile.TemporaryDirectory() as tmpdir:
        for d_idx in range(num_dirs):
            subdir = os.path.join(tmpdir, f"dir_{d_idx}")
            os.makedirs(subdir, exist_ok=True)
            for f_idx in range(files_per_dir):
                with open(os.path.join(subdir, f"file_{f_idx}.dat"), "w") as f:
                    f.write("x" * 100)

        # Warmup
        directory_mib(tmpdir)

        start = time.perf_counter()
        for _ in range(iterations):
            res = directory_mib(tmpdir)
        elapsed = time.perf_counter() - start
        avg_time_ms = (elapsed / iterations) * 1000
        print(f"Benchmark: {iterations} iterations, {num_dirs * files_per_dir} files")
        print(f"Average time per call: {avg_time_ms:.4f} ms")
        print(f"Result: {res:.6f} MiB")
        return avg_time_ms, res

if __name__ == "__main__":
    run_benchmark()
