"""TDD: the one-pass sampler must emit MEASURED source-native PTS, never N/nominal_fps."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments/single-video-semantic-spike"))
from spike_runner import sample_one_pass, probe_stream   # noqa: E402

MEDIA = Path("/tmp/opt_media")


def _full_enumeration_pts_time(video: Path) -> list[float]:
    """Reference only: the OLD expensive path, used here purely as ground truth."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "frame=pts_time", "-of", "json", str(video)],
                         capture_output=True, text=True, check=True).stdout
    return sorted(float(f["pts_time"]) for f in json.loads(out)["frames"]
                  if f.get("pts_time") is not None)


def _check(video: Path, name: str):
    st = probe_stream(video)
    num, den = st["timebase_num"], st["timebase_den"]
    rows = sample_one_pass(video, 4.5, Path(f"/tmp/opt_out_{name}"))
    assert rows, f"{name}: no samples"
    truth = _full_enumeration_pts_time(video)
    for r in rows:
        assert isinstance(r["pts"], int), f"{name}: pts not int"
        assert abs(r["pts"] * num / den - r["pts_time"]) < 1e-6, f"{name}: pts/timebase mismatch"
        near = min(truth, key=lambda t: abs(t - r["pts_time"]))
        assert abs(near - r["pts_time"]) < 1e-6, (
            f"{name}: emitted pts_time {r['pts_time']} is NOT a source-native pts_time")
    times = [r["pts_time"] for r in rows]
    assert times == sorted(times), f"{name}: not in presentation order"


def test_cfr_sampler_uses_measured_pts():
    _check(MEDIA / "cfr.mp4", "cfr")


def test_vfr_sampler_uses_measured_pts_not_nominal_fps():
    _check(MEDIA / "vfr.mp4", "vfr")


def test_no_full_frame_enumeration_is_invoked(monkeypatch, tmp_path):
    calls = []
    real = subprocess.run
    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real(cmd, *a, **k)
    monkeypatch.setattr(subprocess, "run", spy)
    sample_one_pass(MEDIA / "cfr.mp4", 4.5, tmp_path)
    flat = " ".join(" ".join(map(str, c)) if isinstance(c, list) else str(c) for c in calls)
    assert "-show_frames" not in flat, "FULL_FRAME_ENUMERATION_STILL_PRESENT"
