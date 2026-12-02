"""Preview, open or reuse the selected repository's CHG pull request."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

from scripts.lib.change_metadata import ChangeMetadata
from scripts.lib.worktrees import (
    UPSTREAM, WTError, authorized_names, git, git_result, manifest, manifest_paths, tree_head,
)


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
        except FileNotFoundError as exc:
            raise WTError("gh is unavailable; install GitHub CLI and run gh auth status") from exc
        if result.returncode:
            raise WTError(f"{self.repository}: {result.stderr.strip() or 'PR request failed'}; "
                          "check gh auth status and repository access, then retry")
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise WTError(f"{self.repository}: invalid GitHub response; check gh connectivity and retry") from exc

    def existing(self, fds: tuple[int, ...]) -> str | None:
        owner = self.repository.split("/")[0]
        query = urlencode({"state": "open", "base": "main", "head": f"{owner}:{self.branch}"})
        matches = self.api("?" + query, fds)
        if not isinstance(matches, list) or len(matches) > 1:
            raise WTError(f"{self.repository}: ambiguous PR lookup")
        return self.checked_url(matches[0]) if matches else None


def cmd_pr(change: ChangeMetadata, name: str, plan: bool, root: Path, fds: tuple[int, ...]) -> None:
    if name not in change.affected_repos:
        raise WTError(f"{name} is outside delivery scope; choose from {', '.join(change.affected_repos)}")
    data = manifest(root, change.change_id)
    if not data or data["phase"] != "ready":
        raise WTError(f"{change.change_id}: worktrees not ready; run wt chg start {change.change_id}")
    if set(data["repositories"]) != authorized_names(change):
        raise WTError("registered repository scope differs from the CHG; inspect its receipt")
    path = manifest_paths(root, change.change_id, data, name)[name]
    if not path.is_dir():
        raise WTError(f"{name}: missing worktree at {path}; inspect git worktree list")
    head = tree_head(path, data["repositories"][name], change.change_id)
    branch = git(path, "symbolic-ref", "--short", "HEAD")
    origin = git(path, "config", "--get", "remote.origin.url")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         rf"([A-Za-z0-9-]+/{re.escape(name)})(?:\.git)?/?", origin, re.I)
    if not match:
        raise WTError(f"{name}: check git remote -v; origin must identify the mapped GitHub repository")
    if git(path, "status", "--porcelain", "--untracked-files=normal"):
        raise WTError(f"{name}: uncommitted work; review git status and commit the intended changes")
    base = git(path, "rev-parse", UPSTREAM)
    ancestor = git(path, "merge-base", base, head)
    changed = git(path, "rev-parse", f"{ancestor}^{{tree}}") != git(path, "rev-parse", f"{head}^{{tree}}")
    print(f"{match[1]}: {branch}@{head} -> main@{base}: "
          f"{'create or reuse PR' if changed else 'skip (no diff)'}", flush=True)
    if plan:
        return
    refs = git(path, "ls-remote", "--heads", "origin", "refs/heads/main", f"refs/heads/{branch}")
    remote = {ref: sha for sha, ref in (line.split() for line in refs.splitlines())}
    if remote.get("refs/heads/main") != base:
        raise WTError(f"{name}: origin/main changed; git fetch origin main and review before retrying")
    remote_head = remote.get(f"refs/heads/{branch}")
    if remote_head is None:
        raise WTError(f"{name}: remote branch missing; run git push -u origin {branch}")
    if remote_head != head:
        if git_result(path, "merge-base", "--is-ancestor", remote_head, head).returncode == 0:
            raise WTError(f"{name}: remote head is behind; run git push origin {branch}")
        raise WTError(f"{name}: remote head {remote_head} differs from {head}; fetch and compare both tips, "
                      f"then git push origin {branch} after reconciling")
    request = PullRequest(path, match[1], branch, head, base)
    url = request.existing(fds)
    if url:
        if request.existing(fds) != url:
            raise WTError(f"{name}: PR changed during preflight; inspect before retry")
        print(f"{name}: reuse {url}")
    elif changed:
        response = request.api("", fds, {
            "head": branch, "base": "main", "draft": False,
            "title": f"{change.change_id} {change.title}"[:256],
            "body": f"{change.change_id}\n\nRepository: {request.repository}",
        })
        url = request.checked_url(response)
        if response.get("draft") is not False:
            raise WTError(f"{name}: inspect PR {url}; GitHub did not confirm ready for review")
        print(f"{name}: created {url}")
