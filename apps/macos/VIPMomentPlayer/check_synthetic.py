"""Exercise the headless moment helper and desktop with disposable timing fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DESKTOP = HERE.parent / "VIPDesktop"


def generate(target: Path, source: str, scale: int, *options: str) -> str:
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", source,
         "-c:v", "libx264", *options, "-video_track_timescale", str(scale), str(target)],
        timeout=30, check=True,
    )
    return str(target)


def fixtures(root: Path) -> dict[str, str]:
    colors = ";".join(
        f"color={color}:s=160x120:r=8:d=1[{i}]"
        for i, color in enumerate(("red", "green", "blue", "yellow"))
    )
    return {
        "VIP_RC03_EDIT_LIST_FIXTURE_PATH": generate(
            root / "edit.mp4", "testsrc2=s=160x120:r=24:d=3", 12288, "-bf", "2"),
        "VIP_RC03_NONZERO_STREAM_FIXTURE_PATH": generate(
            root / "colors.mp4", colors + ";[0][1][2][3]concat=n=4:v=1:a=0",
            16384, "-bf", "0", "-output_ts_offset", "5"),
        # Keep PTS 0 and 1s, dropping every third frame starting at frame 1.
        "VIP_RC03_VFR_FIXTURE_PATH": generate(
            root / "variable.mp4", "testsrc2=s=160x120:r=8:d=3", 16384,
            "-vf", "select='not(eq(mod(n,3),1))'", "-fps_mode", "vfr"),
    }


def check(root: Path) -> None:
    env = {**os.environ, **fixtures(root)}
    helper = root / "VIPMomentPlayer"
    subprocess.run(
        ["xcrun", "swiftc", "-D", "VIP_MOMENT_HELPER", "-parse-as-library",
         DESKTOP / "Sources/PlaybackController.swift", HERE / "MomentPlayer.swift", "-o", helper],
        timeout=120, check=True,
    )
    subprocess.run([sys.executable, HERE / "check.py", helper], env=env, timeout=150, check=True)
    subprocess.run(
        ["xcrun", "swift", "test", "--package-path", DESKTOP, "--scratch-path", root / "build",
         "--jobs", "3", "--filter", "testPlaybackController|testSavedWindowSeekResolvesRealEditList"],
        env=env, timeout=600, check=True,
    )


if __name__ == "__main__":
    with TemporaryDirectory(prefix="vip-timing-") as directory:
        check(Path(directory).resolve())
