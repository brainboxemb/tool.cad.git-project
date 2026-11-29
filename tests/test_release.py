from pathlib import Path
import subprocess
import tempfile
import unittest

from cad_git.release import (
    ReleaseError,
    parse_release_command,
    release,
)


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=True,
    )


class ReleaseTests(unittest.TestCase):
    def test_command_is_exact_and_stable(self):
        plan = parse_release_command("/release v1.2.3")

        self.assertEqual(plan.version, "1.2.3")
        self.assertEqual(plan.tag, "v1.2.3")

        with self.assertRaisesRegex(ReleaseError, "exactly"):
            parse_release_command("/release v1.2.3 extra")

    def test_version_must_match_project(self):
        remote, _, work = self._fixture()

        with self.assertRaisesRegex(ReleaseError, "project version"):
            release(work, "/release v0.1.1")

        self.assertFalse(self._remote_tag_exists(remote, "v0.1.1"))

    def test_release_creates_annotated_tag_and_is_idempotent(self):
        remote, _, work = self._fixture()

        first = release(work, "/release v0.1.0")
        second = release(work, "/release v0.1.0")

        self.assertTrue(first.created)
        self.assertFalse(second.created)
        self.assertEqual(first.commit, second.commit)
        self.assertEqual(
            self._remote_tag_target(remote, "v0.1.0"),
            git(work, "rev-parse", "HEAD").stdout.strip(),
        )
        tag_type = subprocess.run(
            [
                "git",
                "--git-dir",
                str(remote),
                "cat-file",
                "-t",
                "refs/tags/v0.1.0",
            ],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
        self.assertEqual(tag_type, "tag")

    def test_stale_checkout_is_refused(self):
        remote, seed, work = self._fixture()

        (seed / "new.txt").write_text("new main\n", encoding="utf-8")
        git(seed, "add", ".")
        git(seed, "commit", "-m", "advance main")
        git(seed, "push")

        with self.assertRaisesRegex(ReleaseError, "current remote main"):
            release(work, "/release v0.1.0")

        self.assertFalse(self._remote_tag_exists(remote, "v0.1.0"))

    def _fixture(self) -> tuple[Path, Path, Path]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        remote = root / "remote.git"
        seed = root / "seed"
        work = root / "work"

        subprocess.run(
            ["git", "init", "--bare", str(remote)],
            text=True,
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["git", "init", str(seed)],
            text=True,
            capture_output=True,
            check=True,
        )
        git(seed, "config", "user.email", "test@example.com")
        git(seed, "config", "user.name", "Release tests")
        (seed / "pyproject.toml").write_text(
            """[project]
name = "release-fixture"
version = "0.1.0"
""",
            encoding="utf-8",
        )
        git(seed, "add", ".")
        git(seed, "commit", "-m", "initial")
        git(seed, "branch", "-M", "main")
        git(seed, "remote", "add", "origin", str(remote))
        git(seed, "push", "-u", "origin", "main")

        subprocess.run(
            ["git", "clone", "-b", "main", str(remote), str(work)],
            text=True,
            capture_output=True,
            check=True,
        )
        return remote, seed, work

    def _remote_tag_exists(self, remote: Path, tag: str) -> bool:
        result = subprocess.run(
            [
                "git",
                "--git-dir",
                str(remote),
                "show-ref",
                "--verify",
                "--quiet",
                f"refs/tags/{tag}",
            ]
        )
        return result.returncode == 0

    def _remote_tag_target(self, remote: Path, tag: str) -> str:
        return subprocess.run(
            [
                "git",
                "--git-dir",
                str(remote),
                "rev-list",
                "-n",
                "1",
                tag,
            ],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()


if __name__ == "__main__":
    unittest.main()
