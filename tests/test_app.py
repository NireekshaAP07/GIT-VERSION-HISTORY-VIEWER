"""Backend unit and API tests for Git Version History Viewer."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from backend.app import create_app
from backend.git_service import GitServiceError, get_branches, get_commit_details, get_commits, validate_repo_path


def _git(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    """Run a git command inside a temporary test repository."""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=merged_env,
    )
    return res.stdout.strip()


@pytest.fixture()
def sample_repo(tmp_path: Path) -> Path:
    """Create a temporary Git repository with multiple commits and branches."""
    repo = tmp_path / "sample-project"
    repo.mkdir()

    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "Alice Developer")
    _git(repo, "config", "user.email", "alice@example.com")

    readme = repo / "README.md"
    readme.write_text("# Sample Project\nInitial line\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(
        repo,
        "commit",
        "-m",
        "Initial commit",
        env={
            "GIT_AUTHOR_DATE": "2026-01-01T10:00:00Z",
            "GIT_COMMITTER_DATE": "2026-01-01T10:00:00Z",
        },
    )

    # Create a second commit on main
    readme.write_text("# Sample Project\nUpdated line\nAdded line\n", encoding="utf-8")
    app_file = repo / "hello.py"
    app_file.write_text("print('hello world')\n", encoding="utf-8")
    _git(repo, "add", "README.md", "hello.py")
    _git(
        repo,
        "commit",
        "-m",
        "Add hello script and update README",
        env={
            "GIT_AUTHOR_DATE": "2026-01-02T12:00:00Z",
            "GIT_COMMITTER_DATE": "2026-01-02T12:00:00Z",
        },
    )

    # Create a secondary branch
    _git(repo, "branch", "feature-ui")
    return repo


@pytest.fixture()
def client():
    """Return a Flask test client."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_validate_repo_path_accepts_valid_repo(sample_repo: Path) -> None:
    resolved = validate_repo_path(str(sample_repo))
    assert resolved == sample_repo.resolve()


def test_validate_repo_path_rejects_non_git_directory(tmp_path: Path) -> None:
    plain_dir = tmp_path / "not-a-repo"
    plain_dir.mkdir()
    with pytest.raises(GitServiceError) as exc_info:
        validate_repo_path(str(plain_dir))
    assert exc_info.value.status_code == 400


def test_validate_repo_path_rejects_missing_directory(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    with pytest.raises(GitServiceError):
        validate_repo_path(str(missing))


def test_api_validate_repo_endpoint(client, sample_repo: Path, tmp_path: Path) -> None:
    ok_resp = client.post("/api/repo/validate", json={"path": str(sample_repo)})
    assert ok_resp.status_code == 200
    payload = ok_resp.get_json()
    assert payload["valid"] is True
    assert payload["repo_name"] == "sample-project"
    assert payload["current_branch"] == "main"
    assert payload["commit_count"] == 2

    non_git = tmp_path / "plain"
    non_git.mkdir()
    bad_resp = client.post("/api/repo/validate", json={"path": str(non_git)})
    assert bad_resp.status_code == 400
    assert "error" in bad_resp.get_json()


def test_branches_and_commits_reverse_chronological(client, sample_repo: Path) -> None:
    branches_data = get_branches(str(sample_repo))
    branch_names = {b["name"]: b["is_current"] for b in branches_data["branches"]}
    assert branch_names == {"main": True, "feature-ui": False}

    commits_data = get_commits(str(sample_repo))
    commits = commits_data["commits"]
    assert len(commits) == 2
    assert commits[0]["message"] == "Add hello script and update README"
    assert commits[1]["message"] == "Initial commit"
    assert commits[0]["author"] == "Alice Developer"

    api_resp = client.get("/api/commits", query_string={"path": str(sample_repo)})
    assert api_resp.status_code == 200
    assert api_resp.get_json()["total"] == 2


def test_commit_details_and_diff(client, sample_repo: Path) -> None:
    commits = get_commits(str(sample_repo))["commits"]
    latest_hash = commits[0]["hash"]

    details = get_commit_details(str(sample_repo), latest_hash)
    assert details["stats"]["files_changed"] == 2
    assert details["stats"]["additions"] == 3
    assert details["stats"]["deletions"] == 1
    assert len(details["diffs"]) == 2

    api_resp = client.get(
        f"/api/commit/{latest_hash}", query_string={"path": str(sample_repo)}
    )
    assert api_resp.status_code == 200
    assert api_resp.get_json()["commit"]["hash"] == latest_hash

    bad_hash_resp = client.get(
        "/api/commit/invalid!hash", query_string={"path": str(sample_repo)}
    )
    assert bad_hash_resp.status_code == 400


def test_index_and_empty_repo_handling(client, tmp_path: Path) -> None:
    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert b"Git Version History Viewer" in index_resp.data

    empty_repo = tmp_path / "empty-repo"
    empty_repo.mkdir()
    _git(empty_repo, "init", "-b", "main")

    val_resp = client.post("/api/repo/validate", json={"path": str(empty_repo)})
    assert val_resp.status_code == 200
    assert val_resp.get_json()["has_commits"] is False

    commits_resp = client.get("/api/commits", query_string={"path": str(empty_repo)})
    assert commits_resp.status_code == 200
    assert commits_resp.get_json()["commits"] == []

