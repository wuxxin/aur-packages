#!/usr/bin/env python
"""update-llama-status.py

Track official Arch Linux `extra` packages for the GGML/llama.cpp/whisper.cpp
stack (`ggml`, `llama-cpp`, `whisper-cpp` + installed `ggml-*` backends),
compare installed vs. latest Arch packages and upstream tags/master, inspect
Arch PKGBUILD GPU/FA flags, and extract system-relevant upstream changelogs
into `research/llama-status.md`.

The curated mypai-facing summary and maintenance workflow live separately in
`research/llama-status-summary.md` and are updated after running this script.

Usage:
    python scripts/update-llama-status.py [--days 14] [--write] [--no-fetch]
"""

import argparse
import datetime
import os
import re
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from _git_peek import (
    PeekResult,
    resolve_and_peek_repo,
)

STATUS_OUTPUT_FILE = "research/llama-status.md"
SUMMARY_DOC_NAME = "llama-status-summary.md"
ARCH_GITLAB_RAW = "https://gitlab.archlinux.org/archlinux/packaging/packages/{pkg}/-/raw/main/PKGBUILD"

SEMVER_TAG_RE = re.compile(r"^v\d+\.\d+\.\d+(?:[-.][0-9A-Za-z]+)*$")

BACKEND_PLUGINS: Tuple[str, ...] = (
    "ggml-hip",
    "ggml-vulkan",
    "ggml-blas",
    "ggml-cuda",
    "ggml-openvino",
    "ggml-sycl",
)

# Commits matching SYSTEM_RE are always surfaced even if they also mention noise terms.
SYSTEM_RE = re.compile(
    r"\b("
    r"vulkan|radv|uma|hip|rocm|rdna[234]?|gfx10\d*|gfx11\d*|gfx12\d*|amd|wmma|rocblas|hipblas|"
    r"server|llama-server|whisper-server|embedding|rerank|slot|parallel|kv|kv-unified|"
    r"flash|fattn|fa\b|q4_0|q8_0|quant|cache-type|context|batch|ubatch|gguf|"
    r"whisper|ffmpeg|convert|vad|parakeet|audio|transcrib|nanbeige|qwen\d*|jinja|reasoning|"
    r"backend|dl|cpu|avx|zen\d|openblas|blas|cmake|abi|break|breaking|deprecat|remove|rename"
    r")\b|/v1/|/props|/slots",
    re.IGNORECASE,
)

