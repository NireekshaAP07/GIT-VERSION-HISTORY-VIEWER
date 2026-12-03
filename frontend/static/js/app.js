(() => {
  "use strict";

  const state = {
    repoPath: "",
    repoInfo: null,
    branches: [],
    selectedBranch: "",
    commits: [],
    selectedCommitHash: null,
    activeView: "commits",
  };

  // DOM Elements
  const els = {
    sidebar: document.getElementById("sidebar"),
    sidebarBackdrop: document.getElementById("sidebarBackdrop"),
    openSidebarBtn: document.getElementById("openSidebarBtn"),
    closeSidebarBtn: document.getElementById("closeSidebarBtn"),

    repoForm: document.getElementById("repoForm"),
    repoPathInput: document.getElementById("repoPathInput"),
    loadRepoBtn: document.getElementById("loadRepoBtn"),
    loadBtnSpinner: document.getElementById("loadBtnSpinner"),

    errorBanner: document.getElementById("errorBanner"),
    errorMessage: document.getElementById("errorMessage"),
    dismissErrorBtn: document.getElementById("dismissErrorBtn"),

    repoInfoCard: document.getElementById("repoInfoCard"),
    repoName: document.getElementById("repoName"),
    repoPathText: document.getElementById("repoPathText"),
    activeBranchName: document.getElementById("activeBranchName"),
    commitCountBadge: document.getElementById("commitCountBadge"),

    navCommits: document.getElementById("navCommits"),
    navBranches: document.getElementById("navBranches"),
    branchCountNav: document.getElementById("branchCountNav"),
    sidebarBranchList: document.getElementById("sidebarBranchList"),

    welcomeState: document.getElementById("welcomeState"),
    loadingState: document.getElementById("loadingState"),
    loadingText: document.getElementById("loadingText"),

    commitsView: document.getElementById("commitsView"),
    commitsSubtitle: document.getElementById("commitsSubtitle"),
    visibleCommitsBadge: document.getElementById("visibleCommitsBadge"),
    commitEmptyState: document.getElementById("commitEmptyState"),
    commitList: document.getElementById("commitList"),

    detailPanel: document.getElementById("detailPanel"),
    detailPlaceholder: document.getElementById("detailPlaceholder"),
    detailLoading: document.getElementById("detailLoading"),
    detailContent: document.getElementById("detailContent"),
    closeDetailBtn: document.getElementById("closeDetailBtn"),
    detailMessage: document.getElementById("detailMessage"),
    detailBody: document.getElementById("detailBody"),
    detailHash: document.getElementById("detailHash"),
    detailAuthor: document.getElementById("detailAuthor"),
    detailDate: document.getElementById("detailDate"),
    detailParents: document.getElementById("detailParents"),
    summaryFiles: document.getElementById("summaryFiles"),
    summaryAdd: document.getElementById("summaryAdd"),
    summaryDel: document.getElementById("summaryDel"),
    changedFilesList: document.getElementById("changedFilesList"),
    diffTruncatedNotice: document.getElementById("diffTruncatedNotice"),
    diffContainer: document.getElementById("diffContainer"),

    branchesView: document.getElementById("branchesView"),
    branchesViewCount: document.getElementById("branchesViewCount"),
    branchesTableContainer: document.getElementById("branchesTableContainer"),
  };

  function showError(msg) {
    els.errorMessage.textContent = msg;
    els.errorBanner.classList.remove("hidden");
  }

  function hideError() {
    els.errorBanner.classList.add("hidden");
  }

  function setLoading(isLoading, message = "Loading...") {
    els.loadRepoBtn.disabled = isLoading;
    els.loadBtnSpinner.classList.toggle("hidden", !isLoading);

    if (isLoading) {
      els.loadingText.textContent = message;
      els.loadingState.classList.remove("hidden");
      els.welcomeState.classList.add("hidden");
      els.commitsView.classList.add("hidden");
      els.branchesView.classList.add("hidden");
    } else {
      els.loadingState.classList.add("hidden");
    }
  }

  function formatDate(isoString) {
    if (!isoString) return "—";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return isoString;
    return date.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || `Request failed (${response.status})`);
    }
    return data;
  }

  function toggleSidebar(open) {
    els.sidebar.classList.toggle("open", open);
    els.sidebarBackdrop.classList.toggle("hidden", !open);
  }

  function switchView(viewName) {
    state.activeView = viewName;
    els.navCommits.classList.toggle("active", viewName === "commits");
    els.navBranches.classList.toggle("active", viewName === "branches");

    if (!state.repoInfo) return;

    els.commitsView.classList.toggle("hidden", viewName !== "commits");
    els.branchesView.classList.toggle("hidden", viewName !== "branches");
    toggleSidebar(false);
  }

  function renderRepoInfo() {
    const info = state.repoInfo;
    if (!info) {
      els.repoInfoCard.classList.add("hidden");
      return;
    }
    els.repoInfoCard.classList.remove("hidden");
    els.repoName.textContent = info.repo_name;
    els.repoPathText.textContent = info.repo_path;
    els.repoPathText.title = info.repo_path;
    els.activeBranchName.textContent = info.current_branch;
    const count = info.commit_count ?? 0;
    els.commitCountBadge.textContent = `${count} commit${count === 1 ? "" : "s"}`;
  }

  function renderBranches() {
    const branches = state.branches;
    els.branchCountNav.textContent = String(branches.length);
    els.branchesViewCount.textContent = `${branches.length} branch${branches.length === 1 ? "" : "es"}`;

    // Sidebar list
    els.sidebarBranchList.innerHTML = "";
    if (!branches.length) {
      const empty = document.createElement("p");
      empty.className = "muted-empty";
      empty.textContent = "No local branches found.";
      els.sidebarBranchList.appendChild(empty);
    } else {
      branches.forEach((branch) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "branch-item";
        if (branch.is_current) btn.classList.add("is-current");
        if (state.selectedBranch === branch.name) btn.classList.add("is-selected");

        const nameWrap = document.createElement("span");
        nameWrap.className = "branch-name-wrap";

        const nameText = document.createElement("span");
        nameText.className = "branch-name-text";
        nameText.textContent = branch.name;
        nameText.title = branch.name;
        nameWrap.appendChild(nameText);
        btn.appendChild(nameWrap);

        if (branch.is_current) {
          const pill = document.createElement("span");
          pill.className = "active-pill";
          pill.textContent = "Active";
          btn.appendChild(pill);
        }

        btn.addEventListener("click", () => selectBranch(branch.name));
        els.sidebarBranchList.appendChild(btn);
      });
    }

    // Dedicated Branches View grid
    els.branchesTableContainer.innerHTML = "";
    if (!branches.length) {
      const empty = document.createElement("p");
      empty.className = "muted-empty";
      empty.textContent = "No local branches found in this repository.";
      els.branchesTableContainer.appendChild(empty);
    } else {
      branches.forEach((branch) => {
        const card = document.createElement("button");
        card.type = "button";
        card.className = "branch-card";
        if (branch.is_current) card.classList.add("is-current");

        const top = document.createElement("div");
        top.className = "branch-card-top";

        const name = document.createElement("span");
        name.className = "branch-card-name";
        name.textContent = branch.name;
        top.appendChild(name);

        if (branch.is_current) {
          const pill = document.createElement("span");
          pill.className = "active-pill";
          pill.textContent = "Active";
          top.appendChild(pill);
        }

        const meta = document.createElement("div");
        meta.className = "branch-card-meta";

        const hash = document.createElement("span");
        hash.className = "mono";
        hash.textContent = branch.commit_hash || "—";

        const date = document.createElement("span");
        date.textContent = formatDate(branch.last_commit_date);

        meta.appendChild(hash);
        meta.appendChild(date);

        card.appendChild(top);
        card.appendChild(meta);
        card.addEventListener("click", () => {
          switchView("commits");
          selectBranch(branch.name);
        });
        els.branchesTableContainer.appendChild(card);
      });
    }
  }

  function renderCommits(branchLabel) {
    const commits = state.commits;
    els.commitsSubtitle.textContent = `Branch: ${branchLabel || "HEAD"} (reverse chronological)`;
    els.visibleCommitsBadge.textContent = String(commits.length);
    els.commitList.innerHTML = "";

    if (!commits.length) {
      els.commitEmptyState.classList.remove("hidden");
      resetDetailPanel();
      return;
    }

    els.commitEmptyState.classList.add("hidden");

    commits.forEach((commit) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "commit-card";
      card.setAttribute("role", "listitem");
      if (state.selectedCommitHash === commit.hash) {
        card.classList.add("active");
      }

      const top = document.createElement("div");
      top.className = "commit-top";

      const msg = document.createElement("span");
      msg.className = "commit-msg";
      msg.textContent = commit.message || "(No commit message)";

      const hash = document.createElement("span");
      hash.className = "commit-hash-pill";
      hash.textContent = commit.short_hash;

      top.appendChild(msg);
      top.appendChild(hash);

      const meta = document.createElement("div");
      meta.className = "commit-meta";

      const author = document.createElement("span");
      author.className = "commit-author";
      author.textContent = commit.author;

      const date = document.createElement("span");
      date.textContent = formatDate(commit.date);

      meta.appendChild(author);
      meta.appendChild(date);

      card.appendChild(top);
      card.appendChild(meta);

      card.addEventListener("click", () => loadCommitDetails(commit.hash));
      els.commitList.appendChild(card);
    });
  }

  function resetDetailPanel() {
    state.selectedCommitHash = null;
    els.detailPlaceholder.classList.remove("hidden");
    els.detailLoading.classList.add("hidden");
    els.detailContent.classList.add("hidden");
  }

  function renderCommitDetails(data) {
    const { commit, stats, files, diffs, diff_truncated: diffTruncated } = data;

    els.detailMessage.textContent = commit.message || "(No commit message)";
    if (commit.body) {
      els.detailBody.textContent = commit.body;
      els.detailBody.classList.remove("hidden");
    } else {
      els.detailBody.classList.add("hidden");
    }

    els.detailHash.textContent = commit.hash;
    els.detailAuthor.textContent = commit.author_email
      ? `${commit.author} <${commit.author_email}>`
      : commit.author;
    els.detailDate.textContent = formatDate(commit.date);
    els.detailParents.textContent = commit.parents.length
      ? commit.parents.map((p) => p.slice(0, 7)).join(", ")
      : "Initial commit (no parent)";

    els.summaryFiles.textContent = `${stats.files_changed} file${stats.files_changed === 1 ? "" : "s"} changed`;
    els.summaryAdd.textContent = `+${stats.additions}`;
    els.summaryDel.textContent = `-${stats.deletions}`;

    // Changed Files List
    els.changedFilesList.innerHTML = "";
    if (!files.length) {
      const empty = document.createElement("p");
      empty.className = "muted-empty";
      empty.textContent = "No file changes recorded in this commit.";
      els.changedFilesList.appendChild(empty);
    } else {
      files.forEach((file) => {
        const row = document.createElement("div");
        row.className = "changed-file-row";

        const info = document.createElement("div");
        info.className = "file-info";

        const status = document.createElement("span");
        status.className = `file-status status-${file.status || "M"}`;
        status.textContent = file.status || "M";

        const path = document.createElement("span");
        path.className = "file-path";
        path.textContent = file.path;
        path.title = file.path;

        info.appendChild(status);
        info.appendChild(path);

        const statsEl = document.createElement("div");
        statsEl.className = "file-stats";
        if (file.is_binary) {
          const bin = document.createElement("span");
          bin.textContent = "binary";
          statsEl.appendChild(bin);
        } else {
          const add = document.createElement("span");
          add.className = "stat-add";
          add.textContent = `+${file.additions}`;
          const del = document.createElement("span");
          del.className = "stat-del";
          del.textContent = `-${file.deletions}`;
          statsEl.appendChild(add);
          statsEl.appendChild(del);
        }

        row.appendChild(info);
        row.appendChild(statsEl);
        els.changedFilesList.appendChild(row);
      });
    }

    // Diff Viewer
    els.diffTruncatedNotice.classList.toggle("hidden", !diffTruncated);
    els.diffContainer.innerHTML = "";

    if (!diffs.length) {
      const empty = document.createElement("p");
      empty.className = "muted-empty";
      empty.textContent = "No text diff available for this commit.";
      els.diffContainer.appendChild(empty);
    } else {
      diffs.forEach((fileDiff) => {
        const block = document.createElement("div");
        block.className = "diff-file-block";

        const header = document.createElement("div");
        header.className = "diff-file-header";
        header.textContent = fileDiff.file;
        block.appendChild(header);

        const linesWrap = document.createElement("div");
        linesWrap.className = "diff-lines";

        fileDiff.lines.forEach((lineObj) => {
          const lineEl = document.createElement("div");
          lineEl.className = `diff-line ${lineObj.type}`;
          lineEl.textContent = lineObj.text || " ";
          linesWrap.appendChild(lineEl);
        });

        block.appendChild(linesWrap);
        els.diffContainer.appendChild(block);
      });
    }

    els.detailPlaceholder.classList.add("hidden");
    els.detailLoading.classList.add("hidden");
    els.detailContent.classList.remove("hidden");
  }

  async function loadCommitDetails(commitHash) {
    state.selectedCommitHash = commitHash;
    renderCommits(state.selectedBranch || state.repoInfo?.current_branch);

    els.detailPlaceholder.classList.add("hidden");
    els.detailContent.classList.add("hidden");
    els.detailLoading.classList.remove("hidden");
    hideError();

    try {
      const params = new URLSearchParams({ path: state.repoPath });
      const data = await apiRequest(
        `/api/commit/${encodeURIComponent(commitHash)}?${params.toString()}`
      );
      renderCommitDetails(data);
    } catch (err) {
      els.detailLoading.classList.add("hidden");
      els.detailPlaceholder.classList.remove("hidden");
      showError(err.message);
    }
  }

  async function selectBranch(branchName) {
    if (!state.repoPath) return;
    state.selectedBranch = branchName;
    renderBranches();
    hideError();

    try {
      const params = new URLSearchParams({
        path: state.repoPath,
        branch: branchName,
      });
      const commitData = await apiRequest(`/api/commits?${params.toString()}`);
      state.commits = commitData.commits || [];
      resetDetailPanel();
      renderCommits(commitData.branch);
      if (state.commits.length > 0) {
        await loadCommitDetails(state.commits[0].hash);
      }
      toggleSidebar(false);
    } catch (err) {
      showError(err.message);
    }
  }

  async function loadRepository(rawPath) {
    const trimmed = rawPath.trim();
    if (!trimmed) {
      showError("Please enter a local Git repository path.");
      return;
    }

    hideError();
    setLoading(true, "Validating repository and reading Git history...");

    try {
      const repoInfo = await apiRequest("/api/repo/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: trimmed }),
      });

      state.repoPath = repoInfo.repo_path;
      state.repoInfo = repoInfo;
      state.selectedBranch = repoInfo.is_detached ? "" : repoInfo.current_branch;

      const params = new URLSearchParams({ path: state.repoPath });
      const [branchesData, commitsData] = await Promise.all([
        apiRequest(`/api/branches?${params.toString()}`),
        apiRequest(`/api/commits?${params.toString()}`),
      ]);

      state.branches = branchesData.branches || [];
      state.commits = commitsData.commits || [];

      els.repoPathInput.value = repoInfo.repo_path;
      renderRepoInfo();
      renderBranches();
      resetDetailPanel();
      renderCommits(commitsData.branch);

      setLoading(false);
      switchView(state.activeView);

      if (state.commits.length > 0) {
        await loadCommitDetails(state.commits[0].hash);
      }
    } catch (err) {
      setLoading(false);
      if (!state.repoInfo) {
        els.welcomeState.classList.remove("hidden");
      } else {
        switchView(state.activeView);
      }
      showError(err.message);
    }
  }

  // Event Listeners
  els.repoForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadRepository(els.repoPathInput.value);
  });

  els.dismissErrorBtn.addEventListener("click", hideError);
  els.navCommits.addEventListener("click", () => switchView("commits"));
  els.navBranches.addEventListener("click", () => switchView("branches"));
  els.openSidebarBtn.addEventListener("click", () => toggleSidebar(true));
  els.closeSidebarBtn.addEventListener("click", () => toggleSidebar(false));
  els.sidebarBackdrop.addEventListener("click", () => toggleSidebar(false));
  els.closeDetailBtn.addEventListener("click", resetDetailPanel);
})();
