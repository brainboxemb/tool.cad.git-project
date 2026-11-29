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

    def test_start_then_focus_writes_complete_selection(self):
        output = StringIO()
        with redirect_stdout(output):
            result = main(
                ["--repo", str(self.work), "start", "42"]
            )
        self.assertEqual(result, 0)

        output = StringIO()
        with redirect_stdout(output):
            result = main(
                [
                    "--repo",
                    str(self.work),
                    "focus",
                    "--module",
                    "ci",
                    "--library-test",
                    "ir/test_nodes.py",
                    "--model",
                    "simple-box",
                    "--api-probe",
                    "sketch-cut",
                ]
            )
        self.assertEqual(result, 0)

        self.assertEqual(
            (self.work / "build.yml").read_text(encoding="utf-8"),
            """schema: 1
branch: issue/42
modules: ["ci"]
library: true
library_tests: ["ir/test_nodes.py"]
models: ["simple-box"]
api_probes: ["sketch-cut"]
tasks: [test]
""",
        )

        output = StringIO()
        with redirect_stdout(output):
            result = main(["--repo", str(self.work), "status"])
        self.assertEqual(result, 0)
        self.assertIn("targets this branch", output.getvalue())

    def test_focus_refuses_dirty_focus_file(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(
                main(["--repo", str(self.work), "start", "42"]),
                0,
            )
        (self.work / "build.yml").write_text(
            "manual local edit\n",
            encoding="utf-8",
        )

        error = StringIO()
        with redirect_stderr(error):
            result = main(
                ["--repo", str(self.work), "focus", "--module", "ci"]
            )

        self.assertEqual(result, 2)
        self.assertIn("already has local changes", error.getvalue())
        self.assertEqual(
            (self.work / "build.yml").read_text(encoding="utf-8"),
            "manual local edit\n",
        )

    def test_start_refuses_dirty_worktree(self):
        (self.work / "local.txt").write_text(
            "unsaved",
            encoding="utf-8",
        )

        error = StringIO()
        with redirect_stderr(error):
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
        self.assertIn("local changes", error.getvalue())


if __name__ == "__main__":
    unittest.main()
