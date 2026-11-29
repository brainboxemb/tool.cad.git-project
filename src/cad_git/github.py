from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from typing import Any


class GitHubError(RuntimeError):
    pass


@dataclass(frozen=True)
class GitHubIssue:
    number: int
    title: str
    state: str


@dataclass(frozen=True)
class PullRequest:
    number: int
    url: str
    state: str
    base: str
    head: str
    mergeable: str
    comments: tuple[str, ...] = ()


@dataclass(frozen=True)
class PullRequestCheck:
    name: str
    bucket: str
    state: str


class GitHubCli:
    def __init__(self, root: Path):
        self.root = root

    def list_prs(self, branch: str) -> tuple[PullRequest, ...]:
        data = self._json(
            "pr",
            "list",
            "--head",
            branch,
            "--state",
            "all",
            "--limit",
            "20",
            "--json",
            "number,url,state,baseRefName,headRefName,mergeable",
        )
        if not isinstance(data, list):
            raise GitHubError("unexpected gh pr list response")
        return tuple(self._pull_request(item) for item in data)

    def issue(self, number: int) -> GitHubIssue:
        data = self._json(
            "issue",
            "view",
            str(number),
            "--json",
            "number,title,state",
        )
        if not isinstance(data, dict):
            raise GitHubError("unexpected gh issue view response")
        return GitHubIssue(
            number=int(data["number"]),
            title=str(data["title"]),
            state=str(data["state"]).upper(),
        )

    def create_pr(
        self,
        *,
        base: str,
        head: str,
        title: str,
        body: str,
    ) -> str:
        result = self._run(
            "pr",
            "create",
            "--base",
            base,
            "--head",
            head,
            "--title",
            title,
            "--body",
            body,
        )
        url = result.stdout.strip()
        if not url:
            raise GitHubError("gh pr create returned no pull request URL")
        return url.splitlines()[-1].strip()

    def pr(self, number: int) -> PullRequest:
        data = self._json(
            "pr",
            "view",
            str(number),
            "--json",
            "number,url,state,baseRefName,headRefName,mergeable,comments",
        )
        if not isinstance(data, dict):
            raise GitHubError("unexpected gh pr view response")
        return self._pull_request(data, include_comments=True)

    def checks(self, number: int) -> tuple[PullRequestCheck, ...]:
        result = self._run(
            "pr",
            "checks",
            str(number),
            "--json",
            "name,bucket,state,workflow",
            check=False,
        )
        if result.returncode not in {0, 1, 8}:
            self._raise(result)
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            self._raise(result, fallback="gh pr checks returned invalid JSON")
            raise AssertionError from exc
        if not isinstance(data, list):
            raise GitHubError("unexpected gh pr checks response")
        return tuple(
            PullRequestCheck(
                name=str(item["name"]),
                bucket=str(item["bucket"]).lower(),
                state=str(item["state"]),
            )
            for item in data
        )

    def comment(self, number: int, body: str) -> None:
        self._run(
            "pr",
            "comment",
            str(number),
            "--body",
            body,
        )

    def _pull_request(
        self,
        data: dict[str, Any],
        *,
        include_comments: bool = False,
    ) -> PullRequest:
        comments: tuple[str, ...] = ()
        if include_comments:
            raw_comments = data.get("comments") or []
            comments = tuple(
                str(item.get("body", ""))
                for item in raw_comments
                if isinstance(item, dict)
            )
        return PullRequest(
            number=int(data["number"]),
            url=str(data["url"]),
            state=str(data["state"]).upper(),
            base=str(data["baseRefName"]),
            head=str(data["headRefName"]),
            mergeable=str(data.get("mergeable", "UNKNOWN")).upper(),
            comments=comments,
        )

    def _json(self, *args: str) -> Any:
        result = self._run(*args)
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise GitHubError("GitHub CLI returned invalid JSON") from exc

    def _run(
        self,
        *args: str,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        command = ["gh", *args]
        try:
            result = subprocess.run(
                command,
                cwd=self.root,
                text=True,
                capture_output=True,
            )
        except FileNotFoundError as exc:
            raise GitHubError(
                "GitHub CLI 'gh' is required for pr/finish; install it "
                "and authenticate with 'gh auth login'"
            ) from exc
        if check and result.returncode != 0:
            self._raise(result)
        return result

    def _raise(
        self,
        result: subprocess.CompletedProcess[str],
        *,
        fallback: str = "GitHub CLI command failed",
    ) -> None:
        detail = result.stderr.strip() or result.stdout.strip() or fallback
        raise GitHubError(detail)
