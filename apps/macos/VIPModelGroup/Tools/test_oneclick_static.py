"""Static contract tests for apps/macos/VIPModelGroup/Tools/OneClick.swift."""
import re
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ONECLICK_SWIFT = TOOLS_DIR / "OneClick.swift"
INSTALL_LOCAL_SH = TOOLS_DIR / "install-local.sh"


def _skip_line_comment(source: str, start: int) -> int:
    newline = source.find("\n", start + 2)
    return len(source) if newline == -1 else newline


def _skip_block_comment(source: str, start: int) -> int:
    i = start + 2
    n = len(source)
    depth = 1
    while i < n and depth > 0:
        pair = source[i:i + 2]
        if pair == "/*":
            depth += 1
            i += 2
        elif pair == "*/":
            depth -= 1
            i += 2
        else:
            i += 1
    return i


def _skip_string_literal(source: str, start: int, delimiter: str) -> int:
    delim_len = len(delimiter)
    i = start + delim_len
    n = len(source)
    while i < n and not source.startswith(delimiter, i):
        i += 2 if source[i] == "\\" else 1
    return min(n, i + delim_len)


def _consume_trivia_or_string(source: str, index: int) -> int | None:
    if source.startswith("//", index):
        return _skip_line_comment(source, index)
    if source.startswith("/*", index):
        return _skip_block_comment(source, index)
    if source.startswith('"""', index):
        return _skip_string_literal(source, index, '"""')
    if source[index] == '"':
        return _skip_string_literal(source, index, '"')
    return None


def strip_swift_strings_and_comments(source: str) -> str:
    """Remove Swift comments and string literals for delimiter balance checking."""
    out = []
    i = 0
    n = len(source)
    while i < n:
        next_index = _consume_trivia_or_string(source, i)
        if next_index is not None:
            i = next_index
            continue
        out.append(source[i])
        i += 1
    return "".join(out)


class OneClickStaticContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.swift_source = ONECLICK_SWIFT.read_text(encoding="utf-8")
        cls.install_script = INSTALL_LOCAL_SH.read_text(encoding="utf-8")

    def test_no_hardcoded_turkish_strings_or_diacritics(self) -> None:
        turkish_phrases = [
            "FFmpeg veya FFprobe",
            "bulunamad",
            "indirili",
            "kurulsun mu",
            "Vazge",
            "Kurulum tamamlanamad",
            "internet ba",
            "yeniden a",
        ]
        lowered = self.swift_source.lower()
        for phrase in turkish_phrases:
            self.assertNotIn(phrase.lower(), lowered, f"Found legacy Turkish phrase: {phrase}")

        turkish_chars = set("ğĞşŞıİöÖüÜçÇ")
        found = sorted(ch for ch in turkish_chars if ch in self.swift_source)
        self.assertEqual(found, [], f"Found Turkish characters in OneClick.swift: {found}")

    def test_no_force_unwraps_on_info_plist_or_casts(self) -> None:
        self.assertNotIn("as!", self.swift_source, "OneClick.swift must not use as! force-casts")
        self.assertIn('object(forInfoDictionaryKey: "VIPSupport") as? String', self.swift_source)
        self.assertIn('object(forInfoDictionaryKey: "VIPInterpreter") as? String', self.swift_source)

    def test_file_existence_checks_for_dependencies_interpreter_and_launch_py(self) -> None:
        self.assertIn('forResource: "dependencies", withExtension: "sh"', self.swift_source)
        self.assertIn("isExecutableFile(atPath:", self.swift_source)
        self.assertIn('appendingPathComponent("launch.py")', self.swift_source)
        self.assertIn("fileExists(atPath:", self.swift_source)

    def test_appkit_lifecycle_and_foreground_activation(self) -> None:
        self.assertIn("NSApplication.shared", self.swift_source)
        self.assertIn("NSApplicationDelegate", self.swift_source)
        self.assertIn("setActivationPolicy(.accessory)", self.swift_source)
        self.assertIn("NSApp.activate(ignoringOtherApps: true)", self.swift_source)
        self.assertIn("app.run()", self.swift_source)

    def test_centralized_localization_ready_strings(self) -> None:
        self.assertIn("enum LauncherStrings", self.swift_source)
        self.assertIn("NSLocalizedString(", self.swift_source)

    def test_async_media_install_progress_window_bounded_buffer_and_cancel(self) -> None:
        self.assertIn('"--media-install"', self.swift_source)
        self.assertIn("Pipe()", self.swift_source)
        self.assertIn("NSPanel(", self.swift_source)
        self.assertIn("NSProgressIndicator()", self.swift_source)
        self.assertIn("BoundedOutputBuffer", self.swift_source)
        self.assertIn("media-install.log", self.swift_source)
        self.assertIn("Darwin.getpgid(", self.swift_source)
        self.assertIn("Darwin.kill(-pgid,", self.swift_source)

    def test_launch_py_stderr_capture_and_session_log_reveal(self) -> None:
        self.assertIn("session.log", self.swift_source)
        self.assertIn("NSWorkspace.shared.activateFileViewerSelecting", self.swift_source)
        self.assertIn("standardError = stderrPipe", self.swift_source)

    def test_balanced_delimiters_in_swift_source(self) -> None:
        stripped = strip_swift_strings_and_comments(self.swift_source)
        pairs = {")": "(", "]": "[", "}": "{"}
        stack = []
        for ch in stripped:
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                self.assertTrue(stack, f"Unmatched closing delimiter: {ch}")
                self.assertEqual(stack.pop(), pairs[ch], f"Mismatched delimiter: {ch}")
        self.assertEqual(stack, [], f"Unclosed delimiters: {stack}")

    def test_install_local_preserves_single_file_swiftc_and_lsuielement(self) -> None:
        self.assertIn(
            'xcrun swiftc OneClick.swift -o "$app/Contents/MacOS/VIPStart"',
            self.install_script,
        )
        self.assertIn("plutil -insert LSUIElement -bool YES", self.install_script)
        # Ensure @main is not used with top-level code (single-file swiftc script mode)
        self.assertIsNone(re.search(r"^\s*@main\b", self.swift_source, re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
