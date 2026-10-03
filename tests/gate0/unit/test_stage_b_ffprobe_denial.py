from pathlib import Path

from gate0.feasibility.macos_stage_b_worker import probe_ffprobe


def test_ffprobe_uses_denied_root_when_directory_enumeration_is_blocked(monkeypatch, tmp_path):
    class DeniedPath(type(tmp_path)):
        def iterdir(self):
            raise PermissionError(1, "operation not permitted")

    deny = DeniedPath(str(tmp_path / "deny"))
    monkeypatch.setattr(Path, "is_dir", lambda self: self == deny)
    monkeypatch.setattr(Path, "iterdir", lambda self: (_ for _ in ()).throw(PermissionError(1, "operation not permitted")) if self == deny else iter(()))
    result = probe_ffprobe({"ffprobe_path": "/usr/bin/true", "synthetic_media": str(tmp_path / "media"), "deny_root": str(deny)})
    assert result["deny"]["outcome"] in {"NOT_OBSERVED", "DENIED"}
