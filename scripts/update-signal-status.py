#!/usr/bin/env python
"""update-signal-status.py

Track upstream and AUR releases for the Signal stack (`signal-cli` and
`libsignal-client` / `signalapp/libsignal`), compare installed vs. AUR vs.
upstream SemVer tags and branch tips, verify `signal-cli`'s expected
`libsignal` JNI version, and extract Signal feature / JSON-RPC changelogs into
`research/signal-status.md`.

The curated mypai-facing summary and maintenance workflow live separately in
`research/signal-status-summary.md` and are updated after running this script.

Usage:
    python scripts/update-signal-status.py [--days 30] [--write] [--no-fetch]
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from _git_peek import (
    PeekResult,
    read_blob,
    resolve_and_peek_repo,
)

STATUS_OUTPUT_FILE = "research/signal-status.md"
SUMMARY_DOC_NAME = "signal-status-summary.md"
AUR_INFO_URL = "https://aur.archlinux.org/rpc/v5/info?arg[]=signal-cli&arg[]=libsignal-client"

SEMVER_TAG_RE = re.compile(r"^v\d+\.\d+\.\d+(?:\.\d+)?$")

# Signal features & JSON-RPC capabilities relevant to mypai-principal-gateway.
SYSTEM_RE = re.compile(
    r"\b("
    r"json-?rpc|rpc|daemon|socket|http|tcp|sse|subscribe|receive|send|"
    r"poll|vote|reaction|react|quote|reply|edit|delete|remote\s*delete|pin|unpin|"
    r"mention|style|format|markdown|spoiler|bold|italic|monospace|"
    r"voice|audio|attachment|preview|link\s*preview|sticker|gif|caption|view-?once|"
    r"typing|receipt|read\s*receipt|sync|note\s*to\s*self|story|stories|group|admin|"
    r"contact|profile|username|phone|link|device|register|verify|captcha|account|"
    r"backup|restore|archive|key|trust|identity|safety\s*number|sealed\s*sender|"
    r"libsignal|jni|java|protocol|pqxdh|spqr|kyber|zkgroup|call|chat|cds|svr|"
    r"break|breaking|deprecat|remove|rename|upgrade|bump|version"
    r")\b",
    re.IGNORECASE,
)

# Platform / binding noise not used by Linux JVM signal-cli.
NOISE_RE = re.compile(
    r"\b("
    r"swift|ios|xcode|cocoapods|macos|darwin|apple|android|ndk|gradle-wrapper|"
    r"node|nodejs|typescript|electron|wasm|windows|win32|msvc|arm64|aarch64|"
    r"docker|homebrew|brew|winget|flake|nix|snap|flatpak|"
    r"ci|github\s+actions|workflow|dependabot|renovate|clippy|rustfmt|typo|translation|i18n"
    r")\b|^ci(\(|:)|^chore\(deps\)|^docs(\(|:)|^test(\(|:)|^swift(\(|:)|^node(\(|:)|^android(\(|:)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ComponentSpec:
    """Configuration for one tracked Signal upstream repository."""

    key: str
    aur_pkg: str
    alt_pkgs: Tuple[str, ...]
    github: str
    branch: str
    cache_name: str
    watched_paths: Tuple[Tuple[str, str], ...]


COMPONENTS: Tuple[ComponentSpec, ...] = (
    ComponentSpec(
        key="signal-cli",
        aur_pkg="signal-cli",
        alt_pkgs=("signal-cli", "signal-cli-native", "signal-cli-bin", "signal-cli-native-bin"),
        github="AsamK/signal-cli",
        branch="master",
        cache_name="signal-cli",
        watched_paths=(
            ("JSON-RPC daemon & API (:20888)", "src/main/java/org/asamk/signal/jsonrpc"),
            ("CLI / RPC commands", "src/main/java/org/asamk/signal/commands"),
            ("Signal manager & protocol features", "lib/src/main/java/org/asamk/signal/manager"),
            ("Gradle / libsignal version pins", "gradle"),
            ("Upstream changelog", "CHANGELOG.md"),
        ),
    ),
    ComponentSpec(
        key="libsignal",
        aur_pkg="libsignal-client",
        alt_pkgs=("libsignal-client",),
        github="signalapp/libsignal",
        branch="main",
        cache_name="libsignal",
        watched_paths=(
            ("Java / JNI bridge (used by signal-cli)", "rust/bridge/jni"),
            ("Java client bindings", "java"),
            ("Core Signal protocol", "rust/protocol"),
            ("Network / CDS / SVR / chat transport", "rust/net"),
            ("ZKGroup / credentials", "rust/zkgroup"),
        ),
    ),
)


@dataclass
class PkgStatus:
    """Installed vs. AUR version state for one Signal package."""

    pkg_name: str
    installed_pkg: Optional[str]
    installed_ver: Optional[str]
    installed_tag: Optional[str]
    aur_ver: Optional[str]
    aur_tag: Optional[str]
    aur_ood: Optional[int]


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


def _run_cmd(cmd: List[str]) -> Optional[str]:
    """Run a subprocess command and return stripped stdout on exit 0, else None."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None
    if res.returncode != 0:
        return None
    return res.stdout.strip()


