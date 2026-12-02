#!/usr/bin/env python
"""update-oh-my-pi-status.py

Extract detailed release notes, unreleased changes, and installed-commit delta
from can1357/oh-my-pi into research/oh-my-pi-status.md.

The curated Executive Summary and workflow notes live separately in
research/oh-my-pi-status-summary.md and are updated after running this script.

Usage:
    python scripts/update-oh-my-pi-status.py [--days 7] [--since <ref>] [--write]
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
    list_tree_subdirs,
    read_blob,
    resolve_and_peek_repo,
    run_cmd,
)

STATUS_OUTPUT_FILE = "research/oh-my-pi-status.md"
SUMMARY_DOC_NAME = "oh-my-pi-status-summary.md"
CAT_ORDER = ["Breaking Changes", "Added", "Changed", "Fixed", "Removed"]


@dataclass
class InstalledInfo:
    """Metadata describing the locally installed or built oh-my-pi commit."""

    label: str
    commit: str
    date: str
    subject: str
    source: str


def peek_repo_sources(*, fetch: bool = True, allow_scratch: bool = False) -> PeekResult:
    """Resolve and peek oh-my-pi sources without mutating oh-my-pi-git/src/oh-my-pi."""
    return resolve_and_peek_repo(
        name="oh-my-pi",
        github="can1357/oh-my-pi",
        branch="main",
        pkg_dir="oh-my-pi-git",
        src_name="oh-my-pi",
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
    short_sha = sha[:11]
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
    """Detect the baseline installed/built oh-my-pi commit.

    Priority:
      1. Explicit --since <ref>
      2. pacman -Q oh-my-pi-git (extracts .g<hash>)
      3. oh-my-pi-git/src/oh-my-pi HEAD
      4. oh-my-pi-git/PKGBUILD pkgver (extracts .g<hash>)
    """
    if explicit_ref:
        return _resolve_commit_info(repo_dir, explicit_ref, explicit_ref, "--since")

    # 1. Installed pacman package
    pac = subprocess.run(
        ["pacman", "-Q", "oh-my-pi-git"],
        capture_output=True,
        text=True,
        check=False,
    )
    if pac.returncode == 0:
        pkg_line = pac.stdout.strip()
        m = re.search(r"\.g([0-9a-f]{7,40})", pkg_line)
        if m:
            info = _resolve_commit_info(repo_dir, m.group(1), pkg_line, "pacman -Q oh-my-pi-git")
            if info:
                return info

    # 2. Local makepkg src checkout
    src_dir = os.path.join("oh-my-pi-git", "src", "oh-my-pi")
    if os.path.isdir(src_dir):
        head = _git_try(src_dir, "rev-parse", "HEAD")
        desc = _git_try(src_dir, "describe", "--tags", "--long") or (head[:11] if head else "")
        if head:
            info = _resolve_commit_info(repo_dir, head, desc, src_dir)
            if info:
                return info

    # 3. PKGBUILD pkgver fallback
    pkgbuild_path = os.path.join("oh-my-pi-git", "PKGBUILD")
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


def rev_count(repo_dir: str, rev_range: str, *, first_parent: bool = False) -> int:
    """Return commit count for a git revision range."""
    args = ["rev-list", "--count"]
    if first_parent:
        args.append("--first-parent")
    args.append(rev_range)
    out = _git_try(repo_dir, *args)
    return int(out) if out and out.isdigit() else 0


def get_tags_in_window(repo_dir: str, days: int) -> List[Dict[str, str]]:
    """Return tags created in the last N days sorted chronologically (oldest to newest)."""
    fmt = "%(creatordate:short)%09%(refname:short)"
    output = run_cmd(["git", "-C", repo_dir, "tag", "-l", "--sort=creatordate", f"--format={fmt}"])

    cutoff_date = (datetime.date.today() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    results: List[Dict[str, str]] = []

    for line in output.splitlines():
        if not line or "\t" not in line:
            continue
        date_str, tag_name = line.split("\t", 1)
        if date_str >= cutoff_date and tag_name.startswith("v"):
            results.append({
                "tag": tag_name,
                "version": tag_name.lstrip("v"),
                "date": date_str,
            })

    return results


def parse_package_changelogs(
    repo_dir: str,
    ref: str,
    target_sections: List[str],
) -> Dict[str, Dict[str, Dict[str, List[str]]]]:
    """Parse packages/*/CHANGELOG.md directly from git objects at `ref`.

    `target_sections` may contain semver strings (e.g. "19.4.1") and/or "Unreleased".
    """
    pkg_subdirs = list_tree_subdirs(repo_dir, ref, "packages")
    data_by_section: Dict[str, Dict[str, Dict[str, List[str]]]] = {s: {} for s in target_sections}
    target_set = set(target_sections)

    for subdir in sorted(pkg_subdirs):
        pkg_name = os.path.basename(subdir)
        content = read_blob(repo_dir, ref, f"{subdir}/CHANGELOG.md")
        if content is None:
            continue

        lines = content.splitlines()
        current_sec: Optional[str] = None
        current_cat: Optional[str] = None

        for line in lines:
            line_str = line.rstrip()
            m_sec = re.match(r"^## \[([^\]]+)\]", line_str)
            if m_sec:
                sec = m_sec.group(1).strip()
                current_sec = sec if sec in target_set else None
                current_cat = None
                continue

            if current_sec:
                m_cat = re.match(r"^### (.*)", line_str)
                if m_cat:
                    current_cat = m_cat.group(1).strip()
                    continue

                if line_str.startswith("- "):
                    cat = current_cat or "Changed"
                    bullet = line_str[2:].strip()
                    if pkg_name not in data_by_section[current_sec]:
                        data_by_section[current_sec][pkg_name] = {}
                    if cat not in data_by_section[current_sec][pkg_name]:
                        data_by_section[current_sec][pkg_name][cat] = []
                    data_by_section[current_sec][pkg_name][cat].append(bullet)

    return data_by_section


def classify_tags_against_installed(
    repo_dir: str,
    tags: List[Dict[str, str]],
    installed: Optional[InstalledInfo],
) -> Tuple[Dict[str, Tuple[str, int, int]], Optional[Dict[str, str]]]:
    """Classify each tag relative to `installed` and identify any partially-installed tag.

    Returns:
        - status_by_tag: tag -> (status_label, ahead_of_installed, behind_installed)
        - partial_tag: the first tag ahead of `installed` if `installed` is ahead of the
          preceding tag (i.e. `installed` landed mid-cycle before `partial_tag`).
    """
    status_by_tag: Dict[str, Tuple[str, int, int]] = {}
    partial_tag: Optional[Dict[str, str]] = None

    if not installed:
        return status_by_tag, None

    prev_tag_name: Optional[str] = None
    for item in tags:
        tag = item["tag"]
        ahead = rev_count(repo_dir, f"{installed.commit}..{tag}")
        behind = rev_count(repo_dir, f"{tag}..{installed.commit}")
        if ahead == 0:
            label = "already installed"
        else:
            prev_behind = rev_count(repo_dir, f"{prev_tag_name}..{installed.commit}") if prev_tag_name else 0
            if partial_tag is None and prev_tag_name and prev_behind > 0:
                total_in_tag = rev_count(repo_dir, f"{prev_tag_name}..{tag}")
                already_pct = int(round((prev_behind / total_in_tag) * 100)) if total_in_tag > 0 else 0
                label = f"partially installed (~{already_pct}% already in build; +{ahead} commits new)"
                partial_tag = item
            else:
                label = f"new (+{ahead} commits)"
        status_by_tag[tag] = (label, ahead, behind)
        prev_tag_name = tag

    return status_by_tag, partial_tag


def get_first_parent_commits(repo_dir: str, rev_range: str) -> List[str]:
    """Return first-parent oneline commits for `rev_range`."""
    out = _git_try(repo_dir, "log", "--first-parent", "--oneline", rev_range)
    return out.splitlines() if out else []


def _append_module_entries(
    lines: List[str],
    pkgs: Dict[str, Dict[str, List[str]]],
    empty_notice: str,
) -> None:
    """Append formatted per-module changelog entries to `lines`."""
    if not pkgs:
        lines.append(empty_notice)
        lines.append("")
        return

    emitted = False
    for pkg_name, cats in sorted(pkgs.items()):
        extra_cats = [c for c in cats if c not in CAT_ORDER and cats[c]]
        ordered_cats = [c for c in CAT_ORDER if c in cats and cats[c]] + sorted(extra_cats)
        if not ordered_cats:
            continue
        emitted = True
        lines.append(f"#### Module: `@oh-my-pi/{pkg_name}`")
        lines.append("")
        for cat in ordered_cats:
            lines.append(f"##### **{cat}**")
            for bullet in cats[cat]:
                lines.append(f"- {bullet}")
            lines.append("")

    if not emitted:
        lines.append(empty_notice)
        lines.append("")


def generate_markdown(
    repo_dir: str,
    ref: str,
    tags: List[Dict[str, str]],
    data_by_section: Dict[str, Dict[str, Dict[str, List[str]]]],
    start_date: str,
    end_date: str,
    days: int,
    installed: Optional[InstalledInfo],
) -> str:
    """Generate the detailed machine-produced status report (no curated summary)."""
    oldest_tag = tags[0]["tag"] if tags else "N/A"
    newest_tag = tags[-1]["tag"] if tags else "N/A"
    main_sha = (_git_try(repo_dir, "rev-parse", "--short=11", ref) or "unknown").strip()
    main_date = (_git_try(repo_dir, "log", "-1", "--format=%cs", ref) or end_date).strip()

    status_by_tag, partial_tag = classify_tags_against_installed(repo_dir, tags, installed)

    lines: List[str] = [
        "# 📦 Oh-My-Pi: Detailed Release Activity & Upstream Delta",
        "",
        f"> **Auto-generated by `scripts/update-oh-my-pi-status.py`** on {end_date}.",
        f"> Curated Executive Summary & workflow guide live in [`{SUMMARY_DOC_NAME}`](./{SUMMARY_DOC_NAME}).",
        "",
        f"Window: last **{days} days** ({start_date} – {end_date}) · Tags: **{oldest_tag}** → **{newest_tag}** · Upstream `main`: `{main_sha}` ({main_date}).",
        "",
    ]

    # Section 1: Installed vs Upstream Status Table
    if installed:
        ahead_main = rev_count(repo_dir, f"{installed.commit}..{ref}")
        behind_main = rev_count(repo_dir, f"{ref}..{installed.commit}")
        lines.extend([
            "## 🧭 Installed vs. Upstream Status",
            "",
            f"- **Installed / Baseline:** `{installed.label}` (commit `{installed.commit}`, {installed.date}, detected via `{installed.source}`)",
            f"  - Subject: `{installed.subject}`",
            f"- **Upstream `main`:** `{main_sha}` ({main_date}) — **+{ahead_main} commits ahead**, {behind_main} behind",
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

        if partial_tag is not None:
            ptag = partial_tag["tag"]
            fp_commits = get_first_parent_commits(repo_dir, f"{installed.commit}..{ptag}")
            total_delta = rev_count(repo_dir, f"{installed.commit}..{ptag}")
            lines.extend([
                f"### 🔍 Exact Commits New in `{ptag}` After `{installed.commit}`",
                "",
                f"`{installed.commit}` landed mid-cycle before `{ptag}` (**{total_delta} total commits**, **{len(fp_commits)} first-parent commits** remain in `{installed.commit}..{ptag}`). Entries in `{ptag}`'s changelog outside these commits are already present in the installed build:",
                "",
            ])
            for commit_line in fp_commits:
                lines.append(f"- `{commit_line}`")
            lines.append("")

        lines.extend(["---", ""])

    # Section 2: Unreleased on main
    unrel_commits = rev_count(repo_dir, f"{newest_tag}..{ref}") if tags else 0
    lines.extend([
        f"## 🚧 Unreleased on `main` (`{newest_tag}..{main_sha}`, +{unrel_commits} commits)",
        "",
    ])
    _append_module_entries(
        lines,
        data_by_section.get("Unreleased", {}),
        "*No `[Unreleased]` changelog entries recorded yet.*",
    )
    lines.extend(["---", ""])

    # Section 3: Release-by-Release Detailed Changelog
    lines.extend([
        "## 📅 Release-by-Release Detailed Changelog",
        "",
    ])

    for item in tags:
        ver = item["version"]
        tag = item["tag"]
        date_str = item["date"]
        pkgs = data_by_section.get(ver, {})
        badge = ""
        if tag in status_by_tag:
            badge = f" — *{status_by_tag[tag][0]}*"

        lines.append(f"### 🚀 Release `{tag}` ({date_str}){badge}")
        lines.append("")
        _append_module_entries(
            lines,
            pkgs,
            "*Maintenance release / CI tag stabilization.*",
        )
        lines.extend(["---", ""])

    return "\n".join(lines)


def main() -> None:
    """Parse CLI arguments and generate the detailed oh-my-pi status report."""
    parser = argparse.ArgumentParser(description="Update detailed oh-my-pi release status report.")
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
        help="Allow falling back to a blobless scratch cache if oh-my-pi-git has no makepkg sources",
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

    tags = get_tags_in_window(peek.repo_dir, args.days)
    if not tags:
        print(f"No release tags found in the last {args.days} days.")
        return

    start_date = (datetime.date.today() - datetime.timedelta(days=args.days)).strftime("%B %d, %Y")
    end_date = datetime.date.today().strftime("%B %d, %Y")

    print(f"Found {len(tags)} releases in the last {args.days} days ({start_date} – {end_date}):")
    for t in tags:
        print(f"  - {t['tag']} ({t['date']})")

    target_sections = [t["version"] for t in tags] + ["Unreleased"]
    data_by_section = parse_package_changelogs(peek.repo_dir, peek.ref, target_sections)

    md_content = generate_markdown(
        repo_dir=peek.repo_dir,
        ref=peek.ref,
        tags=tags,
        data_by_section=data_by_section,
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
