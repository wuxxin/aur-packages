#!/usr/bin/env python
"""update-dagu-status.py

Extract detailed release activity, unreleased commits, schema/build touchpoints,
and installed-version delta from dagu-org/dagu into research/dagu-status.md.

The curated system-facing summary and maintenance workflow live separately in
research/dagu-status-summary.md and are updated after running this script.

Usage:
    python scripts/update-dagu-status.py [--days 14] [--since <ref>] [--write]
"""

import argparse
import datetime
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from _git_peek import (
    MissingMakepkgSourceError,
    PeekResult,
    resolve_and_peek_repo,
)

STATUS_OUTPUT_FILE = "research/dagu-status.md"
SUMMARY_DOC_NAME = "dagu-status-summary.md"
PKG_DIR = "dagu"
PKG_NAME = "dagu"
GITHUB_REPO = "dagu-org/dagu"

SEMVER_TAG_RE = re.compile(r"^v\d+\.\d+\.\d+(?:[-.][0-9A-Za-z]+)*$")

# High-signal upstream paths relevant to our mypai Dagu deployment and PKGBUILD.
WATCHED_PATHS: Tuple[Tuple[str, str], ...] = (
    ("DAG YAML schema & spec", "internal/core/spec"),
    ("Config & base defaults", "internal/cmn/config"),
    ("Coordinator, workers & queues", "internal/service/coordinator"),
    ("Scheduler & queues", "internal/service/scheduler"),
    ("MCP server & HTTP API", "internal/service/frontend/api"),
    ("Agent / LLM steps", "internal/agent"),
    ("Web UI & Tailwind build", "ui/package.json"),
    ("Go toolchain & deps", "go.mod"),
    ("Packaged docs & skill", "README_SCHEMA.md"),
)

# Commits matching SYSTEM_RE are always surfaced even if they also mention noise terms.
SYSTEM_RE = re.compile(
    r"\b("
    r"dag|spec|schema|yaml|queue|worker|coordinator|selector|scheduler|cron|"
    r"mcp|api|openapi|sse|webhook|auth|token|secret|env|base\.yaml|config|"
    r"agent|llm|chat|model|prompt|tool|skill|memory|hitl|approval|wait|signal|"
    r"subdag|parallel|repeat|retry|timeout|precondition|handler|step|executor|"
    r"status|log|archive|prune|gc|sqlite|store|persist|ui|frontend|tailwind|"
    r"break|breaking|deprecat|migrat|remove|rename|go\s+1\.\d+"
    r")\b|/mcp|/api/",
    re.IGNORECASE,
)

# Commits matching NOISE_RE (and not SYSTEM_RE) are collapsed into a <details> block.
NOISE_RE = re.compile(
    r"\b("
    r"windows|win32|powershell|macos|darwin|homebrew|brew|desktop|electron|tauri|"
    r"docker|helm|kubernetes|k8s|nix|flake|scoop|chocolatey|"
    r"i18n|translation|typo|readme|badge|sponsor|license|dependabot|renovate|github\s+actions"
    r")\b|^chore\(deps\)|^ci(\(|:)|^docs(\(|:)",
    re.IGNORECASE,
)


@dataclass
class InstalledInfo:
    """Metadata describing the locally installed or packaged Dagu version."""

    label: str
    tag: str
    commit: str
    date: str
    subject: str
    source: str


@dataclass
class CommitEntry:
    """Single git commit metadata row."""

    sha: str
    date: str
    subject: str


def _resolve_scratch_root() -> str:
    """Return top-level scratch/ path (parent root when checked out as a submodule)."""
    parent_scratch = os.path.normpath(os.path.join("..", "..", "scratch"))
    parent_git = os.path.normpath(os.path.join("..", "..", ".git"))
    if os.path.exists(parent_git):
        return parent_scratch
    return "scratch"


def peek_repo_sources(*, fetch: bool = True) -> PeekResult:
    """Resolve and peek dagu-org/dagu via a lightweight blobless bare cache."""
    return resolve_and_peek_repo(
        name="dagu",
        github=GITHUB_REPO,
        branch="main",
        pkg_dir=PKG_DIR,
        src_name="dagu",
        repo_type="tarball",
        scratch_root=_resolve_scratch_root(),
        fetch=fetch,
        strict_pkgbuild=False,
    )


