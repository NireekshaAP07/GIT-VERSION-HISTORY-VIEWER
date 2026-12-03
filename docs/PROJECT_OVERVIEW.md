# Git Version History Viewer — Project Report & PPT Overview

## 1. Project Overview & Objective

- **Project Title:** Git Version History Viewer
- **Category:** Developer Tooling / Web Application
- **Problem Statement:** Inspecting commit logs, branch structures, and line-by-line file diffs via raw Git CLI commands can be difficult to scan visually, especially for beginners and code reviewers.
- **Objective:** Build a lightweight, local web dashboard where users enter a local Git repository path and visually explore its branches, reverse-chronological commit history, commit metadata, changed files, and unified diffs without requiring external hosting, authentication, or a database.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Dark-themed responsive UI, sidebar navigation, diff viewer, `fetch` API integration |
| **Backend** | Python 3, Flask (`3.1.0`) | Serves frontend templates/assets and exposes structured REST JSON endpoints |
| **Git Integration** | Git CLI via Python `subprocess` | Executes local Git commands safely (`shell=False`) without dummy data |
| **Testing** | `pytest` (`8.3.4`) | Automated unit and Flask API tests against temporary Git repositories |
| **DevOps / CI** | GitHub Actions | Automatically installs dependencies and runs backend tests on every push/PR |

---

## 3. System Architecture & Data Flow

1. **Repository Input (Frontend):** The user enters a local directory path in the top bar of `frontend/templates/index.html`, handled by `frontend/static/js/app.js`.
2. **Validation & Routing (Backend):** `backend/app.py` receives HTTP requests and delegates Git operations to `backend/git_service.py`.
3. **Git CLI Execution:** `git_service.py` validates the directory (`git rev-parse --is-inside-work-tree`, `--show-toplevel`) and runs Git commands (`for-each-ref`, `log`, `show`) via `subprocess.run(..., shell=False)`.
4. **Structured Response:** The backend parses command output into clean JSON dictionaries and returns HTTP 200 on success or structured JSON error messages (`400`, `404`, `500`, `504`) on failure.
5. **Interactive Rendering:** JavaScript updates the sidebar repository summary, branch list, reverse-chronological commit history, metadata panel, changed-files list, and color-coded diff viewer.

---

## 4. Project Structure

```text
FOD/
├── app.py                          # Application entry point
├── requirements.txt                # Python dependencies (Flask, pytest)
├── pytest.ini                      # Pytest configuration
├── .gitignore                      # Git ignore rules
├── README.md                       # Setup & execution guide
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI workflow
├── backend/
│   ├── __init__.py
│   ├── app.py                      # Flask app factory & REST API routes
│   └── git_service.py              # Git CLI subprocess wrapper & parser
├── frontend/
│   ├── templates/
│   │   └── index.html              # Responsive dark-themed dashboard HTML
│   └── static/
│       ├── css/
│       │   └── style.css           # Dark theme, layout, & diff styling
│       └── js/
│           └── app.js              # Frontend state & API interactions
└── tests/
    └── test_app.py                 # Automated validation & API tests
```

---

## 5. Key Features Implemented

### 5.1 Repository Input & Validation
- Validates that the path is non-empty, contains no null bytes, exists on disk, is a directory, and is inside a Git working tree.
- Resolves the canonical repository root (`--show-toplevel`) and displays repository name, full path, total commit count, and active branch (including unborn branches on empty repos and detached HEAD states).

### 5.2 Commit History
- Retrieves commits using `git log` in reverse chronological order.
- Uses ASCII control characters (`\x1f`, `\x1e`) as field and record separators so multiline commit messages never break parsing.
- Displays short hash, commit subject, author name, and formatted timestamp.

### 5.3 Commit Details & Unified Diff Viewer
- Clicking any commit retrieves metadata (full hash, author name & email, timestamp, parent commit hashes, full commit body).
- Lists changed files with status badges (`A` Added, `M` Modified, `D` Deleted, `R` Renamed) and per-file `+additions` / `-deletions` counts.
- Renders a color-coded unified diff viewer (green additions, red deletions, blue `@@` hunk headers) with binary-file detection and a `MAX_DIFF_LINES = 3000` truncation guard.

