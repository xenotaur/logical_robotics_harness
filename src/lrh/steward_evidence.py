"""Read-only, per-session evidence for the session steward.

``lrh steward evidence`` gathers the mechanical facts a steward needs to
triage a session (``PROP-LRH-SESSION-STEWARD`` Decisions 1 and 7), without
waking the session and without judging it:

- the repository, resolved from the session folder's ``origin`` URL;
- the PR, matched by head branch *within that repository only* (the pilot's
  one evidence error was a PR looked up by number in the wrong repository);
- merge state, and the PR's execution records on the default branch;
- worktree dirt, and whether the worktree is still on the reported branch;
- whether the branch's content is on the default branch.

Inspecting another session's checkout must not change it. Every git call
sets ``GIT_OPTIONAL_LOCKS=0`` (so ``git status`` never rewrites the index)
and ``GIT_TERMINAL_PROMPT=0``. The only write is the optional ``git fetch``,
run with an explicit ``refs/heads/*:refs/remotes/origin/*`` refspec, an
empty ``--refmap``, ``--no-tags``, ``--no-prune``, no submodule recursion,
no ``FETCH_HEAD`` and no maintenance; it moves only ``origin/*``
remote-tracking refs and writes fetched objects, and ``--no-fetch`` skips
it. The merge check below writes its trees to a throwaway object directory.
"""

from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import re
import subprocess
import tempfile
import typing

from lrh.integrations.github import gh_client, pr_ref

GhRunner = typing.Callable[[list[str]], object]

PR_FIELDS = "number,url,state,mergedAt,mergeCommit,baseRefName,headRefName,headRefOid"
GIT_TIMEOUT_SECONDS = 60
FETCH_TIMEOUT_SECONDS = 120

_GITHUB_REMOTE_RES = (
    re.compile(
        r"^https?://(?:[^@/]+@)?github\.com/(?P<repo>[^/]+/[^/]+?)(?:\.git)?/?$"
    ),
    re.compile(r"^(?:ssh://)?git@github\.com[:/](?P<repo>[^/]+/[^/]+?)(?:\.git)?/?$"),
)
_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_GH_CATEGORY_RE = re.compile(r"^gh command failed \((?P<category>[a-z]+)\)")


class EvidenceError(Exception):
    """A usage or input error (exit 2), as opposed to a per-entry finding."""


@dataclasses.dataclass(frozen=True)
class EvidenceRequest:
    folder: str
    branch: str
    session_id: str | None = None
    repository: str | None = None
    pr: str | None = None


def parse_github_remote(url: str) -> str | None:
    """Return ``owner/name`` for a GitHub HTTPS or SSH remote URL, else None."""
    text = url.strip()
    for pattern in _GITHUB_REMOTE_RES:
        match = pattern.match(text)
        if match:
            return match.group("repo")
    return None


def normalize_repository(text: str) -> str:
    value = text.strip()
    if not _REPOSITORY_RE.match(value):
        raise EvidenceError(f"invalid repository {text!r}; expected owner/name")
    return value


def load_requests(path: str | pathlib.Path) -> list[EvidenceRequest]:
    """Read an ``--input`` file: a JSON list of {session_id, folder, branch}."""
    try:
        data = json.loads(pathlib.Path(path).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, RuntimeError) as err:
        raise EvidenceError(f"could not read input file {path}: {err}") from err
    except json.JSONDecodeError as err:
        raise EvidenceError(f"input file {path} is not valid JSON: {err}") from err
    if not isinstance(data, list):
        raise EvidenceError("input file must hold a JSON list of entries")
    requests = []
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise EvidenceError(f"entry {index} is not an object")
        folder, branch = entry.get("folder"), entry.get("branch")
        if not isinstance(folder, str) or not folder:
            raise EvidenceError(f"entry {index} needs a non-empty 'folder'")
        if not isinstance(branch, str) or not branch:
            raise EvidenceError(f"entry {index} needs a non-empty 'branch'")
        optional = {}
        for key in ("session_id", "repository", "pr"):
            value = entry.get(key)
            if value is not None and not isinstance(value, str):
                raise EvidenceError(f"entry {index}: '{key}' must be a string")
            optional[key] = value or None
        if optional["repository"]:
            normalize_repository(optional["repository"])
        requests.append(EvidenceRequest(folder=folder, branch=branch, **optional))
    return requests


