from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import tempfile
import unittest

from cad_git.cli import main


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=True,
    )


class RecoveryIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.remote = root / "remote.git"
        self.seed = root / "seed"
        self.work = root / "work"

        subprocess.run(
            ["git", "init", "--bare", str(self.remote)],
            text=True,
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["git", "init", str(self.seed)],
            text=True,
            capture_output=True,
            check=True,
        )
        git(self.seed, "config", "user.email", "test@example.com")
        git(self.seed, "config", "user.name", "CAD Git recovery tests")

        (self.seed / "cad-git.toml").write_text(
            """schema_version = 1
[work]
default_base = "dev"
permanent_branches = ["main", "dev", "exp"]
branch_template = "issue/{issue}"
remote = "origin"
""",
            encoding="utf-8",
        )
        (self.seed / "source.txt").write_text(
            "base\n",
            encoding="utf-8",
        )
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "initial")
        git(self.seed, "branch", "-M", "main")
        git(self.seed, "remote", "add", "origin", str(self.remote))
        git(self.seed, "push", "-u", "origin", "main")

        git(self.seed, "switch", "-c", "dev")
        (self.seed / "dev-only.txt").write_text(
            "new dev base\n",
            encoding="utf-8",
        )
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "dev baseline")
        git(self.seed, "push", "-u", "origin", "dev")

        git(self.seed, "switch", "-c", "exp")
        git(self.seed, "push", "-u", "origin", "exp")

        subprocess.run(
            ["git", "clone", "-b", "main", str(self.remote), str(self.work)],
            text=True,
            capture_output=True,
            check=True,
        )
        git(self.work, "config", "user.email", "test@example.com")
        git(self.work, "config", "user.name", "CAD Git recovery tests")

    def test_dirty_main_work_moves_to_issue_from_updated_dev(self):
        (self.work / "source.txt").write_text(
            "accidental edit\n",
            encoding="utf-8",
        )
        (self.work / "new.txt").write_text(
            "untracked work\n",
            encoding="utf-8",
        )

        output = StringIO()
        with redirect_stdout(output):
            result = main(
                [
                    "--repo",
                    str(self.work),
                    "recover",
                    "--issue",
                    "42",
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            git(self.work, "branch", "--show-current").stdout.strip(),
            "issue/42",
        )
        self.assertTrue((self.work / "dev-only.txt").is_file())
        self.assertEqual(
            (self.work / "source.txt").read_text(encoding="utf-8"),
            "accidental edit\n",
        )
        self.assertEqual(
            (self.work / "new.txt").read_text(encoding="utf-8"),
            "untracked work\n",
        )
        self.assertEqual(
            git(self.work, "stash", "list", "--format=%H").stdout.strip(),
            "",
        )
        self.assertIn("Recovered work onto issue/42", output.getvalue())

    def test_existing_target_refuses_without_touching_work(self):
        git(self.work, "branch", "issue/42")
        (self.work / "source.txt").write_text(
            "must stay here\n",
            encoding="utf-8",
        )

        error = StringIO()
        with redirect_stderr(error):
            result = main(
                [
                    "--repo",
                    str(self.work),
                    "recover",
                    "--issue",
                    "42",
                ]
            )

        self.assertEqual(result, 2)
        self.assertEqual(
            git(self.work, "branch", "--show-current").stdout.strip(),
            "main",
        )
        self.assertEqual(
            (self.work / "source.txt").read_text(encoding="utf-8"),
            "must stay here\n",
        )
        self.assertEqual(
            git(self.work, "stash", "list", "--format=%H").stdout.strip(),
            "",
        )

    def test_clean_behind_branch_fast_forwards(self):
        git(self.seed, "switch", "dev")
        git(self.seed, "switch", "-c", "issue/50")
        git(self.seed, "push", "-u", "origin", "issue/50")

        git(self.work, "fetch", "origin")
        git(self.work, "switch", "-c", "issue/50", "--track", "origin/issue/50")
        old_head = git(self.work, "rev-parse", "HEAD").stdout.strip()

        (self.seed / "remote-update.txt").write_text(
            "remote update\n",
            encoding="utf-8",
        )
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "remote update")
        git(self.seed, "push")

        output = StringIO()
        with redirect_stdout(output):
            result = main(["--repo", str(self.work), "recover"])

        self.assertEqual(result, 0)
        new_head = git(self.work, "rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(old_head, new_head)
        self.assertEqual(
            new_head,
            git(self.work, "rev-parse", "origin/issue/50").stdout.strip(),
        )
        self.assertIn("Fast-forwarded issue/50", output.getvalue())

    def test_diverged_branch_is_refused(self):
        git(self.seed, "switch", "dev")
        git(self.seed, "switch", "-c", "issue/60")
        git(self.seed, "push", "-u", "origin", "issue/60")

        git(self.work, "fetch", "origin")
        git(self.work, "switch", "-c", "issue/60", "--track", "origin/issue/60")

        (self.work / "local.txt").write_text("local\n", encoding="utf-8")
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", "local commit")

        (self.seed / "remote.txt").write_text("remote\n", encoding="utf-8")
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "remote commit")
        git(self.seed, "push")

        before = git(self.work, "rev-parse", "HEAD").stdout.strip()
        error = StringIO()
        with redirect_stderr(error):
            result = main(["--repo", str(self.work), "recover"])

        self.assertEqual(result, 2)
        self.assertEqual(
            git(self.work, "rev-parse", "HEAD").stdout.strip(),
            before,
        )
        self.assertIn("diverged", error.getvalue())


if __name__ == "__main__":
    unittest.main()
