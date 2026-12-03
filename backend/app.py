"""Flask application and REST API routes for Git Version History Viewer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

from backend.git_service import (
    GitServiceError,
    get_branches,
    get_commit_details,
    get_commits,
    get_repo_info,
)

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = BASE_DIR / "frontend" / "templates"
STATIC_DIR = BASE_DIR / "frontend" / "static"


def create_app() -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(
        __name__,
        template_folder=str(TEMPLATE_DIR),
        static_folder=str(STATIC_DIR),
    )

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/api/health")
    def health() -> tuple[Any, int]:
        return jsonify({"status": "ok"}), 200

    @app.post("/api/repo/validate")
    def validate_repo() -> tuple[Any, int]:
        payload = request.get_json(silent=True) or {}
        repo_path = payload.get("path")
        info = get_repo_info(repo_path)
        return jsonify(info), 200

    @app.get("/api/branches")
    def list_branches() -> tuple[Any, int]:
        repo_path = request.args.get("path")
        data = get_branches(repo_path)
        return jsonify(data), 200

    @app.get("/api/commits")
    def list_commits() -> tuple[Any, int]:
        repo_path = request.args.get("path")
        branch = request.args.get("branch")
        raw_limit = request.args.get("limit", "100")
        try:
            limit = int(raw_limit)
        except ValueError as exc:
            raise GitServiceError("Query parameter 'limit' must be an integer.", 400) from exc

        data = get_commits(repo_path, branch=branch, limit=limit)
        return jsonify(data), 200

    @app.get("/api/commit/<commit_hash>")
    def commit_details(commit_hash: str) -> tuple[Any, int]:
        repo_path = request.args.get("path")
        data = get_commit_details(repo_path, commit_hash)
        return jsonify(data), 200

    @app.errorhandler(GitServiceError)
    def handle_git_service_error(err: GitServiceError) -> tuple[Any, int]:
        return jsonify({"error": err.message}), err.status_code

    @app.errorhandler(404)
    def handle_not_found(_err: Exception) -> tuple[Any, int]:
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested API endpoint was not found."}), 404
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(500)
    def handle_server_error(_err: Exception) -> tuple[Any, int]:
        return jsonify({"error": "An unexpected internal server error occurred."}), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