def _git_try(repo_dir: str, *args: str) -> Optional[str]:
    """Run a git command in repo_dir, returning stripped stdout or None on failure."""
    res = subprocess.run(
        ["git", "-C", repo_dir, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return None
    return res.stdout.strip()


def _resolve_ref_info(
    repo_dir: str,
    ref: str,
    label: str,
    source: str,
) -> Optional[InstalledInfo]:
    """Resolve a git tag or commit ref in repo_dir into an InstalledInfo record."""
    sha = _git_try(repo_dir, "rev-parse", "--verify", f"{ref}^{{commit}}")
    if not sha:
        return None
    short_sha = sha[:10]
    meta = _git_try(repo_dir, "log", "-1", "--format=%cs%x09%s", sha) or "\t"
    parts = meta.split("\t", 1)
    date_str = parts[0] if parts else ""
    subject = parts[1] if len(parts) > 1 else ""
    return InstalledInfo(
        label=label,
        tag=ref,
        commit=short_sha,
        date=date_str,
        subject=subject,
        source=source,
    )


def _version_to_tag(ver: str) -> str:
    """Normalize a bare version string (e.g. 2.29.2-1) into a v-prefixed git tag."""
    clean = ver.strip().split("-", 1)[0]
    return clean if clean.startswith("v") else f"v{clean}"


def detect_installed_version(
    repo_dir: str,
    explicit_ref: Optional[str] = None,
) -> Optional[InstalledInfo]:
    """Detect the baseline installed or packaged Dagu release.

    Priority:
      1. Explicit --since <ref>
      2. pacman -Q dagu (or dagu-bin)
      3. `dagu version` CLI output
      4. dagu/PKGBUILD pkgver
    """
    if explicit_ref:
        info = _resolve_ref_info(repo_dir, explicit_ref, explicit_ref, "--since")
        if info:
            return info
        return _resolve_ref_info(
            repo_dir,
            _version_to_tag(explicit_ref),
            explicit_ref,
            "--since",
        )

    for pkg in (PKG_NAME, f"{PKG_NAME}-bin"):
        pac = subprocess.run(
            ["pacman", "-Q", pkg],
            capture_output=True,
            text=True,
            check=False,
        )
        if pac.returncode == 0:
            pkg_line = pac.stdout.strip()
            parts = pkg_line.split()
            if len(parts) >= 2:
                tag = _version_to_tag(parts[1])
                info = _resolve_ref_info(repo_dir, tag, pkg_line, f"pacman -Q {pkg}")
                if info:
                    return info

    cli = subprocess.run(
        ["dagu", "version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if cli.returncode == 0:
        m_cli = re.search(r"v?(\d+\.\d+\.\d+(?:[-.][0-9A-Za-z]+)*)", cli.stdout)
        if m_cli:
            tag = _version_to_tag(m_cli.group(1))
            info = _resolve_ref_info(repo_dir, tag, f"dagu {m_cli.group(1)}", "dagu version")
            if info:
                return info

    pkgbuild_path = os.path.join(PKG_DIR, "PKGBUILD")
    if os.path.isfile(pkgbuild_path):
        try:
            with open(pkgbuild_path, "r", encoding="utf-8") as f:
                content = f.read()
            m_ver = re.search(r"^pkgver=([^\s#]+)", content, re.MULTILINE)
            if m_ver:
                ver_str = m_ver.group(1).strip("'\"")
                tag = _version_to_tag(ver_str)
                info = _resolve_ref_info(repo_dir, tag, f"dagu {ver_str}", pkgbuild_path)
                if info:
                    return info
        except OSError:
            pass

    return None


def rev_count(repo_dir: str, rev_range: str) -> int:
    """Return non-merge commit count for a git revision range."""
    out = _git_try(repo_dir, "rev-list", "--count", "--no-merges", rev_range)
    return int(out) if out and out.isdigit() else 0


def _semver_key(tag: str) -> Tuple[int, int, int, str]:
    """Sort key for vX.Y.Z tags."""
    m = re.match(r"^v(\d+)\.(\d+)\.(\d+)(.*)$", tag)
    if not m:
        return (0, 0, 0, tag)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4))


def get_tags_in_window(
    repo_dir: str,
    days: int,
    installed: Optional[InstalledInfo],
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    """Return SemVer release tags in the rolling window (plus baseline tag if older) and the tag before the window."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    raw = _git_try(
        repo_dir,
        "for-each-ref",
        "--sort=creatordate",
        "--format=%(refname:short)%09%(creatordate:unix)%09%(creatordate:short)",
        "refs/tags",
    )
    all_tags: List[Dict[str, str]] = []
    for line in (raw or "").splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        tag, unix_s, date_s = parts[0], parts[1], parts[2]
        if not SEMVER_TAG_RE.match(tag):
            continue
        try:
            ts = int(unix_s)
        except ValueError:
            continue
        all_tags.append({"tag": tag, "ts": str(ts), "date": date_s})

    # Sort chronologically by commit/tag date, breaking same-day ties by semver.
    all_tags.sort(key=lambda t: (int(t["ts"]), _semver_key(t["tag"])))

    if not all_tags:
        return [], None

    cutoff_ts = int(cutoff.timestamp())
    start_idx: Optional[int] = None
    for idx, item in enumerate(all_tags):
        if int(item["ts"]) >= cutoff_ts:
            start_idx = idx
            break

    if start_idx is None:
        start_idx = max(0, len(all_tags) - 5)

    # Ensure we also span back to the installed tag if it's older than --days.
    if installed is not None:
        for idx, item in enumerate(all_tags):
            if item["tag"] == installed.tag:
                start_idx = min(start_idx, idx)
                break

    prior_tag = all_tags[start_idx - 1]["tag"] if start_idx > 0 else None
    return all_tags[start_idx:], prior_tag


def get_commits(repo_dir: str, rev_range: str) -> List[CommitEntry]:
    """Return non-merge commits in rev_range (newest first)."""
    raw = _git_try(
        repo_dir,
        "log",
        "--no-merges",
        "--format=%h%x09%cs%x09%s",
        rev_range,
    )
    commits: List[CommitEntry] = []
    for line in (raw or "").splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            commits.append(CommitEntry(sha=parts[0], date=parts[1], subject=parts[2]))
    return commits


def classify_commits(commits: List[CommitEntry]) -> Tuple[List[CommitEntry], List[CommitEntry]]:
    """Split commits into (system-relevant, collapsed noise)."""
    relevant: List[CommitEntry] = []
    noise: List[CommitEntry] = []
    for entry in commits:
        if SYSTEM_RE.search(entry.subject):
            relevant.append(entry)
        elif NOISE_RE.search(entry.subject):
            noise.append(entry)
        else:
            relevant.append(entry)
    return relevant, noise


def inspect_watched_touchpoints(
    repo_dir: str,
    base_ref: str,
    head_ref: str,
) -> List[Tuple[str, str, int, int, int]]:
    """Compute diff summary (files, +ins, -dels) for watched system/build paths."""
    rows: List[Tuple[str, str, int, int, int]] = []
    for area, path in WATCHED_PATHS:
        raw = _git_try(repo_dir, "diff", "--numstat", f"{base_ref}..{head_ref}", "--", path)
        files = 0
        ins = 0
        dels = 0
        for line in (raw or "").splitlines():
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            files += 1
            if parts[0].isdigit():
                ins += int(parts[0])
            if parts[1].isdigit():
                dels += int(parts[1])
        rows.append((area, path, files, ins, dels))
    return rows


def _append_commit_list(lines: List[str], commits: List[CommitEntry], empty_msg: str) -> None:
    """Format commits into Markdown bullets, collapsing low-signal noise."""
    if not commits:
        lines.extend([empty_msg, ""])
        return

    relevant, noise = classify_commits(commits)
    if relevant:
        for entry in relevant:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.append("")
    else:
        lines.extend(["*No system-relevant commits in this range.*", ""])

    if noise:
        lines.extend([
            "<details>",
            f"<summary>Filtered-out platform / CI / chore commits ({len(noise)})</summary>",
            "",
        ])
        for entry in noise:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.extend(["", "</details>", ""])


def generate_markdown(
    *,
    repo_dir: str,
    ref: str,
    tags: List[Dict[str, str]],
    prior_tag: Optional[str],
    start_date: str,
    end_date: str,
    days: int,
    installed: Optional[InstalledInfo],
) -> str:
    """Build the complete Markdown report for research/dagu-status.md."""
    today_str = datetime.date.today().strftime("%B %d, %Y")
    main_sha = (_git_try(repo_dir, "rev-parse", "--short=10", ref) or "unknown").strip()
    main_date = (_git_try(repo_dir, "log", "-1", "--format=%cs", ref) or "").strip()

    oldest_tag = tags[0]["tag"]
    newest_tag = tags[-1]["tag"]

    lines: List[str] = [
        "# 📦 Dagu: Detailed Release Activity & Upstream Delta",
        "",
        f"> **Auto-generated by `scripts/update-dagu-status.py`** on {today_str}.",
        f"> Curated system-facing summary & maintenance guide live in [`{SUMMARY_DOC_NAME}`](./{SUMMARY_DOC_NAME}).",
        "",
        f"Window: last **{days} days** ({start_date} – {end_date}) · Tags: **{oldest_tag}** → **{newest_tag}** · Upstream `main`: `{main_sha}` ({main_date}).",
        "",
    ]

    status_by_tag: Dict[str, Tuple[str, int]] = {}
    if installed is not None:
        ahead_main = rev_count(repo_dir, f"{installed.commit}..{ref}")
        behind_main = rev_count(repo_dir, f"{ref}..{installed.commit}")

        for item in tags:
            tag = item["tag"]
            ahead = rev_count(repo_dir, f"{installed.commit}..{tag}")
            behind = rev_count(repo_dir, f"{tag}..{installed.commit}")
            if ahead == 0:
                label = "installed baseline" if tag == installed.tag else "already installed"
            elif behind == 0:
                label = f"new (+{ahead} commits)"
            else:
                label = f"diverged (+{ahead}/-{behind} commits)"
            status_by_tag[tag] = (label, ahead)

        lines.extend([
            "## 🧭 Installed vs. Upstream Status",
            "",
            f"- **Installed / Baseline:** `{installed.label}` (tag `{installed.tag}`, commit `{installed.commit}`, {installed.date}, detected via `{installed.source}`)",
            f"  - Subject: `{installed.subject}`",
            f"- **Latest Release Tag:** `{newest_tag}` ({tags[-1]['date']}) — **+{status_by_tag[newest_tag][1]} commits ahead** (no-merges)",
            f"- **Upstream `main`:** `{main_sha}` ({main_date}) — **+{ahead_main} commits ahead** (no-merges), {behind_main} behind",
            "",
            "| Target | Date | Commits Ahead of Installed | Status |",
            "|---|---|---|---|",
        ])
        for item in tags:
            tag = item["tag"]
            label, ahead = status_by_tag[tag]
            lines.append(f"| `{tag}` | {item['date']} | +{ahead} | {label} |")
        lines.append(f"| `main` (`{main_sha}`) | {main_date} | +{ahead_main} | unreleased tip |")
        lines.append("")

        # Watched subsystem & build touchpoints (baseline -> latest release tag, or main if already on latest tag)
        tp_target = newest_tag if status_by_tag[newest_tag][1] > 0 else ref
        tp_label = newest_tag if status_by_tag[newest_tag][1] > 0 else f"main ({main_sha})"
        touchpoints = inspect_watched_touchpoints(repo_dir, installed.commit, tp_target)
        lines.extend([
            f"### 🔍 System & Build Touchpoints (`{installed.tag}..{tp_label}`)",
            "",
            "| Area | Path | Upstream Diff |",
            "|---|---|---|",
        ])
        for area, path, files, ins, dels in touchpoints:
            diff_str = f"{files} file(s) (`+{ins}/-{dels}`)" if files else "unchanged"
            lines.append(f"| {area} | `{path}` | {diff_str} |")
        lines.extend(["", "---", ""])

    # Unreleased on main
    unrel_commits = get_commits(repo_dir, f"{newest_tag}..{ref}")
    lines.extend([
        f"## 🚧 Unreleased on `main` (`{newest_tag}..{main_sha}`, +{len(unrel_commits)} commits)",
        "",
    ])
    _append_commit_list(lines, unrel_commits, "*No unreleased commits on `main` after the latest tag.*")
    lines.extend(["---", ""])

    # Release-by-release commit log (newest to oldest)
    lines.extend([
        "## 📅 Release-by-Release Commit Log",
        "",
    ])

    tag_ranges: List[Tuple[Dict[str, str], Optional[str]]] = []
    prev = prior_tag
    for item in tags:
        tag_ranges.append((item, prev))
        prev = item["tag"]

    for item, prev_ref in reversed(tag_ranges):
        tag = item["tag"]
        date_str = item["date"]
        badge = f" — *{status_by_tag[tag][0]}*" if tag in status_by_tag else ""
        range_spec = f"{prev_ref}..{tag}" if prev_ref else tag
        commits = get_commits(repo_dir, range_spec)
        lines.append(f"### 🚀 Release `{tag}` ({date_str}, {len(commits)} commits){badge}")
        lines.append("")
        _append_commit_list(lines, commits, "*No non-merge commits in this tag range.*")
        lines.extend(["---", ""])

    return "\n".join(lines)


def main() -> None:
    """Parse CLI arguments and generate the detailed Dagu status report."""
    parser = argparse.ArgumentParser(description="Update detailed Dagu release status report.")
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of rolling days to inspect (default: 14)",
    )
    parser.add_argument(
        "--since",
        type=str,
        default=None,
        help="Explicit baseline tag/commit to compare against (default: auto-detect installed package)",
    )
    parser.add_argument(
        "--write",
        "-w",
        action="store_true",
        help=f"Write directly to {STATUS_OUTPUT_FILE}",
    )
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="Inspect currently cached refs without fetching from remotes",
    )
    args = parser.parse_args()

    try:
        peek = peek_repo_sources(fetch=not args.no_fetch)
    except MissingMakepkgSourceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Using source: {peek.source_kind} ({peek.repo_dir} @ {peek.ref})")
    installed = detect_installed_version(peek.repo_dir, explicit_ref=args.since)
    if installed:
        print(f"Baseline: {installed.label} ({installed.tag} / {installed.commit}, {installed.date}) via {installed.source}")
    else:
        print("Baseline: not detected (pass --since <tag> to compute installed delta)")

    tags, prior_tag = get_tags_in_window(peek.repo_dir, args.days, installed)
    if not tags:
        print("No release tags found.")
        return

    start_date = (datetime.date.today() - datetime.timedelta(days=args.days)).strftime("%B %d, %Y")
    end_date = datetime.date.today().strftime("%B %d, %Y")

    print(f"Found {len(tags)} releases in window ({start_date} – {end_date}):")
    for t in tags:
        print(f"  - {t['tag']} ({t['date']})")

    md_content = generate_markdown(
        repo_dir=peek.repo_dir,
        ref=peek.ref,
        tags=tags,
        prior_tag=prior_tag,
        start_date=start_date,
        end_date=end_date,
        days=args.days,
        installed=installed,
    )

    if args.write:
        with open(STATUS_OUTPUT_FILE, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"\nSuccessfully wrote detailed report to {STATUS_OUTPUT_FILE}!")
        print(f"Next step: review {STATUS_OUTPUT_FILE} and update research/{SUMMARY_DOC_NAME}.")
    else:
        print("\n" + "=" * 50)
        print("Generated Markdown Output Preview:")
        print("=" * 50)
        print(md_content[:2000] + "\n\n... [truncated] ...")


if __name__ == "__main__":
    main()
