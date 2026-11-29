from pathlib import Path
import tempfile
import unittest

from cad_git.config import ConfigError, load_policy


class ConfigTests(unittest.TestCase):
    def write(self, text: str):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        (root / "cad-git.toml").write_text(text, encoding="utf-8")
        return temp, root

    def test_loads_minimal_policy(self):
        temp, root = self.write(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev"]
branch_template = "issue/{issue}"
"""
        )
        self.addCleanup(temp.cleanup)

        policy = load_policy(root)

        self.assertEqual(policy.default_base, "dev")
        self.assertEqual(policy.branch_for_issue(23), "issue/23")

    def test_default_base_must_be_permanent(self):
        temp, root = self.write(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main"]
branch_template = "issue/{issue}"
"""
        )
        self.addCleanup(temp.cleanup)

        with self.assertRaisesRegex(ConfigError, "default_base"):
            load_policy(root)


if __name__ == "__main__":
    unittest.main()
