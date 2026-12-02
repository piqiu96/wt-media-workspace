"""Preview or open one pull request per changed managed repository."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

from scripts.lib.change_metadata import ChangeMetadata
from scripts.lib.worktrees import UPSTREAM, WORKSPACE, WTError, git, managed_paths


@dataclass(frozen=True)
class PullRequest:
    path: Path
    repository: str
    branch: str
    head: str
    base: str

    def checked_url(self, response: object) -> str:
        if not isinstance(response, dict) or response.get("state") != "open":
            raise WTError(f"{self.repository}: expected an open PR")
        for key, ref, sha in (("head", self.branch, self.head), ("base", "main", self.base)):
            row = response.get(key)
            if not isinstance(row, dict) or not isinstance(row.get("repo"), dict):
                raise WTError(f"{self.repository}: missing PR {key} identity")
            if (str(row["repo"].get("full_name")).lower() != self.repository.lower()
                    or row.get("ref") != ref or row.get("sha") != sha):
                raise WTError(f"{self.repository}: PR {key} differs from preflight; inspect before retry")
        url = response.get("html_url")
        if not isinstance(url, str) or not re.fullmatch(
                rf"https://github\.com/{re.escape(self.repository)}/pull/[1-9][0-9]*", url, re.I):
            raise WTError(f"{self.repository}: missing or unexpected PR URL")
        return url

    def api(self, endpoint: str, fds: tuple[int, ...], payload: dict | None = None):
        args = ["gh", "api", f"repos/{self.repository}/pulls{endpoint}", "--hostname", "github.com"]
        if payload is not None:
            args.extend(("--method", "POST", "--input", "-"))
        try:
            result = subprocess.run(args, cwd=self.path, input=json.dumps(payload) if payload else None,
                                    text=True, capture_output=True, timeout=60, pass_fds=fds)
        except subprocess.TimeoutExpired as exc:
            raise WTError(f"{self.repository}: PR request timed out; rerun to reconcile") from exc
        if result.returncode:
            raise WTError(f"{self.repository}: {result.stderr.strip() or 'PR request failed'}")
        return json.loads(result.stdout)

    def existing(self, fds: tuple[int, ...]) -> str | None:
        owner = self.repository.split("/")[0]
        query = urlencode({"state": "open", "base": "main", "head": f"{owner}:{self.branch}"})
        matches = self.api("?" + query, fds)
        if not isinstance(matches, list) or len(matches) > 1:
            raise WTError(f"{self.repository}: ambiguous PR lookup")
        return self.checked_url(matches[0]) if matches else None


def cmd_pr(change: ChangeMetadata, plan: bool, root: Path, fds: tuple[int, ...]) -> None:
    paths = managed_paths(root, change.change_id)
    branch = f"chg/{change.change_id}"
    pending: list[tuple[PullRequest, str | None]] = []
    for name in sorted(paths, key=lambda name: (name != WORKSPACE, name)):
        path = paths[name]
        origin = git(path, "config", "--get", "remote.origin.url")
        match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                             rf"([A-Za-z0-9-]+/{re.escape(name)})(?:\.git)?/?", origin, re.I)
        if not match:
            raise WTError(f"{name}: origin must identify the mapped GitHub repository")
        if git(path, "status", "--porcelain", "--untracked-files=normal"):
            raise WTError(f"{name}: uncommitted work; review the worktree before PR")
        head = git(path, "rev-parse", "HEAD")
        base = git(path, "rev-parse", UPSTREAM)
        ancestor = git(path, "merge-base", base, head)
        changed = git(path, "rev-parse", f"{ancestor}^{{tree}}") != git(path, "rev-parse", "HEAD^{tree}")
        if not plan:
            refs = git(path, "ls-remote", "--heads", "origin", "refs/heads/main", f"refs/heads/{branch}")
            remote = {ref: sha for sha, ref in (line.split() for line in refs.splitlines())}
            if remote.get("refs/heads/main") != base:
                raise WTError(f"{name}: origin/main changed; refresh its tracking ref and review")
            remote_head = remote.get(f"refs/heads/{branch}")
            if (changed or remote_head is not None) and remote_head != head:
                raise WTError(f"{name}: remote head differs from {head}; check the pushed CHG branch")
        action = "create or reuse draft PR" if changed else "skip (no diff)"
        print(f"{match[1]}: {branch}@{head} -> main@{base}: {action}", flush=True)
        if changed and not plan:
            request = PullRequest(path, match[1], branch, head, base)
            pending.append((request, request.existing(fds)))
    for request, url in pending:
        if url:
            if request.existing(fds) != url:
                raise WTError(f"{request.repository}: PR changed during preflight; inspect before retry")
            print(f"{request.repository}: reuse {url}", flush=True)
            continue
        response = request.api("", fds, {
            "head": branch, "base": "main", "draft": True,
            "title": f"{change.change_id} {change.title}"[:256],
            "body": f"{change.change_id}\n\nRepository: {request.repository}\nHead: {request.head}",
        })
        url = request.checked_url(response)
        if response.get("draft") is not True:
            raise WTError(f"{request.repository}: created PR {url} was not returned as draft")
        print(f"{request.repository}: created {url}", flush=True)
