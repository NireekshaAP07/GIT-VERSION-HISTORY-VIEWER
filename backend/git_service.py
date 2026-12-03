"""Git CLI integration service using Python subprocess."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

COMMIT_HASH_RE = re.compile(r"^[0-9a-fA-F]{4,64}$")
RECORD_SEP = "\x1e"
FIELD_SEP = "\x1f"
MAX_DIFF_LINES = 3000


class GitServiceError(Exception):
    """Domain error raised when repository validation or Git commands fail."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _run_git(repo_path: Path, args: list[str], timeout: int = 15) -> subprocess.CompletedProcess[str]:
    """Execute a Git CLI command safely without invoking a shell."""
    cmd = ["git", "-C", str(repo_path), *args]
    try:
        return subprocess.run(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise GitServiceError(
            "Git executable was not found on the system PATH.", status_code=500
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise GitServiceError(
            "Git command timed out while reading the repository.", status_code=504
        ) from exc
    except OSError as exc:
        raise GitServiceError(f"Failed to run Git command: {exc}", status_code=500) from exc


def validate_repo_path(raw_path: str | None) -> Path:
    """Validate that the supplied path exists and is inside a Git working tree."""
    if not raw_path or not isinstance(raw_path, str):
        raise GitServiceError("Repository path is required.", status_code=400)

    cleaned = raw_path.strip()
    if not cleaned or "\x00" in cleaned:
        raise GitServiceError("Invalid repository path provided.", status_code=400)

    try:
        candidate = Path(cleaned).expanduser().resolve()
    except (OSError, ValueError) as exc:
        raise GitServiceError(f"Invalid path format: {exc}", status_code=400) from exc

    if not candidate.exists():
        raise GitServiceError("The specified directory does not exist.", status_code=400)
    if not candidate.is_dir():
        raise GitServiceError("The specified path is not a directory.", status_code=400)

    inside_check = _run_git(candidate, ["rev-parse", "--is-inside-work-tree"])
    if inside_check.returncode != 0 or inside_check.stdout.strip().lower() != "true":
        raise GitServiceError(
            "The selected directory is not a valid Git repository.", status_code=400
        )

    toplevel = _run_git(candidate, ["rev-parse", "--show-toplevel"])
    if toplevel.returncode != 0 or not toplevel.stdout.strip():
        raise GitServiceError(
            "Unable to determine the Git repository root directory.", status_code=400
        )

    return Path(toplevel.stdout.strip()).resolve()


def _has_commits(repo_root: Path) -> bool:
    """Return True if HEAD resolves to at least one commit."""
    res = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", "HEAD"])
    return res.returncode == 0


def _get_current_branch_name(repo_root: Path) -> tuple[str, bool]:
    """Return (branch_label, is_detached) for the repository HEAD."""
    branch_res = _run_git(repo_root, ["branch", "--show-current"])
    branch_name = branch_res.stdout.strip()
    if branch_res.returncode == 0 and branch_name:
        return branch_name, False

    # Unborn branch (empty repo with 0 commits) still has a symbolic HEAD ref.
    sym_res = _run_git(repo_root, ["symbolic-ref", "--short", "HEAD"])
    if sym_res.returncode == 0 and sym_res.stdout.strip():
        return sym_res.stdout.strip(), False

    # Detached HEAD state.
    head_res = _run_git(repo_root, ["rev-parse", "--short", "HEAD"])
    if head_res.returncode == 0 and head_res.stdout.strip():
        return f"Detached HEAD ({head_res.stdout.strip()})", True

    return "Unknown", False


def get_repo_info(raw_path: str | None) -> dict[str, Any]:
    """Validate repository and return high-level repository metadata."""
    repo_root = validate_repo_path(raw_path)
    current_branch, is_detached = _get_current_branch_name(repo_root)
    has_commits = _has_commits(repo_root)

    commit_count = 0
    if has_commits:
        count_res = _run_git(repo_root, ["rev-list", "--count", "HEAD"])
        if count_res.returncode == 0 and count_res.stdout.strip().isdigit():
            commit_count = int(count_res.stdout.strip())

    return {
        "valid": True,
        "repo_name": repo_root.name,
        "repo_path": str(repo_root),
        "current_branch": current_branch,
        "is_detached": is_detached,
        "has_commits": has_commits,
        "commit_count": commit_count,
    }


def get_branches(raw_path: str | None) -> dict[str, Any]:
    """Retrieve all local branches and indicate which one is active."""
    repo_root = validate_repo_path(raw_path)
    current_branch, is_detached = _get_current_branch_name(repo_root)

    fmt = "%(HEAD)%09%(refname:short)%09%(objectname:short)%09%(committerdate:iso-strict)"
    res = _run_git(repo_root, ["for-each-ref", f"--format={fmt}", "refs/heads/"])
    if res.returncode != 0:
        raise GitServiceError(
            res.stderr.strip() or "Failed to list local branches.", status_code=500
        )

    branches: list[dict[str, Any]] = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        head_marker = parts[0].strip() if len(parts) > 0 else ""
        name = parts[1].strip() if len(parts) > 1 else ""
        commit_hash = parts[2].strip() if len(parts) > 2 else ""
        last_date = parts[3].strip() if len(parts) > 3 else ""
        if not name:
            continue
        branches.append(
            {
                "name": name,
                "is_current": head_marker == "*" or (not is_detached and name == current_branch),
                "commit_hash": commit_hash,
                "last_commit_date": last_date,
            }
        )

    # Sort with active branch first, then alphabetically.
    branches.sort(key=lambda b: (not b["is_current"], b["name"].lower()))

    return {
        "current_branch": current_branch,
        "is_detached": is_detached,
        "branches": branches,
    }


def _validate_local_branch(repo_root: Path, branch: str) -> str:
    """Verify that the requested branch exists in refs/heads/."""
    cleaned = branch.strip()
    if not cleaned or cleaned.startswith("-") or "\x00" in cleaned:
        raise GitServiceError("Invalid branch name.", status_code=400)

    check = _run_git(
        repo_root, ["show-ref", "--verify", "--quiet", f"refs/heads/{cleaned}"]
    )
    if check.returncode != 0:
        raise GitServiceError(f"Local branch '{cleaned}' was not found.", status_code=404)
    return cleaned


def get_commits(
    raw_path: str | None, branch: str | None = None, limit: int = 100
) -> dict[str, Any]:
    """Retrieve commits in reverse chronological order for HEAD or a specific branch."""
    repo_root = validate_repo_path(raw_path)
    current_branch, _ = _get_current_branch_name(repo_root)

    safe_limit = max(1, min(int(limit), 500))

    if not _has_commits(repo_root):
        return {
            "branch": branch.strip() if branch else current_branch,
            "commits": [],
            "total": 0,
        }

    target_ref = "HEAD"
    display_branch = current_branch
    if branch and branch.strip():
        validated_branch = _validate_local_branch(repo_root, branch)
        target_ref = f"refs/heads/{validated_branch}"
        display_branch = validated_branch

    log_format = (
        f"%H{FIELD_SEP}%h{FIELD_SEP}%an{FIELD_SEP}%ae{FIELD_SEP}%aI{FIELD_SEP}%s{FIELD_SEP}%b{RECORD_SEP}"
    )
    res = _run_git(
        repo_root,
        ["log", f"-n{safe_limit}", f"--format={log_format}", target_ref, "--"],
    )
    if res.returncode != 0:
        raise GitServiceError(
            res.stderr.strip() or "Failed to retrieve commit history.", status_code=500
        )

    commits: list[dict[str, str]] = []
    for record in res.stdout.split(RECORD_SEP):
        stripped = record.strip("\r\n")
        if not stripped:
            continue
        fields = stripped.split(FIELD_SEP)
        if len(fields) < 6:
            continue
        commits.append(
            {
                "hash": fields[0].strip(),
                "short_hash": fields[1].strip(),
                "author": fields[2].strip(),
                "author_email": fields[3].strip(),
                "date": fields[4].strip(),
                "message": fields[5].strip(),
                "body": fields[6].strip() if len(fields) > 6 else "",
            }
        )

    return {
        "branch": display_branch,
        "commits": commits,
        "total": len(commits),
    }


def _parse_numstat_and_status(
    repo_root: Path, commit_hash: str
) -> tuple[list[dict[str, Any]], int, int]:
    """Return per-file change metadata and total additions/deletions for a commit."""
    status_res = _run_git(
        repo_root,
        ["show", "-m", "--first-parent", "--name-status", "--format=", commit_hash, "--"],
    )
    numstat_res = _run_git(
        repo_root,
        ["show", "-m", "--first-parent", "--numstat", "--format=", commit_hash, "--"],
    )

    if status_res.returncode != 0 or numstat_res.returncode != 0:
        raise GitServiceError("Failed to read changed files for commit.", status_code=500)

    status_map: dict[str, str] = {}
    for line in status_res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        code = parts[0].strip()
        # Renames/copies have old_path and new_path; key by the new path.
        file_path = parts[-1].strip()
        status_map[file_path] = code[0] if code else "M"

    files: list[dict[str, Any]] = []
    total_additions = 0
    total_deletions = 0

    for line in numstat_res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        raw_add, raw_del = parts[0].strip(), parts[1].strip()
        file_path = parts[-1].strip()
        is_binary = raw_add == "-" or raw_del == "-"
        additions = 0 if is_binary else int(raw_add)
        deletions = 0 if is_binary else int(raw_del)
        total_additions += additions
        total_deletions += deletions

        # Handle rename path display like "{a => b}" or plain path.
        lookup_key = file_path
        status = status_map.get(lookup_key, "M")
        files.append(
            {
                "path": file_path,
                "status": status,
                "additions": additions,
                "deletions": deletions,
                "is_binary": is_binary,
            }
        )

    return files, total_additions, total_deletions


def _parse_unified_diff(diff_text: str) -> tuple[list[dict[str, Any]], bool]:
    """Parse unified git diff text into per-file sections with typed lines."""
    lines = diff_text.splitlines()
    truncated = False
    if len(lines) > MAX_DIFF_LINES:
        lines = lines[:MAX_DIFF_LINES]
        truncated = True

    file_diffs: list[dict[str, Any]] = []
    current_file: dict[str, Any] | None = None

    for line in lines:
        if line.startswith("diff --git "):
            if current_file is not None:
                file_diffs.append(current_file)
            header_parts = line.split(" b/", 1)
            display_name = header_parts[1] if len(header_parts) == 2 else line[11:]
            current_file = {
                "file": display_name,
                "lines": [{"type": "meta", "text": line}],
            }
            continue

        if current_file is None:
            continue

        if line.startswith(("index ", "--- ", "+++ ", "new file mode", "deleted file mode", "rename from", "rename to", "Binary files ")):
            line_type = "meta"
        elif line.startswith("@@"):
            line_type = "hunk"
        elif line.startswith("+"):
            line_type = "add"
        elif line.startswith("-"):
            line_type = "del"
        else:
            line_type = "ctx"

        current_file["lines"].append({"type": line_type, "text": line})

    if current_file is not None:
        file_diffs.append(current_file)

    return file_diffs, truncated


def get_commit_details(raw_path: str | None, commit_hash: str | None) -> dict[str, Any]:
    """Retrieve metadata, changed files, and parsed diff for a specific commit."""
    repo_root = validate_repo_path(raw_path)

    if not commit_hash or not isinstance(commit_hash, str):
        raise GitServiceError("Commit hash is required.", status_code=400)
    cleaned_hash = commit_hash.strip()
    if not COMMIT_HASH_RE.match(cleaned_hash):
        raise GitServiceError("Invalid commit hash format.", status_code=400)

    verify_res = _run_git(
        repo_root, ["rev-parse", "--verify", "--quiet", f"{cleaned_hash}^{{commit}}"]
    )
    if verify_res.returncode != 0:
        raise GitServiceError(f"Commit '{cleaned_hash}' was not found.", status_code=404)

    resolved_hash = verify_res.stdout.strip()
    meta_fmt = (
        f"%H{FIELD_SEP}%h{FIELD_SEP}%an{FIELD_SEP}%ae{FIELD_SEP}%aI{FIELD_SEP}"
        f"%cn{FIELD_SEP}%cI{FIELD_SEP}%P{FIELD_SEP}%s{FIELD_SEP}%b"
    )
    meta_res = _run_git(
        repo_root, ["show", "--no-patch", f"--format={meta_fmt}", resolved_hash, "--"]
    )
    if meta_res.returncode != 0:
        raise GitServiceError("Failed to retrieve commit metadata.", status_code=500)

    fields = meta_res.stdout.strip("\r\n").split(FIELD_SEP)
    if len(fields) < 9:
        raise GitServiceError("Unexpected commit metadata format.", status_code=500)

    files, total_additions, total_deletions = _parse_numstat_and_status(repo_root, resolved_hash)

    patch_res = _run_git(
        repo_root,
        ["show", "-m", "--first-parent", "--format=", "--patch", "--no-color", resolved_hash, "--"],
    )
    if patch_res.returncode != 0:
        raise GitServiceError("Failed to retrieve commit diff.", status_code=500)

    diff_files, diff_truncated = _parse_unified_diff(patch_res.stdout)

    parents = [p for p in fields[7].strip().split() if p]
    return {
        "commit": {
            "hash": fields[0].strip(),
            "short_hash": fields[1].strip(),
            "author": fields[2].strip(),
            "author_email": fields[3].strip(),
            "date": fields[4].strip(),
            "committer": fields[5].strip(),
            "commit_date": fields[6].strip(),
            "parents": parents,
            "message": fields[8].strip(),
            "body": fields[9].strip() if len(fields) > 9 else "",
        },
        "stats": {
            "files_changed": len(files),
            "additions": total_additions,
            "deletions": total_deletions,
        },
        "files": files,
        "diffs": diff_files,
        "diff_truncated": diff_truncated,
    }