# Commits matching NOISE_RE (and not SYSTEM_RE) are collapsed into a <details> block.
NOISE_RE = re.compile(
    r"\b("
    r"metal|apple|macos|darwin|ios|xcode|coreml|accelerate|honeykrisp|"
    r"windows|win32|msvc|mingw|wddm|arm64|aarch64|android|ndk|kleidiai|sve|neon|s390x|riscv|rvv|"
    r"opencl|adreno|turnip|mali|powervr|ggml-et|ggml-hrx|hrx|"
    r"sycl|oneapi|openvino|cann|ascend|musa|hexagon|htp|webgpu|virtgpu|zdnn|zendnn|rpc|"
    r"cuda|cu12|cu13|cublas|blackwell|hopper|ada|ampere|volta|pascal|turing|sm_\d+|nccl|nvfp4|"
    r"docker|helm|nix|flake|homebrew|brew|winget|ci|github\s+actions|workflow|"
    r"readme|typo|docs|translation|i18n|webui|ui:"
    r")\b|^ci(\(|:)|^docs(\(|:)|^chore(\(|:)|^test(\(|:)|^metal\s*:|^cuda\s*:|^sycl\s*:|^cann\s*:|^musa\s*:|^hexagon\s*:|^webgpu\s*:|^opencl\s*:",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ComponentSpec:
    """Configuration for one tracked Arch official package + upstream GitHub repo."""

    key: str
    arch_pkg: str
    github: str
    branch: str
    cache_name: str
    watched_paths: Tuple[Tuple[str, str], ...]


COMPONENTS: Tuple[ComponentSpec, ...] = (
    ComponentSpec(
        key="ggml",
        arch_pkg="ggml",
        github="ggml-org/ggml",
        branch="master",
        cache_name="ggml",
        watched_paths=(
            ("Vulkan backend (iGPU/RADV)", "src/ggml-vulkan"),
            ("HIP/ROCm CMake & glue", "src/ggml-hip"),
            ("Shared CUDA/HIP kernels & FA", "src/ggml-cuda"),
            ("CPU backend variants", "src/ggml-cpu"),
            ("Public headers / ABI", "include"),
        ),
    ),
    ComponentSpec(
        key="llama",
        arch_pkg="llama-cpp",
        github="ggml-org/llama.cpp",
        branch="master",
        cache_name="llama-cpp",
        watched_paths=(
            ("llama-server HTTP/slots/embeddings", "tools/server"),
            ("Core context, KV cache & models", "src"),
            ("CLI & common arg parser", "common"),
        ),
    ),
    ComponentSpec(
        key="whisper",
        arch_pkg="whisper-cpp",
        github="ggml-org/whisper.cpp",
        branch="master",
        cache_name="whisper-cpp",
        watched_paths=(
            ("whisper-server & FFmpeg convert", "examples/server"),
            ("Core whisper & parakeet runtime", "src"),
            ("Public headers", "include"),
        ),
    ),
)


@dataclass
class ArchPkgStatus:
    """Installed vs. Arch sync-db vs. Arch GitLab packaging state."""

    pkg_name: str
    installed_ver: Optional[str]
    installed_tag: Optional[str]
    sync_ver: Optional[str]
    gitlab_ver: Optional[str]
    gitlab_tag: Optional[str]
    pkgbuild_notes: List[str]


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
    """Normalize an Arch pkgver-pkgrel (e.g. '1.2.0-3') into a v-prefixed git tag."""
    if not ver:
        return None
    # Strip epoch (e.g. 1:1.2.0-1) and pkgrel (-3)
    base = ver.strip().split(":", 1)[-1].split("-", 1)[0]
    if not base:
        return None
    return base if base.startswith("v") else f"v{base}"


def _pacman_installed_ver(pkg: str) -> Optional[str]:
    """Return installed version from `pacman -Q <pkg>`, or None if not installed."""
    out = _run_cmd(["pacman", "-Q", pkg])
    if not out:
        return None
    parts = out.split()
    return parts[1] if len(parts) >= 2 else None


def _pacman_sync_ver(pkg: str) -> Optional[str]:
    """Return latest version in local pacman sync DB (`pacman -Si <pkg>`)."""
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    try:
        res = subprocess.run(
            ["pacman", "-Si", pkg],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
    except FileNotFoundError:
        return None
    if res.returncode != 0:
        return None
    for line in res.stdout.splitlines():
        if line.startswith("Version"):
            _, _, val = line.partition(":")
            return val.strip() or None
    return None


def _fetch_arch_pkgbuild(pkg: str) -> Optional[str]:
    """Fetch the raw Arch Linux GitLab PKGBUILD for an official `extra` package."""
    url = ARCH_GITLAB_RAW.format(pkg=pkg)
    req = urllib.request.Request(url, headers={"User-Agent": "mypai-update-llama-status/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"  [warn] failed to fetch Arch GitLab PKGBUILD for {pkg}: {exc}")
        return None


def _parse_arch_pkgbuild(pkg: str, text: str) -> Tuple[Optional[str], List[str]]:
    """Extract pkgver-pkgrel and mypai-relevant build flags from an Arch PKGBUILD."""
    m_ver = re.search(r"^pkgver=([^\s#]+)", text, re.MULTILINE)
    m_rel = re.search(r"^pkgrel=([^\s#]+)", text, re.MULTILINE)
    ver: Optional[str] = None
    if m_ver:
        v = m_ver.group(1).strip("'\"")
        r = m_rel.group(1).strip("'\"") if m_rel else "1"
        ver = f"{v}-{r}"

    notes: List[str] = []
    if pkg == "ggml":
        m_filter = re.search(r"_amdgpu_targets=([^\n]+)", text)
        if m_filter:
            expr = m_filter.group(1).strip()
            if "grep -Ev '^gfx(9|10)'" in expr:
                notes.append("`ggml-hip` drops `gfx9*`/`gfx10*` (keeps `gfx11*`/`gfx12*`; no `gfx1030` HIP)")
            else:
                notes.append(f"`_amdgpu_targets={expr}`")
        elif "AMDGPU_TARGETS=$(rocm-supported-gfx)" in text:
            notes.append("`ggml-hip` compiles all `rocm-supported-gfx` targets")

        if "GGML_CUDA_FA_ALL_QUANTS=ON" in text or "GGML_CUDA_FA_QUANTS=all" in text:
            notes.append("HIP FlashAttention: all KV quant pairs compiled")
        elif "GGML_CUDA_FA_QUANTS=" in text:
            m_fa = re.search(r"-DGGML_CUDA_FA_QUANTS=([^\s\"']+)", text)
            if m_fa:
                notes.append(f"HIP FlashAttention quants: `{m_fa.group(1)}`")
        else:
            notes.append("HIP FlashAttention uses upstream default symmetric quants (`f16/bf16/q8_0/q4_0/f8_e4m3`)")

        if "-DGGML_BACKEND_DIR=/usr/lib/ggml" in text:
            notes.append("Dynamic backends under `/usr/lib/ggml` (`GGML_CPU_ALL_VARIANTS=ON`, Vulkan, HIP, OpenBLAS)")
        if "-mcmodel=large" in text:
            notes.append("Uses `-DCMAKE_HIP_FLAGS=-mcmodel=large`")
    elif pkg == "llama-cpp":
        flags = [f for f in ("LLAMA_USE_SYSTEM_GGML=ON", "LLAMA_BUILD_SERVER=ON", "LLAMA_BUILD_TOOLS=ON", "LLAMA_BUILD_UI=ON") if f in text]
        if flags:
            notes.append("Flags: " + ", ".join(f"`-D{f}`" for f in flags))
    elif pkg == "whisper-cpp":
        flags = [f for f in ("WHISPER_USE_SYSTEM_GGML=ON", "WHISPER_BUILD_SERVER=ON", "WHISPER_COMMON_FFMPEG=ON") if f in text]
        if flags:
            notes.append("Flags: " + ", ".join(f"`-D{f}`" for f in flags))

    return ver, notes


def inspect_arch_pkg(
    spec: ComponentSpec,
    *,
    fetch_gitlab: bool,
    explicit_since: Optional[str],
) -> ArchPkgStatus:
    """Collect installed, sync-db, and live Arch GitLab packaging status for one component."""
    installed_ver = explicit_since or _pacman_installed_ver(spec.arch_pkg)
    installed_tag = _pkgver_to_tag(installed_ver)
    sync_ver = _pacman_sync_ver(spec.arch_pkg)

    gitlab_ver: Optional[str] = None
    notes: List[str] = []
    if fetch_gitlab:
        raw = _fetch_arch_pkgbuild(spec.arch_pkg)
        if raw:
            gitlab_ver, notes = _parse_arch_pkgbuild(spec.arch_pkg, raw)

    gitlab_tag = _pkgver_to_tag(gitlab_ver) or _pkgver_to_tag(sync_ver)
    return ArchPkgStatus(
        pkg_name=spec.arch_pkg,
        installed_ver=installed_ver,
        installed_tag=installed_tag,
        sync_ver=sync_ver,
        gitlab_ver=gitlab_ver,
        gitlab_tag=gitlab_tag,
        pkgbuild_notes=notes,
    )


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


def _semver_key(tag: str) -> Tuple[int, int, int, str]:
    """Sort key for vX.Y.Z SemVer tags."""
    m = re.match(r"^v(\d+)\.(\d+)\.(\d+)(.*)$", tag)
    if not m:
        return (0, 0, 0, tag)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4))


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
        start_idx = max(0, len(all_tags) - 3)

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
    """Split commits into (mypai-relevant, collapsed noise)."""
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
    """Return (area, path, files, +ins, -dels) stats for watched subsystem paths."""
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
    """Append Markdown bullets for relevant commits and collapse low-signal noise."""
    if not commits:
        lines.extend([empty_msg, ""])
        return

    relevant, noise = classify_commits(commits)
    if relevant:
        for entry in relevant:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.append("")
    else:
        lines.extend(["*No mypai-relevant commits in this range.*", ""])

    if noise:
        lines.extend([
            "<details>",
            f"<summary>Filtered-out platform / other-GPU / CI commits ({len(noise)})</summary>",
            "",
        ])
        for entry in noise:
            lines.append(f"- `{entry.sha}` ({entry.date}) {entry.subject}")
        lines.extend(["", "</details>", ""])


def _ref_exists(repo_dir: str, ref: Optional[str]) -> bool:
    """Return True if git ref resolves to a commit in repo_dir."""
    if not ref:
        return False
    return _git_try(repo_dir, "rev-parse", "--verify", f"{ref}^{{commit}}") is not None


def generate_markdown(
    *,
    days: int,
    start_date: str,
    end_date: str,
    statuses: Dict[str, ArchPkgStatus],
    peeks: Dict[str, PeekResult],
    installed_backends: Dict[str, Optional[str]],
) -> str:
    """Build the complete Markdown report for research/llama-status.md."""
    today_str = datetime.date.today().strftime("%B %d, %Y")
    lines: List[str] = [
        "# 📦 Arch `ggml` / `llama-cpp` / `whisper-cpp`: Detailed Release Activity & Upstream Delta",
        "",
        f"> **Auto-generated by `scripts/update-llama-status.py`** on {today_str}.",
        f"> Curated mypai-facing summary & maintenance guide live in [`{SUMMARY_DOC_NAME}`](./{SUMMARY_DOC_NAME}).",
        "",
        f"Window: last **{days} days** ({start_date} – {end_date}) · Tracks official Arch Linux `extra` binaries only (`ggml`, `llama-cpp`, `whisper-cpp`).",
        "",
        "## 🧭 Installed Arch vs. Latest Arch & Upstream Status",
        "",
        "| Arch Package | Installed (`pacman -Q`) | Local Sync DB (`extra`) | Latest Arch GitLab | Latest Upstream Tag | Upstream `master` Ahead of Installed |",
        "|---|---|---|---|---|---|",
    ]

    tags_by_key: Dict[str, Tuple[List[Dict[str, str]], Optional[str]]] = {}
    for spec in COMPONENTS:
        st = statuses[spec.key]
        peek = peeks[spec.key]
        tags, prior = get_semver_tags(peek.repo_dir, days, [st.installed_tag, st.gitlab_tag])
        tags_by_key[spec.key] = (tags, prior)

        latest_up_tag = tags[-1]["tag"] if tags else "n/a"
        master_sha = _git_try(peek.repo_dir, "rev-parse", "--short=9", peek.ref) or "unknown"
        if _ref_exists(peek.repo_dir, st.installed_tag):
            ahead_master = f"+{rev_count(peek.repo_dir, f'{st.installed_tag}..{peek.ref}')} (`{master_sha}`)"
        else:
            ahead_master = f"`{master_sha}`"

        lines.append(
            f"| `{spec.arch_pkg}` | `{st.installed_ver or 'not installed'}` | "
            f"`{st.sync_ver or 'n/a'}` | `{st.gitlab_ver or 'n/a'}` | "
            f"`{latest_up_tag}` | {ahead_master} |"
        )

    lines.extend(["", "### Installed `ggml-*` Backend Plugins", ""])
    active_plugins = [f"`{k}` (`{v}`)" for k, v in installed_backends.items() if v]
    missing_plugins = [f"`{k}`" for k, v in installed_backends.items() if not v]
    lines.append("- **Installed:** " + (", ".join(active_plugins) if active_plugins else "*none*"))
    lines.append("- **Not installed:** " + (", ".join(missing_plugins) if missing_plugins else "*none*"))
    lines.append("")

    # Arch PKGBUILD live flag notes
    lines.extend(["### Arch `extra` PKGBUILD Flag Check", ""])
    for spec in COMPONENTS:
        st = statuses[spec.key]
        if st.pkgbuild_notes:
            ver_lbl = st.gitlab_ver or st.sync_ver or "unknown"
            lines.append(f"- **`{spec.arch_pkg}` (`{ver_lbl}`):** " + "; ".join(st.pkgbuild_notes))
    lines.extend(["", "---", ""])

    # Per-component detailed deltas
    for spec in COMPONENTS:
        st = statuses[spec.key]
        peek = peeks[spec.key]
        tags, prior = tags_by_key[spec.key]
        master_sha = _git_try(peek.repo_dir, "rev-parse", "--short=9", peek.ref) or "unknown"
        master_date = _git_try(peek.repo_dir, "log", "-1", "--format=%cs", peek.ref) or ""
        newest_tag = tags[-1]["tag"] if tags else None

        lines.extend([
            f"## 🔹 `{spec.arch_pkg}` (`{spec.github}`)",
            "",
            f"- **Installed:** `{st.installed_ver or 'not installed'}` (tag `{st.installed_tag or 'n/a'}`)",
            f"- **Latest Arch (`extra` GitLab):** `{st.gitlab_ver or st.sync_ver or 'n/a'}` (tag `{st.gitlab_tag or 'n/a'}`)",
            f"- **Upstream `master`:** `{master_sha}` ({master_date})",
            "",
        ])

        # 1. Exact Arch-upgrade delta (installed_tag -> gitlab_tag) when an Arch upgrade is pending
        has_inst = _ref_exists(peek.repo_dir, st.installed_tag)
        has_arch = _ref_exists(peek.repo_dir, st.gitlab_tag)
        printed_delta_range: Optional[Tuple[str, str]] = None
        if has_inst and has_arch and st.installed_tag != st.gitlab_tag:
            assert st.installed_tag is not None and st.gitlab_tag is not None
            printed_delta_range = (st.installed_tag, st.gitlab_tag)
            arch_commits = get_commits(peek.repo_dir, f"{st.installed_tag}..{st.gitlab_tag}")
            lines.extend([
                f"### ⬆️ Pending Arch Upgrade Delta (`{st.installed_tag}..{st.gitlab_tag}`, +{len(arch_commits)} commits)",
                "",
            ])
            tp_rows = inspect_watched_paths(peek.repo_dir, st.installed_tag, st.gitlab_tag, spec.watched_paths)
            lines.extend(["| Area | Path | Upstream Diff |", "|---|---|---|"])
            for area, path, files, ins, dels in tp_rows:
                diff_str = f"{files} file(s) (`+{ins}/-{dels}`)" if files else "unchanged"
                lines.append(f"| {area} | `{path}` | {diff_str} |")
            lines.append("")
            _append_commit_list(lines, arch_commits, "*No commits between installed and latest Arch tag.*")
        elif has_inst:
            assert st.installed_tag is not None
            tp_target = newest_tag if (newest_tag and newest_tag != st.installed_tag) else peek.ref
            tp_label = newest_tag if (newest_tag and newest_tag != st.installed_tag) else f"master ({master_sha})"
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

        # 2. Release tags in window (newest to oldest)
        if tags:
            tag_ranges: List[Tuple[Dict[str, str], Optional[str]]] = []
            prev = prior
            for item in tags:
                tag_ranges.append((item, prev))
                prev = item["tag"]

            for item, prev_ref in reversed(tag_ranges):
                tag = item["tag"]
                if printed_delta_range and prev_ref == printed_delta_range[0] and tag == printed_delta_range[1]:
                    continue
                if tag == st.installed_tag:
                    badge = " — *installed baseline*"
                elif tag == st.gitlab_tag:
                    badge = " — *latest Arch package*"
                elif has_inst and st.installed_tag and rev_count(peek.repo_dir, f"{st.installed_tag}..{tag}") > 0:
                    badge = " — *newer than installed*"
                else:
                    badge = " — *already installed*"
                range_spec = f"{prev_ref}..{tag}" if prev_ref else tag
                commits = get_commits(peek.repo_dir, range_spec)
                lines.append(f"### 🚀 Release `{tag}` ({item['date']}, {len(commits)} commits){badge}")
                lines.append("")
                _append_commit_list(lines, commits, "*No non-merge commits in this tag range.*")

        # 3. Unreleased on master after newest SemVer tag
        if newest_tag:
            unrel = get_commits(peek.repo_dir, f"{newest_tag}..{peek.ref}")
            lines.extend([
                f"### 🚧 Unreleased on `master` (`{newest_tag}..{master_sha}`, +{len(unrel)} commits)",
                "",
            ])
            _append_commit_list(lines, unrel, "*No unreleased commits after latest SemVer tag.*")

        lines.extend(["---", ""])

    return "\n".join(lines)


def main() -> None:
    """Parse CLI arguments and generate the detailed Arch llama-stack status report."""
    parser = argparse.ArgumentParser(
        description="Update detailed Arch ggml / llama-cpp / whisper-cpp release status report."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of rolling days to inspect (default: 14)",
    )
    parser.add_argument(
        "--since-ggml",
        type=str,
        default=None,
        help="Override installed ggml version/tag baseline",
    )
    parser.add_argument(
        "--since-llama",
        type=str,
        default=None,
        help="Override installed llama-cpp version/tag baseline",
    )
    parser.add_argument(
        "--since-whisper",
        type=str,
        default=None,
        help="Override installed whisper-cpp version/tag baseline",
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
        help="Inspect currently cached git refs without fetching remotes or Arch GitLab PKGBUILDs",
    )
    args = parser.parse_args()

    since_map: Dict[str, Optional[str]] = {
        "ggml": args.since_ggml,
        "llama": args.since_llama,
        "whisper": args.since_whisper,
    }

    statuses: Dict[str, ArchPkgStatus] = {}
    peeks: Dict[str, PeekResult] = {}
    for spec in COMPONENTS:
        print(f"Checking {spec.arch_pkg} ({spec.github})...")
        statuses[spec.key] = inspect_arch_pkg(
            spec,
            fetch_gitlab=not args.no_fetch,
            explicit_since=since_map[spec.key],
        )
        peeks[spec.key] = peek_component_repo(spec, fetch=not args.no_fetch)
        st = statuses[spec.key]
        print(
            f"  installed={st.installed_ver or 'none'} | sync={st.sync_ver or 'n/a'} | "
            f"arch-gitlab={st.gitlab_ver or 'n/a'} | source={peeks[spec.key].repo_dir}"
        )

    installed_backends = {pkg: _pacman_installed_ver(pkg) for pkg in BACKEND_PLUGINS}
    start_date = (datetime.date.today() - datetime.timedelta(days=args.days)).strftime("%B %d, %Y")
    end_date = datetime.date.today().strftime("%B %d, %Y")

    md_content = generate_markdown(
        days=args.days,
        start_date=start_date,
        end_date=end_date,
        statuses=statuses,
        peeks=peeks,
        installed_backends=installed_backends,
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
