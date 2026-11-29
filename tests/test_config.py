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

    def test_loads_complete_policy(self):
        temp, root = self.write(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev"]
branch_template = "issue/{issue}"

[focus]
branch_file = "build.yml"
kind = "cad-library-v1"

[save]
forbidden_prefixes = ["build/", ".cache/"]

[github]
integration_comment = "/merge"
"""
        )
        self.addCleanup(temp.cleanup)

        policy = load_policy(root)

        self.assertEqual(policy.default_base, "dev")
        self.assertEqual(policy.branch_for_issue(23), "issue/23")
        self.assertEqual(policy.issue_for_branch("issue/23"), 23)
        self.assertIsNone(policy.issue_for_branch("feature/23"))
        self.assertEqual(policy.focus_branch_file, "build.yml")
        self.assertEqual(policy.focus_kind, "cad-library-v1")
        self.assertEqual(
            policy.save_forbidden_prefixes,
            ("build/", ".cache/"),
        )
        self.assertEqual(policy.github_integration_comment, "/merge")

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

    def test_focus_path_must_stay_inside_repo(self):
        temp, root = self.write(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev"]
branch_template = "issue/{issue}"

[focus]
branch_file = "../build.yml"
kind = "cad-library-v1"
"""
        )
        self.addCleanup(temp.cleanup)

        with self.assertRaisesRegex(ConfigError, "inside the repository"):
            load_policy(root)

    def test_branch_template_requires_issue_placeholder(self):
        temp, root = self.write(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev"]
branch_template = "issue/work"
"""
        )
        self.addCleanup(temp.cleanup)

        with self.assertRaisesRegex(ConfigError, "exactly one"):
            load_policy(root)


if __name__ == "__main__":
    unittest.main()
