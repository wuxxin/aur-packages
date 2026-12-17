#!/usr/bin/env python
"""update-strata-status.py

Extract detailed release activity, unreleased commits, patch touchpoint diffs,
and installed-commit delta from Niko1221/Strata into research/strata-status.md.

The curated system-facing summary and maintenance workflow live separately in
research/strata-status-summary.md and are updated after running this script.

Usage:
    python scripts/update-strata-status.py [--days 7] [--since <ref>] [--write]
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
    run_cmd,
)

STATUS_OUTPUT_FILE = "research/strata-status.md"
SUMMARY_DOC_NAME = "strata-status-summary.md"
PKG_DIR = "strata-engine-git-hip"
PKG_NAME = "strata-engine-git-hip"
REPO_SRC_NAME = "Strata"
PATCH_FILES = (
    "strata-version-commit.patch",
    "strata-clear-cache.patch",
)

# Commits matching SYSTEM_RE are always surfaced even if they also mention other backends.
SYSTEM_RE = re.compile(
    r"\b("
    r"hip|rocm|gfx10\d*|gfx11\d*|rdna[23]?|amd|kfd|linux|"
    r"serve|server|launch|engine|prefill|decode|expert|quant|"
    r"iq[0-9]|q[2-8]_[0-9a-z]|mxfp4|nvfp4|mtp|draft|dflash|"
    r"cache|spill|nvme|vision|qwen\d*|deepseek|inkling|hy4|"
    r"tool|mcp|sampling|metrics|parallel|slot|batch|kv|pool|avx|cmake"
    r")\b|/v1/",
    re.IGNORECASE,
)

# Commits matching NOISE_RE (and not SYSTEM_RE) are collapsed into a <details> block.
NOISE_RE = re.compile(
    r"\b("
    r"windows|win32|msvc|dx12|strix|halo|arc|b580|b65|sycl|oneapi|"
    r"metal|apple|macos|darwin|arm64|aarch64|neon|780m|890m|integrated|igpu|"
    r"cuda|cu12|cu13|cublas|sm_\d+|rtx\s*\d+|nvidia|blackwell|hopper|ada|ampere|"
    r"r9700|gfx12\d*|rdna4|tauri|desktop\s+app"
    r")\b",
    re.IGNORECASE,
)


@dataclass
class InstalledInfo:
    """Metadata describing the locally installed or built Strata commit."""

    label: str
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


@dataclass
class PatchTouchpoint:
    """Upstream diff impact for one local patch file."""

    patch_name: str
    files: List[str]
    changed_stats: Dict[str, Tuple[int, int]]


def peek_repo_sources(*, fetch: bool = True, allow_scratch: bool = False) -> PeekResult:
    """Resolve and peek Strata sources without mutating strata-engine-git-hip/src/Strata."""
    return resolve_and_peek_repo(
        name="Strata",
        github="Niko1221/Strata",
        branch="main",
        pkg_dir=PKG_DIR,
        src_name=REPO_SRC_NAME,
        repo_type="git",
        fetch=fetch,
        strict_pkgbuild=not allow_scratch,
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


def _resolve_commit_info(repo_dir: str, ref: str, label: str, source: str) -> Optional[InstalledInfo]:
    """Resolve a git ref/sha in repo_dir into an InstalledInfo record."""
    sha = _git_try(repo_dir, "rev-parse", "--verify", f"{ref}^{{commit}}")
    if not sha:
        return None
    short_sha = sha[:9]
    meta = _git_try(repo_dir, "log", "-1", "--format=%cs%x09%s", sha) or "\t"
    parts = meta.split("\t", 1)
    date_str = parts[0] if parts else ""
    subject = parts[1] if len(parts) > 1 else ""
    return InstalledInfo(
        label=label,
        commit=short_sha,
        date=date_str,
        subject=subject,
        source=source,
    )


def detect_installed_commit(repo_dir: str, explicit_ref: Optional[str] = None) -> Optional[InstalledInfo]:
    """Detect the baseline installed/built Strata commit.

    Priority:
      1. Explicit --since <ref>
      2. pacman -Q strata-engine-git-hip (extracts .g<hash>)
      3. strata-engine-git-hip/src/Strata HEAD
      4. strata-engine-git-hip/PKGBUILD pkgver (extracts .g<hash>)
    """
    if explicit_ref:
        return _resolve_commit_info(repo_dir, explicit_ref, explicit_ref, "--since")

    # 1. Installed pacman package
    pac = subprocess.run(
        ["pacman", "-Q", PKG_NAME],
        capture_output=True,
        text=True,
        check=False,
    )
    if pac.returncode == 0:
        pkg_line = pac.stdout.strip()
        m = re.search(r"\.g([0-9a-f]{7,40})", pkg_line)
        if m:
            info = _resolve_commit_info(repo_dir, m.group(1), pkg_line, f"pacman -Q {PKG_NAME}")
            if info:
                return info

    # 2. Local makepkg src checkout
    src_dir = os.path.join(PKG_DIR, "src", REPO_SRC_NAME)
    if os.path.isdir(src_dir):
        head = _git_try(src_dir, "rev-parse", "HEAD")
        desc = _git_try(src_dir, "describe", "--tags", "--long") or (head[:9] if head else "")
        if head:
            info = _resolve_commit_info(repo_dir, head, desc, src_dir)
            if info:
                return info

    # 3. PKGBUILD pkgver fallback
    pkgbuild_path = os.path.join(PKG_DIR, "PKGBUILD")
    if os.path.isfile(pkgbuild_path):
        try:
            with open(pkgbuild_path, "r", encoding="utf-8") as f:
                content = f.read()
            m_ver = re.search(r"^pkgver=([^\s#]+)", content, re.MULTILINE)
            if m_ver:
                ver_str = m_ver.group(1)
                m_hash = re.search(r"\.g([0-9a-f]{7,40})", ver_str)
                if m_hash:
                    return _resolve_commit_info(repo_dir, m_hash.group(1), ver_str, pkgbuild_path)
        except OSError:
            pass

    return None


def rev_count(repo_dir: str, rev_range: str, *, no_merges: bool = False) -> int:
    """Return commit count for a git revision range."""
    args = ["rev-list", "--count"]
    if no_merges:
        args.append("--no-merges")
    args.append(rev_range)
    out = _git_try(repo_dir, *args)
    return int(out) if out and out.isdigit() else 0


def get_tags_in_window(
    repo_dir: str,
    days: int,
    installed: Optional[InstalledInfo],
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    """Return release tags in the rolling window (plus any tags ahead of installed).

    Also returns the tag immediately preceding the first tag in the returned list,
    so commit ranges for the oldest included tag can be bounded accurately.
    """
    fmt = "%(creatordate:short)%09%(refname:short)"
    output = run_cmd(["git", "-C", repo_dir, "tag", "-l", "--sort=creatordate", f"--format={fmt}"])

    cutoff_date = (datetime.date.today() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    all_tags: List[Dict[str, str]] = []
    for line in output.splitlines():
        if not line or "\t" not in line:
            continue
        date_str, tag_name = line.split("\t", 1)
        if tag_name.startswith("v"):
            all_tags.append({
                "tag": tag_name,
                "version": tag_name.lstrip("v"),
                "date": date_str,
            })

    selected_indices: List[int] = []
    for idx, item in enumerate(all_tags):
        in_days = item["date"] >= cutoff_date
        ahead_of_installed = (
            installed is not None and rev_count(repo_dir, f"{installed.commit}..{item['tag']}") > 0
        )
        if in_days or ahead_of_installed:
            selected_indices.append(idx)

    if not selected_indices and all_tags:
        # Always include the latest tag as a reference anchor even during quiet windows.
        selected_indices = [len(all_tags) - 1]

    first_idx = selected_indices[0] if selected_indices else 0
    prior_tag = all_tags[first_idx - 1]["tag"] if first_idx > 0 else None
    results = [all_tags[i] for i in selected_indices]
    return results, prior_tag


def classify_tags_against_installed(
    repo_dir: str,
    tags: List[Dict[str, str]],
    prior_tag: Optional[str],
    installed: Optional[InstalledInfo],
) -> Tuple[Dict[str, Tuple[str, int, int]], Optional[Dict[str, str]]]:
    """Classify each tag relative to `installed` and identify any partially-installed tag."""
    status_by_tag: Dict[str, Tuple[str, int, int]] = {}
    partial_tag: Optional[Dict[str, str]] = None

    if not installed:
        return status_by_tag, None

    prev_tag_name: Optional[str] = prior_tag
    for item in tags:
        tag = item["tag"]
        ahead = rev_count(repo_dir, f"{installed.commit}..{tag}", no_merges=True)
        behind = rev_count(repo_dir, f"{tag}..{installed.commit}", no_merges=True)
        if ahead == 0:
            label = "already installed"
        else:
            prev_behind = (
                rev_count(repo_dir, f"{prev_tag_name}..{installed.commit}", no_merges=True)
                if prev_tag_name
                else 0
            )
            if partial_tag is None and prev_tag_name and prev_behind > 0:
                total_in_tag = rev_count(repo_dir, f"{prev_tag_name}..{tag}", no_merges=True)
                already_pct = int(round((prev_behind / total_in_tag) * 100)) if total_in_tag > 0 else 0
                label = f"partially installed (~{already_pct}% already in build; +{ahead} commits new)"
                partial_tag = item
            else:
                label = f"new (+{ahead} commits)"
        status_by_tag[tag] = (label, ahead, behind)
        prev_tag_name = tag

    return status_by_tag, partial_tag


def get_commits(repo_dir: str, rev_range: str) -> List[CommitEntry]:
    """Return non-merge commits in `rev_range` (newest first)."""
    out = _git_try(
        repo_dir,
        "log",
        "--no-merges",
        "--date=short",
        "--format=%h%x09%ad%x09%s",
        rev_range,
    )
    if not out:
        return []
    entries: List[CommitEntry] = []
    for line in out.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            entries.append(CommitEntry(sha=parts[0], date=parts[1], subject=parts[2]))
    return entries


def split_commits_by_relevance(commits: List[CommitEntry]) -> Tuple[List[CommitEntry], List[CommitEntry]]:
    """Split commits into (relevant, filtered_noise) for our dual-RDNA Linux host."""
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


def _parse_patch_targets(patch_path: str) -> List[str]:
    """Extract target file paths touched by a unified diff patch."""
    files: List[str] = []
    try:
        with open(patch_path, "r", encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^diff --git a/(.+?) b/(.+)$", line.strip())
                if m:
                    path = m.group(2)
                    if path not in files:
                        files.append(path)
    except OSError:
        pass
    return files


def inspect_patch_touchpoints(
    repo_dir: str,
    base_ref: str,
    target_ref: str,
) -> List[PatchTouchpoint]:
    """Check whether upstream modified any files touched by local package patches."""
    results: List[PatchTouchpoint] = []
    for patch_name in PATCH_FILES:
        patch_path = os.path.join(PKG_DIR, patch_name)
        files = _parse_patch_targets(patch_path)
        changed_stats: Dict[str, Tuple[int, int]] = {}
        if files:
            out = _git_try(repo_dir, "diff", "--numstat", f"{base_ref}..{target_ref}", "--", *files)
            if out:
                for line in out.splitlines():
                    parts = line.split("\t")
                    if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
                        changed_stats[parts[2]] = (int(parts[0]), int(parts[1]))
        results.append(PatchTouchpoint(patch_name=patch_name, files=files, changed_stats=changed_stats))
    return results


def _append_commit_list(lines: List[str], commits: List[CommitEntry], empty_notice: str) -> None:
    """Append system-relevant commits plus a collapsed noise section."""
    if not commits:
        lines.append(empty_notice)
        lines.append("")
        return

    relevant, noise = split_commits_by_relevance(commits)
    if relevant:
        for c in relevant:
            lines.append(f"- `{c.sha}` ({c.date}) {c.subject}")
        lines.append("")
    else:
        lines.append("*No system-relevant commits in this range.*")
        lines.append("")

    if noise:
        lines.append("<details>")
        lines.append(f"<summary>Filtered-out platform / other-GPU commits ({len(noise)})</summary>")
        lines.append("")
        for c in noise:
            lines.append(f"- `{c.sha}` ({c.date}) {c.subject}")
        lines.append("")
        lines.append("</details>")
        lines.append("")


def generate_markdown(
    repo_dir: str,
    ref: str,
    tags: List[Dict[str, str]],
    prior_tag: Optional[str],
    start_date: str,
    end_date: str,
    days: int,
    installed: Optional[InstalledInfo],
) -> str:
    """Generate the detailed machine-produced Strata status report."""
    oldest_tag = tags[0]["tag"] if tags else "N/A"
    newest_tag = tags[-1]["tag"] if tags else "N/A"
    main_sha = (_git_try(repo_dir, "rev-parse", "--short=9", ref) or "unknown").strip()
    main_date = (_git_try(repo_dir, "log", "-1", "--format=%cs", ref) or end_date).strip()

    status_by_tag, partial_tag = classify_tags_against_installed(repo_dir, tags, prior_tag, installed)

    lines: List[str] = [
        "# 📦 Strata: Detailed Release Activity & Upstream Delta",
        "",
        f"> **Auto-generated by `scripts/update-strata-status.py`** on {end_date}.",
        f"> Curated system-facing summary & maintenance guide live in [`{SUMMARY_DOC_NAME}`](./{SUMMARY_DOC_NAME}).",
        "",
        f"Window: last **{days} days** ({start_date} – {end_date}) · Tags: **{oldest_tag}** → **{newest_tag}** · Upstream `main`: `{main_sha}` ({main_date}).",
        "",
    ]

    # Section 1: Installed vs Upstream Status Table + Patch Touchpoints
    if installed:
        ahead_main = rev_count(repo_dir, f"{installed.commit}..{ref}", no_merges=True)
        behind_main = rev_count(repo_dir, f"{ref}..{installed.commit}", no_merges=True)
        lines.extend([
            "## 🧭 Installed vs. Upstream Status",
            "",
            f"- **Installed / Baseline:** `{installed.label}` (commit `{installed.commit}`, {installed.date}, detected via `{installed.source}`)",
            f"  - Subject: `{installed.subject}`",
            f"- **Upstream `main`:** `{main_sha}` ({main_date}) — **+{ahead_main} commits ahead** (no-merges), {behind_main} behind",
            "",
            "| Target | Date | Commits Ahead of Installed | Status |",
            "|---|---|---|---|",
        ])
        for item in tags:
            tag = item["tag"]
            label, ahead, _ = status_by_tag[tag]
            lines.append(f"| `{tag}` | {item['date']} | +{ahead} | {label} |")
        lines.append(f"| `main` (`{main_sha}`) | {main_date} | +{ahead_main} | unreleased tip |")
        lines.append("")

        # Patch touchpoints
        touchpoints = inspect_patch_touchpoints(repo_dir, installed.commit, ref)
        lines.extend([
            f"### 🩹 Local Patch Touchpoints (`{installed.commit}..{main_sha}`)",
            "",
            "| Patch | Target Files | Upstream Diff |",
            "|---|---|---|",
        ])
        for tp in touchpoints:
            files_str = ", ".join(f"`{p}`" for p in tp.files) if tp.files else "*none parsed*"
            if tp.changed_stats:
                diff_parts = [f"`{p}` (`+{ins}/-{dels}`)" for p, (ins, dels) in tp.changed_stats.items()]
                diff_str = ", ".join(diff_parts)
            else:
                diff_str = "unchanged (0 lines)"
            lines.append(f"| `{tp.patch_name}` | {files_str} | {diff_str} |")
        lines.append("")

        if partial_tag is not None:
            ptag = partial_tag["tag"]
            pcommits = get_commits(repo_dir, f"{installed.commit}..{ptag}")
            lines.extend([
                f"### 🔍 Exact Commits New in `{ptag}` After `{installed.commit}`",
                "",
                f"`{installed.commit}` landed mid-cycle before `{ptag}` (**{len(pcommits)} non-merge commits** remain in `{installed.commit}..{ptag}`):",
                "",
            ])
            _append_commit_list(lines, pcommits, "*No commits remaining.*")

        lines.extend(["---", ""])

    # Section 2: Unreleased on main
    unrel_commits = get_commits(repo_dir, f"{newest_tag}..{ref}") if tags else []
    lines.extend([
        f"## 🚧 Unreleased on `main` (`{newest_tag}..{main_sha}`, +{len(unrel_commits)} commits)",
        "",
    ])
    _append_commit_list(lines, unrel_commits, "*No unreleased commits on `main` after the latest tag.*")
    lines.extend(["---", ""])

    # Section 3: Release-by-Release Commit Log (newest to oldest)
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
        badge = ""
        if tag in status_by_tag:
            badge = f" — *{status_by_tag[tag][0]}*"
        range_spec = f"{prev_ref}..{tag}" if prev_ref else tag
        commits = get_commits(repo_dir, range_spec)
        lines.append(f"### 🚀 Release `{tag}` ({date_str}, {len(commits)} commits){badge}")
        lines.append("")
        _append_commit_list(lines, commits, "*No non-merge commits in this tag range.*")
        lines.extend(["---", ""])

    return "\n".join(lines)


def main() -> None:
    """Parse CLI arguments and generate the detailed Strata status report."""
    parser = argparse.ArgumentParser(description="Update detailed Strata release status report.")
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of rolling days to inspect (default: 7)",
    )
    parser.add_argument(
        "--since",
        type=str,
        default=None,
        help="Explicit baseline commit/tag to compare against (default: auto-detect installed package)",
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
    parser.add_argument(
        "--allow-scratch",
        action="store_true",
        help="Allow falling back to a blobless scratch cache if strata-engine-git-hip has no makepkg sources",
    )
    args = parser.parse_args()

    try:
        peek = peek_repo_sources(fetch=not args.no_fetch, allow_scratch=args.allow_scratch)
    except MissingMakepkgSourceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Using source: {peek.source_kind} ({peek.repo_dir} @ {peek.ref})")
    installed = detect_installed_commit(peek.repo_dir, explicit_ref=args.since)
    if installed:
        print(f"Baseline: {installed.label} ({installed.commit}, {installed.date}) via {installed.source}")
    else:
        print("Baseline: not detected (pass --since <commit> to compute installed delta)")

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
