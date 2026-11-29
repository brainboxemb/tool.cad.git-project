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
kind = "cad-library-v1"

[save]
forbidden_prefixes = ["build/", ".cache/"]
""",
            encoding="utf-8",
        )
        (self.seed / "build.yml").write_text(
            "schema: 1\nbranch: issue/old\n",
            encoding="utf-8",
        )
        (self.seed / "modules" / "ci").mkdir(parents=True)
        (self.seed / "modules" / "ci" / "ci.yml").write_text(
            "schema: 1\n",
            encoding="utf-8",
        )
        (self.seed / "models" / "simple-box").mkdir(parents=True)
        (self.seed / "models" / "simple-box" / "ci.yml").write_text(
            "schema: 1\n",
            encoding="utf-8",
        )
        (self.seed / "api-probes" / "sketch-cut").mkdir(parents=True)
        (self.seed / "api-probes" / "sketch-cut" / "probe.yml").write_text(
            "schema: 1\n",
            encoding="utf-8",
        )
        (self.seed / "cadlib" / "tests" / "ir").mkdir(parents=True)
        (self.seed / "cadlib" / "tests" / "ir" / "test_nodes.py").write_text(
            "# fixture\n",
            encoding="utf-8",
        )

        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "initial")
        git(self.seed, "branch", "-M", "main")
        git(self.seed, "remote", "add", "origin", str(self.remote))
        git(self.seed, "push", "-u", "origin", "main")
        git(self.seed, "switch", "-c", "dev")
        git(self.seed, "push", "-u", "origin", "dev")
        git(self.seed, "switch", "-c", "exp")
        git(self.seed, "push", "-u", "origin", "exp")

        subprocess.run(
            ["git", "clone", "-b", "main", str(self.remote), str(self.work)],
            check=True,
            text=True,
            capture_output=True,
        )
        git(self.work, "config", "user.email", "test@example.com")
        git(self.work, "config", "user.name", "CAD Git tests")

    def test_status_is_read_only_and_reports_inactive_focus(self):
        before = git(self.work, "rev-parse", "HEAD").stdout.strip()
        output = StringIO()
        with redirect_stdout(output):
            result = main(["--repo", str(self.work), "status"])
        after = git(self.work, "rev-parse", "HEAD").stdout.strip()

        self.assertEqual(result, 0)
        self.assertEqual(before, after)
        self.assertIn("Branch: main", output.getvalue())
        self.assertIn("focused selection is inactive", output.getvalue())

    def test_start_focus_save_publishes_branch(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(
                main(["--repo", str(self.work), "start", "42"]),
                0,
            )
            self.assertEqual(
                main(
                    [
                        "--repo",
                        str(self.work),
                        "focus",
                        "--module",
                        "ci",
                    ]
                ),
                0,
            )

        (self.work / "notes.txt").write_text(
            "saved work\n",
            encoding="utf-8",
        )
        output = StringIO()
        with redirect_stdout(output):
            result = main(
                [
                    "--repo",
                    str(self.work),
                    "save",
                    "test: save issue 42",
                ]
            )

        self.assertEqual(result, 0)
        self.assertIn("build.yml", output.getvalue())
        self.assertIn("notes.txt", output.getvalue())
        self.assertIn("Created commit.", output.getvalue())
        self.assertEqual(
            git(self.work, "status", "--porcelain").stdout.strip(),
            "",
        )
        self.assertEqual(
            git(
                self.work,
                "rev-parse",
                "--abbrev-ref",
                "--symbolic-full-name",
                "@{u}",
            ).stdout.strip(),
            "origin/issue/42",
        )
        self.assertEqual(
            git(
                self.work,
                "log",
                "-1",
                "--format=%s",
            ).stdout.strip(),
            "test: save issue 42",
        )
        remote_head = subprocess.run(
            [
                "git",
                "--git-dir",
                str(self.remote),
                "rev-parse",
                "refs/heads/issue/42",
            ],
            check=True,
            text=True,
            capture_output=True,
        ).stdout.strip()
        self.assertEqual(remote_head, git(self.work, "rev-parse", "HEAD").stdout.strip())

    def test_save_refuses_visible_generated_path(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(
                main(["--repo", str(self.work), "start", "42"]),
                0,
            )
        (self.work / "build").mkdir()
        (self.work / "build" / "output.txt").write_text(
            "generated\n",
            encoding="utf-8",
        )

        error = StringIO()
        with redirect_stderr(error):
            result = main(
                [
                    "--repo",
                    str(self.work),
                    "save",
                    "bad generated work",
                ]
            )

        self.assertEqual(result, 2)
        self.assertIn("forbidden", error.getvalue())
        self.assertFalse(
            subprocess.run(
                [
                    "git",
                    "--git-dir",
                    str(self.remote),
                    "show-ref",
                    "--verify",
                    "--quiet",
                    "refs/heads/issue/42",
                ]
            ).returncode
            == 0
        )

    def test_start_refuses_dirty_worktree(self):
        (self.work / "local.txt").write_text(
            "unsaved",
            encoding="utf-8",
        )

        error = StringIO()
        with redirect_stderr(error):
            result = main(["--repo", str(self.work), "start", "42"])

        self.assertEqual(result, 2)
        self.assertEqual(
            git(self.work, "branch", "--show-current").stdout.strip(),
            "main",
        )
        self.assertIn("local changes", error.getvalue())


if __name__ == "__main__":
    unittest.main()
