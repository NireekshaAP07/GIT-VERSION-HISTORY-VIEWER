# Git Version History Viewer

A minimalist, dark-themed developer dashboard built with **Python Flask**, **Git CLI (`subprocess`)**, and **HTML/CSS/JavaScript** that lets you enter a local Git repository path and visually explore its branches, commit history, metadata, and file diffs.

## Features

- **Repository Validation**: Enter any local directory path and validate whether it is a Git repository, displaying the repository name, path, total commits, and active branch.
- **Commit History**: Browse commits in reverse chronological order with commit hash, author, timestamp, and commit message.
- **Commit Details & Diff Viewer**: Click any commit to inspect full metadata (hash, author, date, parent commits), changed files (`A`, `M`, `D`, `R`), addition/deletion counts, and a color-coded unified diff viewer.
- **Branch Viewer**: View all local branches in the sidebar and dedicated Branches view, with the currently active branch clearly highlighted and clickable branch switching.
- **Safe Git Integration**: Executes Git CLI commands via `subprocess.run(..., shell=False)` with path, branch name, and commit hash validation.
- **Automated Testing (CI)**: GitHub Actions workflow runs `pytest` on every push and pull request.

## Project Structure

```text
.
├── app.py                          # Application entry point
├── requirements.txt                # Python dependencies
├── .gitignore                      # Git ignore rules
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI workflow
├── backend/
│   ├── __init__.py
│   ├── app.py                      # Flask app and REST API routes
│   └── git_service.py              # Git CLI subprocess integration & validation
├── frontend/
│   ├── templates/
│   │   └── index.html              # Dashboard HTML template
│   └── static/
│       ├── css/
│       │   └── style.css           # Dark-themed UI styles
│       └── js/
│           └── app.js              # Frontend state & API interactions
└── tests/
    └── test_app.py                 # Repository validation & API tests
```

## Prerequisites

- Python 3.10+
- Git CLI installed and available on `PATH`

## Setup & Execution

1. **Create and activate a virtual environment**:

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Open in your browser**:
   Visit `http://127.0.0.1:5000`, enter the path to any local Git repository on your machine, and click **Load Repository**.

## Running Tests

Run the automated test suite with:

```bash
pytest -v
```

## API Endpoints

- `POST /api/repo/validate` — Validates a repository path and returns repository metadata.
- `GET /api/branches?path=<repo_path>` — Lists all local branches and marks the active branch.
- `GET /api/commits?path=<repo_path>&branch=<optional_branch>&limit=100` — Returns commits in reverse chronological order.
- `GET /api/commit/<commit_hash>?path=<repo_path>` — Returns commit metadata, changed files, and parsed unified diffs.