def _git_try(repo_dir: str, *args: str) -> Optional[str]:
    """Run a git command in repo_dir, returning stripped stdout or None on failure."""
    return _run_cmd(["git", "-C", repo_dir, *args])


def _pkgver_to_tag(ver: Optional[str]) -> Optional[str]:
    """Normalize an Arch/AUR pkgver-pkgrel (e.g. '0.14.10-1') into a v-prefixed git tag."""
    if not ver:
        return None
    base = ver.strip().split(":", 1)[-1].split("-", 1)[0]
    if not base:
        return None
    return base if base.startswith("v") else f"v{base}"


def _detect_installed(candidates: Tuple[str, ...]) -> Tuple[Optional[str], Optional[str]]:
    """Return (pkg_name, version) for the first installed package in candidates."""
    for pkg in candidates:
        out = _run_cmd(["pacman", "-Q", pkg])
        if out:
            parts = out.split()
            if len(parts) >= 2:
                return parts[0], parts[1]
    return None, None


def _fetch_aur_info() -> Dict[str, Tuple[Optional[str], Optional[int]]]:
    """Fetch AUR RPC v5 metadata for signal-cli and libsignal-client."""
    req = urllib.request.Request(AUR_INFO_URL, headers={"User-Agent": "mypai-update-signal-status/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        print(f"  [warn] failed to query AUR RPC: {exc}")
        return {}
    out: Dict[str, Tuple[Optional[str], Optional[int]]] = {}
    for item in data.get("results", []):
        name = item.get("Name")
        if name:
            out[name] = (item.get("Version"), item.get("OutOfDate"))
    return out


def _extract_libsignal_pin(repo_dir: str, ref: str) -> Optional[str]:
    """Extract the libsignal-service / libsignal-client version pinned by signal-cli at git ref."""
    for path in ("gradle/libs.versions.toml", "lib/build.gradle.kts", "build.gradle.kts"):
        blob = read_blob(repo_dir, ref, path)
        if not blob:
            continue
        m = re.search(r'signal-service\s*=\s*"([^"]+)"', blob, re.IGNORECASE)
        if m:
            return f"signal-service {m.group(1)}"
        m2 = re.search(r'libsignal(?:Client|-client)?\s*=\s*"([^"]+)"', blob, re.IGNORECASE)
        if m2:
            return m2.group(1)
        m3 = re.search(r"org\.signal:libsignal-client:([0-9][0-9A-Za-z._-]+)", blob)
        if m3:
            return m3.group(1)
    return None


def _extract_changelog_section(changelog: Optional[str], tag: str) -> Optional[str]:
    """Extract the Markdown section for a specific release tag from CHANGELOG.md."""
    if not changelog:
        return None
    ver = tag.lstrip("v")
    pattern = re.compile(
        rf"^##\s+\[?v?{re.escape(ver)}\]?.*$",
        re.MULTILINE,
    )
    m = pattern.search(changelog)
    if not m:
        return None
    start = m.end()
    m_next = re.search(r"^##\s+", changelog[start:], re.MULTILINE)
    body = changelog[start : start + m_next.start()] if m_next else changelog[start:]
    # Demote nested ### headings inside the extracted changelog to bold labels.
    body = re.sub(r"^###\s+(.+)$", r"**\1**", body, flags=re.MULTILINE)
    cleaned = body.strip()
    return cleaned or None


def peek_component_repo(spec: ComponentSpec, *, fetch: bool) -> PeekResult:
    """Maintain and resolve a lightweight blobless bare cache in top-level scratch/."""
    return resolve_and_peek_repo(
        name=spec.cache_name,
        github=spec.github,
        branch=spec.branch,
        pkg_dir="",
        src_name=spec.cache_name,
        repo_type="tarball",
        scratch_root=_resolve_scratch_root(),
        fetch=fetch,
        strict_pkgbuild=False,
    )


def rev_count(repo_dir: str, rev_range: str) -> int:
    """Return non-merge commit count for a git revision range."""
    out = _git_try(repo_dir, "rev-list", "--count", "--no-merges", rev_range)
    return int(out) if out and out.isdigit() else 0


def _semver_key(tag: str) -> Tuple[int, ...]:
    """Sort key for vX.Y.Z(.W) tags."""
    parts = [int(p) for p in tag.lstrip("v").split(".") if p.isdigit()]
    return tuple(parts)


def _ref_exists(repo_dir: str, ref: Optional[str]) -> bool:
    """Return True if ref resolves to a commit in repo_dir."""
    if not ref:
        return False
    return _git_try(repo_dir, "rev-parse", "--verify", f"{ref}^{{commit}}") is not None


def get_semver_tags(
    repo_dir: str,
    days: int,
    include_tags: List[Optional[str]],
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    """Return SemVer tags in the rolling window (expanded to cover include_tags) plus prior tag."""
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

    wanted = {t for t in include_tags if t}
    for idx, item in enumerate(all_tags):
        if item["tag"] in wanted:
            start_idx = min(start_idx, idx)

    prior_tag = all_tags[start_idx - 1]["tag"] if start_idx > 0 else None
    return all_tags[start_idx:], prior_tag


def get_commits(repo_dir: str, rev_range: str) -> List[CommitEntry]:
    """Return non-merge commits in rev_range (newest first)."""
    raw = _git_try(repo_dir, "log", "--no-merges", "--format=%h%x09%cs%x09%s", rev_range)
    commits: List[CommitEntry] = []
    for line in (raw or "").splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            commits.append(CommitEntry(sha=parts[0], date=parts[1], subject=parts[2]))
    return commits


def classify_commits(commits: List[CommitEntry]) -> Tuple[List[CommitEntry], List[CommitEntry]]:
    """Split commits into (signal-feature-relevant, collapsed platform/CI noise)."""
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


def inspect_watched_paths(
    repo_dir: str,
    base_ref: str,
    head_ref: str,
    watched_paths: Tuple[Tuple[str, str], ...],
) -> List[Tuple[str, str, int, int, int]]:
    """Return (area, path, files, +ins, -dels) stats for watched paths."""
    rows: List[Tuple[str, str, int, int, int]] = []
    for area, path in watched_paths:
        raw = _git_try(repo_dir, "diff", "--numstat", f"{base_ref}..{head_ref}", "--", path)
        files = ins = dels = 0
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
    """Append Markdown bullets for relevant commits and collapse platform/CI noise."""
    if not commits:
        lines.extend([empty_msg, ""])
        return

    relevant, noise = classify_commits(commits)
    if relevant:
        for entry in relevant:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.append("")
    else:
        lines.extend(["*No Signal-feature-relevant commits in this range.*", ""])

    if noise:
        lines.extend([
            "<details>",
            f"<summary>Filtered-out platform / mobile / CI commits ({len(noise)})</summary>",
            "",
        ])
        for entry in noise:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.extend(["", "</details>", ""])


def generate_markdown(
    *,
    days: int,
    start_date: str,
    end_date: str,
    statuses: Dict[str, PkgStatus],
    peeks: Dict[str, PeekResult],
) -> str:
    """Build the complete Markdown report for research/signal-status.md."""
    today_str = datetime.date.today().strftime("%B %d, %Y")
    lines: List[str] = [
        "# 📦 Signal (`signal-cli` & `libsignal`): Detailed Release Activity & Upstream Delta",
        "",
        f"> **Auto-generated by `scripts/update-signal-status.py`** on {today_str}.",
        f"> Curated mypai-facing summary & maintenance guide live in [`{SUMMARY_DOC_NAME}`](./{SUMMARY_DOC_NAME}).",
        "",
        f"Window: last **{days} days** ({start_date} – {end_date}) · Tracks `AsamK/signal-cli` and `signalapp/libsignal` (`libsignal-client`).",
        "",
        "## 🧭 Installed vs. AUR & Upstream Status",
        "",
        "| Package | Installed (`pacman -Q`) | Latest AUR | Latest Upstream Tag | Upstream Branch Ahead of Installed |",
        "|---|---|---|---|---|",
    ]

    tags_by_key: Dict[str, Tuple[List[Dict[str, str]], Optional[str]]] = {}
    for spec in COMPONENTS:
        st = statuses[spec.key]
        peek = peeks[spec.key]
        tags, prior = get_semver_tags(peek.repo_dir, days, [st.installed_tag, st.aur_tag])
        tags_by_key[spec.key] = (tags, prior)

        latest_up = tags[-1]["tag"] if tags else "n/a"
        tip_sha = _git_try(peek.repo_dir, "rev-parse", "--short=9", peek.ref) or "unknown"
        if _ref_exists(peek.repo_dir, st.installed_tag):
            ahead = f"+{rev_count(peek.repo_dir, f'{st.installed_tag}..{peek.ref}')} (`{spec.branch}` `{tip_sha}`)"
        else:
            ahead = f"`{spec.branch}` `{tip_sha}`"

        inst_lbl = f"{st.installed_pkg} {st.installed_ver}" if st.installed_pkg else (st.installed_ver or "not installed")
        aur_lbl = st.aur_ver or "n/a"
        if st.aur_ood:
            aur_lbl += " (OOD)"
        lines.append(f"| `{spec.aur_pkg}` | `{inst_lbl}` | `{aur_lbl}` | `{latest_up}` | {ahead} |")

    # Check libsignal JNI pin compatibility in signal-cli
    scli_peek = peeks["signal-cli"]
    scli_st = statuses["signal-cli"]
    scli_tags = tags_by_key["signal-cli"][0]
    scli_latest_tag = scli_tags[-1]["tag"] if scli_tags else None
    lines.extend(["", "### 🔗 `signal-cli` ↔ `libsignal-client` JNI Compatibility Check", ""])
    pin_refs: List[Tuple[str, Optional[str]]] = [
        ("Installed `signal-cli`", scli_st.installed_tag),
        ("Latest AUR `signal-cli`", scli_st.aur_tag),
        ("Latest upstream tag", scli_latest_tag),
        ("Upstream `master`", scli_peek.ref),
    ]
    seen_labels: set[str] = set()
    for lbl, ref_cand in pin_refs:
        if not ref_cand or not _ref_exists(scli_peek.repo_dir, ref_cand):
            continue
        key = f"{lbl}:{ref_cand}"
        if key in seen_labels:
            continue
        seen_labels.add(key)
        pin = _extract_libsignal_pin(scli_peek.repo_dir, ref_cand)
        lines.append(f"- **{lbl} (`{ref_cand}`):** pins `libsignal-client` = `{pin or 'unknown'}`")
    lines.extend(["", "---", ""])

    # Per-component detailed deltas
    for spec in COMPONENTS:
        st = statuses[spec.key]
        peek = peeks[spec.key]
        tags, prior = tags_by_key[spec.key]
        tip_sha = _git_try(peek.repo_dir, "rev-parse", "--short=9", peek.ref) or "unknown"
        tip_date = _git_try(peek.repo_dir, "log", "-1", "--format=%cs", peek.ref) or ""
        newest_tag = tags[-1]["tag"] if tags else None

        lines.extend([
            f"## 🔹 `{spec.aur_pkg}` (`{spec.github}`)",
            "",
            f"- **Installed:** `{st.installed_ver or 'not installed'}` (tag `{st.installed_tag or 'n/a'}`)",
            f"- **Latest AUR:** `{st.aur_ver or 'n/a'}` (tag `{st.aur_tag or 'n/a'}`)",
            f"- **Upstream `{spec.branch}`:** `{tip_sha}` ({tip_date})",
            "",
        ])

        has_inst = _ref_exists(peek.repo_dir, st.installed_tag)
        tp_target = newest_tag if (newest_tag and newest_tag != st.installed_tag) else peek.ref
        tp_label = newest_tag if (newest_tag and newest_tag != st.installed_tag) else f"{spec.branch} ({tip_sha})"
        if has_inst and st.installed_tag:
            tp_rows = inspect_watched_paths(peek.repo_dir, st.installed_tag, tp_target, spec.watched_paths)
            lines.extend([
                f"### 🔍 Watched Subsystem Diff (`{st.installed_tag}..{tp_label}`)",
                "",
                "| Area | Path | Upstream Diff |",
                "|---|---|---|",
            ])
            for area, path, files, ins, dels in tp_rows:
                diff_str = f"{files} file(s) (`+{ins}/-{dels}`)" if files else "unchanged"
                lines.append(f"| {area} | `{path}` | {diff_str} |")
            lines.append("")

        changelog_blob = read_blob(peek.repo_dir, peek.ref, "CHANGELOG.md") if spec.key == "signal-cli" else None

        if tags:
            tag_ranges: List[Tuple[Dict[str, str], Optional[str]]] = []
            prev = prior
            for item in tags:
                tag_ranges.append((item, prev))
                prev = item["tag"]

            for item, prev_ref in reversed(tag_ranges):
                tag = item["tag"]
                if tag == st.installed_tag:
                    badge = " — *installed baseline*"
                elif tag == st.aur_tag:
                    badge = " — *latest AUR*"
                elif has_inst and st.installed_tag and rev_count(peek.repo_dir, f"{st.installed_tag}..{tag}") > 0:
                    badge = " — *newer than installed*"
                else:
                    badge = " — *already installed*"
                range_spec = f"{prev_ref}..{tag}" if prev_ref else tag
                commits = get_commits(peek.repo_dir, range_spec)
                lines.append(f"### 🚀 Release `{tag}` ({item['date']}, {len(commits)} commits){badge}")
                lines.append("")

                cl_sec = _extract_changelog_section(changelog_blob, tag)
                if cl_sec:
                    lines.extend(["#### Upstream `CHANGELOG.md`", "", cl_sec, ""])

                _append_commit_list(lines, commits, "*No non-merge commits in this tag range.*")

        if newest_tag:
            unrel = get_commits(peek.repo_dir, f"{newest_tag}..{peek.ref}")
            lines.extend([
                f"### 🚧 Unreleased on `{spec.branch}` (`{newest_tag}..{tip_sha}`, +{len(unrel)} commits)",
                "",
            ])
            _append_commit_list(lines, unrel, f"*No unreleased commits on `{spec.branch}` after `{newest_tag}`.*")

        lines.extend(["---", ""])

    return "\n".join(lines)


def main() -> None:
    """Parse CLI arguments and generate the detailed Signal stack status report."""
    parser = argparse.ArgumentParser(
        description="Update detailed signal-cli & libsignal release status report."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of rolling days to inspect (default: 30)",
    )
    parser.add_argument(
        "--since-signal-cli",
        type=str,
        default=None,
        help="Override installed signal-cli version/tag baseline",
    )
    parser.add_argument(
        "--since-libsignal",
        type=str,
        default=None,
        help="Override installed libsignal-client version/tag baseline",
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
        help="Inspect currently cached git refs without fetching remotes or AUR RPC",
    )
    args = parser.parse_args()

    since_map: Dict[str, Optional[str]] = {
        "signal-cli": args.since_signal_cli,
        "libsignal": args.since_libsignal,
    }
    aur_info = {} if args.no_fetch else _fetch_aur_info()

    statuses: Dict[str, PkgStatus] = {}
    peeks: Dict[str, PeekResult] = {}
    for spec in COMPONENTS:
        print(f"Checking {spec.aur_pkg} ({spec.github})...")
        inst_pkg, inst_ver = _detect_installed(spec.alt_pkgs)
        if since_map[spec.key]:
            inst_pkg = None
            inst_ver = since_map[spec.key]
        aur_ver, aur_ood = aur_info.get(spec.aur_pkg, (None, None))
        statuses[spec.key] = PkgStatus(
            pkg_name=spec.aur_pkg,
            installed_pkg=inst_pkg,
            installed_ver=inst_ver,
            installed_tag=_pkgver_to_tag(inst_ver),
            aur_ver=aur_ver,
            aur_tag=_pkgver_to_tag(aur_ver),
            aur_ood=aur_ood,
        )
        peeks[spec.key] = peek_component_repo(spec, fetch=not args.no_fetch)
        st = statuses[spec.key]
        print(
            f"  installed={st.installed_ver or 'none'} | aur={st.aur_ver or 'n/a'} | "
            f"source={peeks[spec.key].repo_dir}"
        )

    start_date = (datetime.date.today() - datetime.timedelta(days=args.days)).strftime("%B %d, %Y")
    end_date = datetime.date.today().strftime("%B %d, %Y")

    md_content = generate_markdown(
        days=args.days,
        start_date=start_date,
        end_date=end_date,
        statuses=statuses,
        peeks=peeks,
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