def default_gh_runner(argv: list[str]) -> object:
    return gh_client.run_gh_json(argv)


def collect_batch(
    requests: typing.Sequence[EvidenceRequest],
    *,
    fetch: bool = True,
    gh: GhRunner | None = None,
) -> list[dict]:
    return [collect(request, fetch=fetch, gh=gh) for request in requests]


def collect(
    request: EvidenceRequest, *, fetch: bool = True, gh: GhRunner | None = None
) -> dict:
    """Gather evidence for one session. Failures are recorded, never raised."""
    try:
        return _Collector(request, fetch=fetch, gh=gh or default_gh_runner).run()
    except Exception as err:  # noqa: BLE001 - one entry must never abort a batch
        return {
            "session_id": request.session_id,
            "folder": request.folder,
            "branch": request.branch,
            "folder_status": "error",
            "errors": [
                {
                    "step": "collect",
                    "category": "internal",
                    "message": f"{type(err).__name__}: {err}",
                }
            ],
        }


class _GitFailure(Exception):
    def __init__(self, category: str, message: str) -> None:
        super().__init__(message)
        self.category = category


class _Collector:
    def __init__(self, request: EvidenceRequest, *, fetch: bool, gh: GhRunner):
        self.request = request
        self.fetch = fetch
        self.gh = gh
        self.folder = pathlib.Path(request.folder)
        try:
            self.folder = self.folder.expanduser()
        except RuntimeError:
            pass  # "~nouser/..." stays literal and is reported as missing
        self.errors: list[dict] = []
        self.default_branch: str | None = None

    # -- git -----------------------------------------------------------------

    def _git(
        self,
        *args: str,
        timeout: int = GIT_TIMEOUT_SECONDS,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
        env.update(extra_env or {})
        if "GIT_SSH_COMMAND" not in env and "GIT_SSH" not in env:
            # Never let ssh prompt for a passphrase or host key mid-sweep.
            env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
        try:
            return subprocess.run(
                ["git", "-C", str(self.folder), *args],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                timeout=timeout,
                stdin=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired as err:
            raise _GitFailure("timeout", f"git {args[0]} timed out") from err
        except OSError as err:
            raise _GitFailure("command", f"git could not be run: {err}") from err

    def _git_ok(self, *args: str) -> str | None:
        """Stdout of a git command that succeeded, else None."""
        result = self._git(*args)
        return result.stdout if result.returncode == 0 else None

    def _has_commit(self, oid: str) -> bool:
        return self._git("cat-file", "-e", f"{oid}^{{commit}}").returncode == 0

    def _record_error(self, step: str, category: str, message: str) -> None:
        self.errors.append({"step": step, "category": category, "message": message})

    # -- steps ---------------------------------------------------------------

    def run(self) -> dict:
        request = self.request
        folder_status = self._folder_status()
        result: dict = {
            "session_id": request.session_id,
            "folder": request.folder,
            "branch": request.branch,
            "folder_status": folder_status,
        }
        git_ok = folder_status == "ok"
        result["repository"] = self._step(
            "repository", lambda: self._repository(git_ok), True
        )
        repository = (result["repository"] or {}).get("name")
        result["fetched"] = bool(git_ok and self.fetch and self._fetch())
        result["pr"] = self._step("pr", lambda: self._pr(repository), True) or {
            "status": "error"
        }
        if git_ok:
            self._step("default_branch", self._resolve_default_branch, True)
        result["default_branch"] = self.default_branch
        result["records"] = self._step(
            "records", lambda: self._records(result["pr"]), git_ok
        )
        result["worktree"] = self._step("worktree", self._worktree, git_ok)
        result["branch_content"] = self._step(
            "branch_content", lambda: self._branch_content(result["pr"]), git_ok
        )
        result["errors"] = self.errors
        return result

    def _step(self, name: str, func: typing.Callable[[], dict | None], enabled: bool):
        if not enabled:
            return {"status": "not_checked"}
        try:
            return func()
        except _GitFailure as err:
            self._record_error(name, err.category, str(err))
            return {"status": "error"}
        except Exception as err:  # noqa: BLE001 - record, keep the other steps
            self._record_error(name, "internal", f"{type(err).__name__}: {err}")
            return {"status": "error"}

    def _folder_status(self) -> str:
        if not self.folder.exists():
            return "folder_missing"
        if not self.folder.is_dir():
            return "not_a_git_repo"
        try:
            inside = self._git("rev-parse", "--is-inside-work-tree")
        except _GitFailure as err:
            self._record_error("folder", err.category, str(err))
            return "not_a_git_repo"
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return "not_a_git_repo"
        return "ok"

    def _repository(self, git_ok: bool) -> dict:
        # The raw configured URL, not `git remote get-url`: url.*.insteadOf
        # rewrites must not change which repository the session belongs to.
        origin = (
            self._git_ok("config", "--get", "remote.origin.url") if git_ok else None
        )
        folder_repository = None
        if not git_ok:
            origin_status = "not_checked"
        elif origin is None or not origin.strip():
            origin_status = "no_origin"
        else:
            folder_repository = parse_github_remote(origin)
            origin_status = "ok" if folder_repository else "non_github_remote"
        override = self.request.repository
        if override:
            name = normalize_repository(override)
            mismatch = bool(
                folder_repository and folder_repository.lower() != name.lower()
            )
            source = "override"
        else:
            name, mismatch, source = folder_repository, False, "origin"
        return {
            "name": name,
            "source": source if name else None,
            "folder_repository": folder_repository,
            "origin_status": origin_status,
            "mismatch": mismatch,
        }

    def _fetch(self) -> bool:
        if self._git_ok("config", "--get", "remote.origin.url") is None:
            return False
        try:
            result = self._git(
                "fetch",
                "--quiet",
                "--no-auto-maintenance",
                "--no-write-commit-graph",
                "--no-write-fetch-head",
                "--no-tags",
                "--no-prune",
                "--recurse-submodules=no",
                # An empty refmap ignores remote.origin.fetch, so only the
                # explicit refspec below decides which refs move.
                "--refmap=",
                "origin",
                "+refs/heads/*:refs/remotes/origin/*",
                timeout=FETCH_TIMEOUT_SECONDS,
            )
        except _GitFailure as err:
            self._record_error("fetch", err.category, str(err))
            return False
        if result.returncode != 0:
            message = " ".join(result.stderr.split())[:400] or "git fetch failed"
            self._record_error("fetch", "git", message)
            return False
        return True

    def _gh(self, step: str, argv: list[str]) -> object | None:
        try:
            return self.gh(argv)
        except RuntimeError as err:
            match = _GH_CATEGORY_RE.match(str(err))
            category = match.group("category") if match else "command"
            self._record_error(step, category, str(err))
            return None

    def _pr(self, repository: str | None) -> dict:
        if not repository:
            return {"status": "not_checked", "reason": "no_repository"}
        if self.request.pr:
            return self._explicit_pr(repository, self.request.pr)
        payload = self._gh(
            "pr",
            [
                "pr",
                "list",
                "--repo",
                repository,
                "--head",
                self.request.branch,
                "--state",
                "all",
                "--limit",
                "100",
                "--json",
                PR_FIELDS,
            ],
        )
        if payload is None:
            return {"status": "error", "searched_repository": repository}
        if not isinstance(payload, list):
            self._record_error("pr", "command", "gh pr list did not return a list")
            return {"status": "error", "searched_repository": repository}
        candidates = [
            _summarize_pr(item)
            for item in payload
            if isinstance(item, dict)
            and item.get("headRefName") == self.request.branch
            and _url_repository(item.get("url")) == repository.lower()
        ]
        base = {"searched_repository": repository}
        if not candidates:
            foreign = sorted(
                {
                    str(item.get("url"))
                    for item in payload
                    if isinstance(item, dict)
                    and item.get("headRefName") == self.request.branch
                    and _url_repository(item.get("url")) != repository.lower()
                }
            )
            if foreign:
                # e.g. a renamed or transferred repository: gh followed a
                # redirect. Never matched, but say why.
                self._record_error(
                    "pr",
                    "repository_redirect",
                    "gh returned PRs outside " + repository + ": " + ", ".join(foreign),
                )
            return {"status": "no_pr", **base}
        if len(candidates) > 1:
            return {"status": "ambiguous_pr", **base, "candidates": candidates}
        return {"status": "matched", "source": "head_branch", **base, **candidates[0]}

    def _explicit_pr(self, repository: str, url: str) -> dict:
        base = {"searched_repository": repository}
        try:
            ref = pr_ref.parse_pull_request_url(url)
        except ValueError as err:
            self._record_error("pr", "input", str(err))
            return {"status": "refused", "reason": "invalid_pr_url", **base}
        if f"{ref.owner}/{ref.repo}".lower() != repository.lower():
            return {
                "status": "refused",
                "reason": "pr_repository_mismatch",
                "requested_pr": url,
                **base,
            }
        payload = self._gh("pr", ["pr", "view", url, "--json", PR_FIELDS])
        if not isinstance(payload, dict):
            if payload is not None:
                self._record_error(
                    "pr", "command", "gh pr view did not return an object"
                )
            return {"status": "error", **base}
        summary = _summarize_pr(payload)
        returned = _url_repository(summary["url"])
        if returned != repository.lower():
            self._record_error(
                "pr",
                "repository_redirect",
                f"gh returned {summary['url']!r}, not a PR in {repository}",
            )
            return {
                "status": "refused",
                "reason": "pr_repository_mismatch",
                "requested_pr": url,
                **base,
            }
        return {
            "status": "matched",
            "source": "explicit",
            **base,
            **summary,
            "head_mismatch": summary["head"] != self.request.branch,
        }

    def _resolve_default_branch(self) -> None:
        head = self._git_ok("symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
        if head and head.strip().startswith("origin/"):
            self.default_branch = head.strip()[len("origin/") :]
            return None
        for candidate in ("main", "master"):
            if self._git_ok(
                "rev-parse", "--verify", "-q", f"refs/remotes/origin/{candidate}"
            ):
                self.default_branch = candidate
                return None
        return None

    def _default_ref(self) -> str:
        return f"refs/remotes/origin/{self.default_branch}"

    def _records(self, pr: dict) -> dict:
        if not self.default_branch:
            return {"status": "default_branch_unknown"}
        ref = self._default_ref()
        listing = self._git_ok(
            "ls-tree",
            "-d",
            "--full-tree",
            "--name-only",
            ref,
            "--",
            "project/executions",
        )
        if not listing or not listing.strip():
            return {"status": "not_lrh_project", "ref": ref}
        if pr.get("status") != "matched" or not pr.get("url"):
            return {"status": "no_pr", "ref": ref, "items": []}
        grep = self._git(
            "grep",
            "--full-name",
            "-l",
            "-F",
            "-e",
            pr["url"],
            ref,
            "--",
            ":(top)project/executions",
        )
        if grep.returncode not in (0, 1):
            raise _GitFailure(
                "git", " ".join(grep.stderr.split())[:400] or "git grep failed"
            )
        items = []
        for line in grep.stdout.splitlines():
            path = line[len(ref) + 1 :] if line.startswith(f"{ref}:") else line
            fields = _frontmatter_fields(self._git_ok("show", f"{ref}:{path}") or "")
            # git grep -F is a substring match; keep only an exact pr: field.
            if fields.get("pr") == pr["url"]:
                items.append({"path": path, "status": fields.get("status")})
        items.sort(key=lambda item: item["path"])
        return {"status": "ok", "ref": ref, "items": items}

    def _worktree(self) -> dict:
        result = self._git(
            "--no-optional-locks",
            "status",
            "--porcelain=v1",
            "--untracked-files=normal",
        )
        if result.returncode != 0:
            raise _GitFailure(
                "git", " ".join(result.stderr.split())[:400] or "git status failed"
            )
        modified = untracked = 0
        for line in result.stdout.splitlines():
            if line.startswith("??"):
                untracked += 1
            elif line.strip():
                modified += 1
        current = (self._git_ok("branch", "--show-current") or "").strip() or None
        return {
            "status": "ok",
            "modified": modified,
            "untracked": untracked,
            "current_branch": current,
            "on_branch": current == self.request.branch,
        }

    def _branch_content(self, pr: dict) -> dict:
        branch = self.request.branch
        tip_ref = None
        for candidate in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
            if self._git_ok("rev-parse", "--verify", "-q", f"{candidate}^{{commit}}"):
                tip_ref = candidate
                break
        if tip_ref is None:
            return {"status": "branch_missing", "on_default_branch": None}
        if not self.default_branch:
            return {"status": "default_branch_unknown", "on_default_branch": None}
        default_ref = self._default_ref()
        tip = (self._git_ok("rev-parse", f"{tip_ref}^{{commit}}") or "").strip()
        cherry = self._git("cherry", default_ref, tip)
        if cherry.returncode != 0:
            raise _GitFailure(
                "git", " ".join(cherry.stderr.split())[:400] or "git cherry failed"
            )
        unique = sum(1 for line in cherry.stdout.splitlines() if line.startswith("+"))
        reason = self._coverage_reason(pr, tip, default_ref)
        covered = reason is None
        unverified: list[str] = []
        if covered:
            merge_check, on_default = "not_needed", True
        elif unique:
            merge_check, on_default = "not_needed", False
        else:
            # git cherry skips merge commits, so a merge that brought in its
            # own changes would otherwise read as "nothing unique".
            merge_check, unverified = self._merge_check(default_ref, tip)
            on_default = None if unverified else True
        return {
            "status": "ok",
            "default_ref": default_ref,
            "tip_ref": tip_ref,
            "tip": tip,
            "unique_commits": unique,
            "covered_by_merged_pr": covered,
            "coverage_reason": reason,
            "merge_check": merge_check,
            "unverified_merges": unverified,
            "on_default_branch": on_default,
        }

    def _merge_check(self, default_ref: str, tip: str) -> tuple[str, list[str]]:
        """Re-run each merge on the branch; list the ones that don't reproduce.

        A merge whose recorded tree differs from a clean re-merge of its
        parents (an evil merge, a resolved conflict, an octopus) may carry
        changes that are on no default-branch commit. ``git merge-tree``
        writes its result trees into a throwaway object directory, so the
        inspected repository gains no objects.
        """
        listing = self._git_ok(
            "rev-list", "--merges", "--parents", f"{default_ref}..{tip}"
        )
        if listing is None:
            raise _GitFailure("git", "git rev-list --merges failed")
        merges = [line.split() for line in listing.splitlines() if line.strip()]
        if not merges:
            return "no_merges", []
        objects = (
            self._git_ok("rev-parse", "--path-format=absolute", "--git-path", "objects")
            or ""
        ).strip()
        if not objects:
            raise _GitFailure("git", "could not locate the object directory")
        unverified = []
        with tempfile.TemporaryDirectory(prefix="lrh-evidence-") as scratch:
            env = {
                "GIT_OBJECT_DIRECTORY": scratch,
                "GIT_ALTERNATE_OBJECT_DIRECTORIES": objects,
                # Never fetch missing blobs from a partial clone's promisor.
                "GIT_NO_LAZY_FETCH": "1",
            }
            for merge, *parents in merges:
                if len(parents) != 2:
                    unverified.append(merge)
                    continue
                remerge = self._git(
                    "merge-tree", "--write-tree", *parents, extra_env=env
                )
                recorded = self._git_ok("rev-parse", f"{merge}^{{tree}}")
                lines = remerge.stdout.splitlines()
                if (
                    remerge.returncode != 0
                    or recorded is None
                    or not lines
                    or lines[0].strip() != recorded.strip()
                ):
                    unverified.append(merge)
        return ("unverified" if unverified else "clean"), unverified

    def _coverage_reason(self, pr: dict, tip: str, default_ref: str) -> str | None:
        """None when a merged PR covers the branch, else why it doesn't."""
        if pr.get("status") != "matched":
            return "no_unique_pr"
        if pr.get("state") != "MERGED":
            return "not_merged"
        merge_commit = pr.get("merge_commit")
        if not merge_commit or not self._has_commit(merge_commit):
            return "merge_commit_missing_locally"
        ancestor = self._git("merge-base", "--is-ancestor", merge_commit, default_ref)
        if ancestor.returncode == 1:
            return "merged_into_other_branch"
        if ancestor.returncode != 0:
            return "merge_commit_missing_locally"
        head_oid = pr.get("head_oid")
        if not head_oid or not self._has_commit(head_oid):
            return "merged_head_missing_locally"
        after = self._git_ok("rev-list", "--count", f"{head_oid}..{tip}")
        if after is None:
            return "merged_head_missing_locally"
        if int(after.strip() or "0") > 0:
            return "commits_after_merged_head"
        return None


def _summarize_pr(item: dict) -> dict:
    merge_commit = item.get("mergeCommit")
    return {
        "number": item.get("number"),
        "url": item.get("url"),
        "state": item.get("state"),
        "merged_at": item.get("mergedAt"),
        "merge_commit": (
            merge_commit.get("oid") if isinstance(merge_commit, dict) else None
        ),
        "base": item.get("baseRefName"),
        "head": item.get("headRefName"),
        "head_oid": item.get("headRefOid"),
    }


def _url_repository(url: object) -> str | None:
    if not isinstance(url, str):
        return None
    try:
        ref = pr_ref.parse_pull_request_url(url)
    except ValueError:
        return None
    return f"{ref.owner}/{ref.repo}".lower()


def _frontmatter_fields(text: str) -> dict[str, str | None]:
    """Top-level ``key: value`` scalars of a record's frontmatter (quotes stripped)."""
    lines = text.splitlines()
    fields: dict[str, str | None] = {}
    if not lines or lines[0].strip() != "---":
        return fields
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip("'\"") or None
    return fields


# -- formatting -------------------------------------------------------------


def format_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=False)


def format_text(results: typing.Sequence[dict]) -> str:
    blocks = []
    for item in results:
        label = item.get("session_id") or item["folder"]
        lines = [f"{label} ({item['branch']})", f"  folder: {item['folder_status']}"]
        repo = item.get("repository") or {}
        if repo.get("name"):
            note = " (differs from folder origin)" if repo.get("mismatch") else ""
            lines.append(f"  repository: {repo['name']} [{repo['source']}]{note}")
        else:
            lines.append(
                f"  repository: unresolved ({repo.get('origin_status', 'n/a')})"
            )
        pr = item.get("pr") or {}
        if pr.get("status") == "matched":
            lines.append(f"  pr: {pr['url']} {pr.get('state')}")
        else:
            lines.append(f"  pr: {pr.get('status')}")
        records = item.get("records") or {}
        if records.get("status") == "ok":
            statuses = ", ".join(str(r["status"]) for r in records["items"]) or "none"
            lines.append(f"  records: {len(records['items'])} ({statuses})")
        else:
            lines.append(f"  records: {records.get('status')}")
        worktree = item.get("worktree") or {}
        if worktree.get("status") == "ok":
            lines.append(
                f"  worktree: {worktree['modified']} modified, "
                f"{worktree['untracked']} untracked, on "
                f"{worktree['current_branch'] or 'detached HEAD'}"
            )
        content = item.get("branch_content") or {}
        if content.get("status") == "ok":
            verdict = {True: "yes", False: "no", None: "unknown"}[
                content["on_default_branch"]
            ]
            detail = f"{content['unique_commits']} unique commit(s)"
            if content["covered_by_merged_pr"]:
                detail += ", covered by merged PR"
            elif content["coverage_reason"]:
                detail += f", not covered: {content['coverage_reason']}"
            if content.get("merge_check") == "unverified":
                merges = ", ".join(m[:12] for m in content["unverified_merges"])
                detail += f", merge(s) not reproduced: {merges}"
            lines.append(f"  on {item.get('default_branch')}: {verdict} ({detail})")
        else:
            lines.append(f"  branch content: {content.get('status')}")
        lines.append(f"  fetched: {'yes' if item.get('fetched') else 'no'}")
        for error in item.get("errors", []):
            lines.append(
                f"  error [{error['step']}/{error['category']}]: {error['message']}"
            )
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
