import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class InstallerKit(unittest.TestCase):
    def test_release_binding(self):
        for data in (b"first", b"second"):
            with tempfile.TemporaryDirectory(prefix="kit space ") as tmp:
                out = Path(tmp)
                image = out / "VIP-Discovery-arm64.dmg"
                image.write_bytes(data)
                cmd = ["bash", ROOT / "kit.sh", out, "a"*40, "ABCDEF1234"]
                subprocess.run(cmd, check=True)
                kit = out / "VIP-Kurulum"
                for name in ("AI-KURULUM.md", "install.sh"):
                    content = (kit / name).read_text()
                    self.assertIn(hashlib.sha256(data).hexdigest(), content)
                    self.assertIn("a"*40, content)
                    self.assertNotIn("@VIP_", content)
                self.assertIn("ABCDEF1234", (kit / "install.sh").read_text())
                subprocess.run(["bash", "-n", kit / "install.sh"], check=True)
                self.assertNotEqual(subprocess.run(cmd).returncode, 0)


if __name__ == "__main__":
    unittest.main()
