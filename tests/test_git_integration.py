from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import tempfile
import unittest

from cad_git.cli import main


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        check=True,
        text=True,
        capture_output=True,
    )


class GitIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.remote = root / "remote.git"
        self.seed = root / "seed"
        self.work = root / "work"

        subprocess.run(
            ["git", "init", "--bare", str(self.remote)],
            check=True,
            text=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "init", str(self.seed)],
            check=True,
            text=True,
            capture_output=True,
        )
        git(self.seed, "config", "user.email", "test@example.com")
        git(self.seed, "config", "user.name", "CAD Git tests")

        (self.seed / "cad-git.toml").write_text(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev", "exp"]
branch_template = "issue/{issue}"
remote = "origin"

[focus]
branch_file = "build.yml"
""",
            encoding="utf-8",
        )
        (self.seed / "build.yml").write_text(
            "schema: 1\nbranch: issue/old\n",
            encoding="utf-8",
        )

        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "initial")
        git(self.seed, "branch", "-M", "main")
        git(self.seed, "remote", "add", "origin", str(self.remote))
        git(self.seed, "push", "-u", "origin", "main")
        git(self.seed, "switch", "-c", "dev")
        git(self.seed, "push", "-u", "origin", "dev")

        subprocess.run(
            [
                "git",
                "clone",
                "-b",
                "main",
                str(self.remote),
                str(self.work),
            ],
            check=True,
            text=True,
            capture_output=True,
        )

    def test_status_is_read_only_and_reports_inactive_focus(self):
        before = git(self.work, "rev-parse", "HEAD").stdout.strip()
        output = StringIO()

        with redirect_stdout(output):
            result = main(["--repo", str(self.work), "status"])

        after = git(self.work, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(result, 0)
        self.assertEqual(before, after)
        self.assertIn("Branch: main", output.getvalue())
        self.assertIn(
            "focused selection is inactive",
            output.getvalue(),
        )

    def test_start_fast_forwards_base_and_creates_issue_branch(self):
        output = StringIO()

        with redirect_stdout(output):
            result = main(
                ["--repo", str(self.work), "start", "42"]
            )

        branch = git(
            self.work,
            "branch",
            "--show-current",
        ).stdout.strip()
        self.assertEqual(result, 0)
        self.assertEqual(branch, "issue/42")
        self.assertIn("Base: dev", output.getvalue())
        self.assertIn("leave it inactive", output.getvalue())

    def test_start_refuses_dirty_worktree(self):
        (self.work / "local.txt").write_text(
            "unsaved",
            encoding="utf-8",
        )

        result = main(
            ["--repo", str(self.work), "start", "42"]
        )

        self.assertEqual(result, 2)
        branch = git(
            self.work,
            "branch",
            "--show-current",
        ).stdout.strip()
        self.assertEqual(branch, "main")


if __name__ == "__main__":
    unittest.main()