### 5.4 Branch Viewer
- Lists all local branches via `git for-each-ref refs/heads/`.
- Highlights the currently active branch in both the sidebar and the dedicated **Local Branches** view.
- Clicking any branch loads its commit history.

---

## 6. REST API Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Renders the web application (`index.html`) |
| `/api/health` | `GET` | Returns `{"status": "ok"}` |
| `/api/repo/validate` | `POST` | Validates JSON `{"path": "..."}` and returns repository summary |
| `/api/branches?path=...` | `GET` | Returns local branches and highlights the current branch |
| `/api/commits?path=...&branch=...&limit=...` | `GET` | Returns commits in reverse chronological order |
| `/api/commit/<commit_hash>?path=...` | `GET` | Returns commit metadata, changed files, and parsed diffs |

---

## 7. Security & Edge-Case Handling

- **Prevention of Shell Injection:** Every Git command is executed with `subprocess.run(..., shell=False)` and explicit argument lists.
- **Strict Input Validation:**
  - Repository paths are resolved and verified before querying.
  - Branch names cannot begin with `-` and must exist in `refs/heads/`.
  - Commit hashes must match `^[0-9a-fA-F]{4,64}$`.
- **XSS Prevention:** Dynamic Git data (commit messages, authors, file paths, diff lines) is rendered in the browser exclusively via `textContent`.
- **Graceful Edge Cases:** Handles nonexistent paths, non-Git directories, empty repositories (0 commits), detached HEADs, merge commits (`-m --first-parent`), and command timeouts.

---

## 8. Automated Testing & CI/CD

### Test Suite (`tests/test_app.py`)
Seven automated tests create real temporary Git repositories using `pytest`'s `tmp_path` fixture and verify:
1. Acceptance of valid Git repositories (`test_validate_repo_path_accepts_valid_repo`).
2. Rejection of plain non-Git directories (`test_validate_repo_path_rejects_non_git_directory`).
3. Rejection of missing directories (`test_validate_repo_path_rejects_missing_directory`).
4. `/api/repo/validate` API behavior for valid and invalid paths (`test_api_validate_repo_endpoint`).
5. Branch detection and reverse-chronological commit ordering (`test_branches_and_commits_reverse_chronological`).
6. Commit metadata, addition/deletion stats, diff generation, and invalid commit hash rejection (`test_commit_details_and_diff`).
7. `/` HTML response and empty repository handling (`test_index_and_empty_repo_handling`).

### GitHub Actions (`.github/workflows/ci.yml`)
- Triggered on `push` and `pull_request` to `main` and `master`.
- Sets up Python 3.12 on `ubuntu-latest`, installs `requirements.txt`, and executes `pytest -v`.

---

## 9. Suggested PPT Slide Outline

1. **Slide 1 — Title Slide:** Git Version History Viewer (Tech Stack & Team Details)
2. **Slide 2 — Problem Statement & Objective:** Challenges with raw CLI logs vs. a visual local dashboard
3. **Slide 3 — Technology Stack:** HTML/CSS/JS, Python Flask, Git CLI (`subprocess`), `pytest`, GitHub Actions
4. **Slide 4 — System Architecture:** Browser UI ↔ Flask REST API ↔ `git_service.py` ↔ Local `.git` Repository
5. **Slide 5 — Project Structure:** Organized `backend/`, `frontend/templates/`, `frontend/static/`, `tests/`, `.github/workflows/`
6. **Slide 6 — Core Features (with App Screenshots):** Repository Validation, Branch Viewer, Commit History, Unified Diff Viewer
7. **Slide 7 — Backend API & Git Commands:** Summary of endpoints and Git CLI commands (`rev-parse`, `for-each-ref`, `log`, `show`)
8. **Slide 8 — Security & Error Handling:** `shell=False`, hash/branch validation, XSS-safe rendering, empty-repo & detached-HEAD support
9. **Slide 9 — Testing & CI Pipeline:** 7 `pytest` tests + automated GitHub Actions workflow
10. **Slide 10 — Conclusion & Future Enhancements:** Summary + future ideas (commit search, author filter, branch diff comparison)
