from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.check_repository_safety import scan_tracked_files


class RepositorySafetyTests(unittest.TestCase):
    def test_safe_public_files_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / ".env.example").write_text("CAREON_TOKEN=\n", encoding="utf-8")
            (root / "README.md").write_text("# public docs\n", encoding="utf-8")

            issues = scan_tracked_files(root, [".env.example", "README.md"])

        self.assertEqual([], issues)

    def test_private_paths_are_rejected_when_tracked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            paths = [".env", "docs/clinical/guide.md", ".codex/auth.json"]
            for relative_path in paths:
                path = root / relative_path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder", encoding="utf-8")

            issues = scan_tracked_files(root, paths)

        rejected_paths = {issue.path for issue in issues}
        self.assertEqual(set(paths), rejected_paths)

    def test_secret_like_content_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            path = root / "config.txt"
            private_key_marker = "-----BEGIN " + "PRIVATE KEY-----"
            path.write_text(
                f"{private_key_marker}\nsynthetic-test-material\n",
                encoding="utf-8",
            )

            issues = scan_tracked_files(root, ["config.txt"])

        self.assertTrue(any("secret-like" in issue.reason for issue in issues))

    def test_path_outside_repository_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)

            issues = scan_tracked_files(root, ["../outside.txt"])

        self.assertTrue(any("outside" in issue.reason for issue in issues))


if __name__ == "__main__":
    unittest.main()
