# Strata — system-facing status summary & upgrade log

What each Strata upgrade brings to **our system** (an Arch Linux x86_64 workstation with two AMD RDNA GPUs,
`gfx1030` + `gfx1100`, running `strata-engine-git-hip` to serve large MoE models such as Qwen3.8-Flash-Next with
MTP drafting, dynamic CPU expert offloading, persistent NVMe conversation spill, and `strata-vision-hip` /
`strata-vision`). Privacy-neutral by design: no hostnames, users, or home paths. Entries are append-only at the
top, one per upgrade: version range, commit range, curated upstream changes with breaking ones first, host-adoption
notes, and package-side changes.

Raw per-release commit logs and local patch touchpoints are auto-generated in
[`strata-status.md`](./strata-status.md). Package modifications vs. upstream live in
[`../strata-engine-git-hip/README.md`](../strata-engine-git-hip/README.md). Ecosystem-wide llama.cpp-suite
digests stay in [`../libggml-git-hip/CHANGELOG.md`](../libggml-git-hip/CHANGELOG.md).

---

## Maintenance: updating to a new upstream HEAD

Run from `submodules/aur-packages/` (steps 1–2) and `submodules/aur-packages/strata-engine-git-hip/` (steps 3–4):

1. **Refresh upstream & regenerate raw status dump:**
   ```bash
   python scripts/update-strata-status.py --days 7 --write
   ```
   This fetches `origin` into the makepkg bare mirror (`strata-engine-git-hip/Strata/`) without touching `src/`,
   auto-detects the installed `strata-engine-git-hip` commit (`pacman -Q strata-engine-git-hip` → `src/Strata` →
   `PKGBUILD`, overridable via `--since <ref>`), computes the exact commit delta (including partial-tag commits),
   checks whether upstream modified any files touched by local patches, splits commits into system-relevant vs.
   collapsed platform/other-GPU noise, and writes `research/strata-status.md`.
2. **Draft / finalize the top entry in this file (`research/strata-status-summary.md`):**
   - Review `research/strata-status.md` (especially **Installed vs. Upstream Status**, **Local Patch Touchpoints**,
     **Unreleased on `main`**, and newly tagged releases).
   - Maintain an **Upcoming (preview)** entry at the top before upgrading; once built, verified, and installed,
     convert it into a dated finalized entry (version range, commit range, breaking changes first, HIP/serving
     notes, host-adoption decisions, and package-side changes). Keep it privacy-neutral: no hostnames, users, or
     home paths.
3. **Patch regeneration (from `strata-engine-git-hip/`):** do not hand-fix offsets. On a clean checkout of HEAD
   (scratch worktree: `git -C Strata worktree add ../../scratch/strata-head-wt main`), create a snapshot chain on a
   temp branch: for each patch in `PKGBUILD` `prepare()` order (`strata-version-commit.patch`,
   `strata-clear-cache.patch`) → `patch -p1`, `git add -A`, `git commit`; the regenerated patch is
   `git diff <prev-sha> <new-sha>` — capture each snapshot's SHA with `git rev-parse HEAD` immediately after
   committing. Verify applying all regenerated patches onto clean HEAD yields a tree identical to the chain tip
   (`git write-tree` == chain-tip tree). Replace the old patch files, run `updpkgsums`, and regenerate `.SRCINFO`
   (`makepkg --printsrcinfo > .SRCINFO`).
4. **Build hygiene & verification (from `strata-engine-git-hip/`):**
   - Clean build with `makepkg -C --nocheck` (or remove `src/Strata pkg` before rebuilding so `prepare()` never
     re-applies patches onto an already-patched checkout).
   - Verify after building: `strata --version` prints tag + commit (`0.2.x (<sha>)`); `ldd` across shipped engine,
     shape, and vision binaries confirms **zero `libggml`/`libllama` linkage** and zero missing libs; `strings`
     confirms the spill-then-clear `CLEAR_CACHE` handler (`CLEARED %zu`, `CLEAR_CACHE: flushed`); `BUILD.json`
     records `gfx1030;gfx1100` with both vision readers; `namcap PKGBUILD` is clean and `namcap *.pkg.tar.zst`
     matches the accepted optional-tooling baseline.

---

## 2026-12-21 — 0.2.33.r0.g4f07a6b → 0.2.36.1.r1.g69332f6 (+679 commits)

Upstream window `4f07a6b18..69332f62e` (2026-12-16 – 2026-12-21): covers **v0.2.34** (2026-12-18, 193 commits,
Control & engines `0.1.84`), **v0.2.35** (2026-12-19, 415 commits, Control & engines `0.1.85`), **v0.2.36**
(2026-12-20, 66 commits, Control & engines/NemoChonk `0.1.87`), and **v0.2.36.1** (2026-12-21, 4 commits, engine
`0.1.88`), plus **+1** unreleased commit on `main` (`69332f62ec`, README model names/logos update). Curated for
this system; raw commit logs and patch touchpoints live in [`strata-status.md`](./strata-status.md).

### Breaking / architecture — needs action or audit on our side

- **`strata-q4-lite` retired from upstream Qwen4 launch/setup routes (`v0.2.34`, `78025eb04a`, `db4d718fd5`,
  `198912627f`, `9ae7c155e8`):** Qwen4-35B-A3B `.strata` and GGUF tiers now run on the single unified `strata`
  engine on AMD as well (`78025eb04a`, `968e3c67f3`); saved `strata-q4-lite` presets are migrated before launch
  (`c00d19bc5b`, `c2d847ff7e`), and upstream `setup.py` dropped the standalone `strata-q4-lite` install path. Our
  primary served config (`config/inference/strata.json`) already invokes `/usr/lib/strata/engine/strata`, so
  `local-chat-strata` is unaffected; `engine/src/q4lite` remains intact in-tree (`0` upstream changes), so decide
  whether to keep or drop `strata-q4-lite` from `PKGBUILD`.
- **New `strata-nemochonk` engine & Mistral 5 NemoChonk family (`v0.2.34`–`v0.2.36.1`, `f424b4c7d0`, `e3ecf5e021`,
  `5f4e672451`, `ef0557c5a9`):** Adds `engine/src/nemochonk` (the `ncx` `.strata` v1.2/v3.1 + GGUF/safetensors
  runtime with `--serve` line protocol, Fast Partial-MTP / DMTP-5, `ncx_vision`, and AVX2/AVX-512 CPU experts).
  Root `engine/CMakeLists.txt` (`-DSTRATA_BUILD_NEMOCHONK=ON`) is CUDA-only (`FATAL_ERROR` without
  `STRATA_ENABLE_CUDA=ON`), while Linux AMD HIP builds use standalone `engine/src/nemochonk/hip/CMakeLists.txt`.
  Decide whether to package `strata-nemochonk` in `PKGBUILD`.
- **`strata_launcher.py` & `strata.json` compatibility audit (`v0.2.34`–`v0.2.36`):**
  - `terminal/serve/server.py` retains `ConvCacheLog.EVENT`/`DROPPED`/`poll`, `Service.__init__`,
    `Service.unload_waiting`, `_active_svc`, and `parse_config_text`, preserving `strata-launcher` hooks and the
    `CLEAR_CACHE` flow (verify live after install).
  - `v0.2.34` (`50379a15ec`, `test_lanecell_retired.py`) strips legacy `STRATA_ATTN_LANECELL=1` only when paired
    with iGPU `SETUP_IGPU_SWITCH_MARKS` (`gfx1103`/`gfx1150`); discrete `gfx1100` keeps `STRATA_ATTN_LANECELL=1`
    (`engine/include/strata/core/gfx11_extra.hpp`), matching `ENGINE_ENV_DEFAULTS` in `strata_launcher.py`.
  - `v0.2.34` (`d2870ad8e5`) adds `serve/hip_graph_env.py`, which injects `DEBUG_HIP_GRAPH_SEGMENT_SCHEDULING=0`
    whenever `gfx103x` is visible (avoiding rare `'AQL packet is malformed'` stalls under multi-request batching).
    Verify on our dual-GPU host (`gfx1030` + `gfx1100`) whether `HIP_VISIBLE_DEVICES` keeps `gfx1100` isolated or
    whether `hip_graph_env.py` triggers when `gfx1030` is visible.
  - `v0.2.35` (`cb8e6f3aba`, `0d093964bd`) replaces CLI `--clear-set`/`set_keys` with `STRATA_SET` / `--env-set` /
    `--unset` (CLI launcher only; `strata.json` flags `--native`, `--native-dense-gguf`, `--kv k8v4`, `--kv-grow`,
    `--ple-io ram`, `--conversation-spill-persist`, `--expert-cache auto`, `--vram-reserve-mib`,
    `--expert-profile-save`, `--vision`, `--spec 4`, `--suffix-draft 3`, `--lookup-chain 2`, `--cvec-*` remain
    valid). Note `4c67fc073c` fixes `--expert-profile-save` reuse on startup.
- **`serve` protocol & parser hardening (`v0.2.34`–`v0.2.35`):** `min_p = 0` is no longer dropped from `GEN`
  (`c65f7f2e4e`); `prompt_cache_key` acts as a slot-routing hint rather than forcing a slot (`3a9b78bead`,
  `ab93979eda`); `STOP` targets its `GEN` via sequence numbers and out-of-range `[0, VOCAB)` `GEN`/`predict` token
  IDs return `ERR bad_token` (`a961da086e`); `SIGABRT` is no longer misreported as OOM (`bae172aab5`); clean
  shutdown no longer exits `1` if `strata-vision` dies first (`bddbfcd547`); and `</think>` glued to quotes or
  inline tool calls inside reasoning now parse cleanly (`6a134bcc2f`, `18c528b4f2`, `c6f3e20dc5`).

### HIP, dual-GPU & serving notes

- **Linux HIP `--kv-grow` restored on discrete RDNA3 (`v0.2.34`, `e0a0ffdf13`, `f7e02bf2d6`):** Fixes the ROCm
  virtual-memory fault that kept `--kv-grow` blocked on HIP in `v0.2.33`; `--kv-grow` is now enabled on Linux HIP
  for **discrete RDNA3 (`gfx1100`)** while remaining off on `gfx103x`, directly validating our `strata.json` setting.
- **RDNA2 (`gfx1030`), RDNA3 (`gfx1100`) & mixed-GPU behavior (`v0.2.34`–`v0.2.35`):**
  - `675a562014` keeps spilled experts page-locked on AMD main route, enables cost-aware MTP window on RDNA3, and
    auto-streams K/V for long contexts on HIP; `5e36f6cca2` enables the cost-aware MTP window by default on RDNA2
    too; `8a11e24ed5` / `7ba3341b79` preserve the MTP draft layer under Drafting Auto on spilling RX 6000 / RX 7000
    cards.
  - `43d92a2930` fixes the Linux Qwen4 RAM guard to judge only the selected AMD GPU(s) instead of every card in
    the system; `57924568e4` / `dad5784039` report the active AMD card cleanly in Monitor and `/v1/status`.
  - `8ab68ee681` defaults `.strata` main-route Qwen4 picture reads on AMD to CPU (`strata-vision`) without a failed
    GPU attempt; our explicit `strata.json` `"vision"` block continues targeting `strata-vision-hip` (`gpu: true`)
    with `strata-vision` fallback.
- **NemoChonk (`ncx`) AMD HIP runtime (`v0.2.35`–`v0.2.36.1`):**
  - Unified 10-arch AMD HIP stack (`5f4e672451`, `ef0557c5a9`, `64a48b60be`, `ccd9ee9547`) covering `gfx1030` and
    `gfx1100`: per-arch RDNA2/3/3.5/4 defaults (`ccd9ee9547`, `f1dbf60555`, `c06f44cadf`), RDNA2 zero-spill
    `sdot4`/`fdot2` trunk and grouped kernels (`199c72beb5`, `25e8ab62c1`, `7937d04768`), Wave32 INT8 WMMA &
    bucketed WMMA prefill (`199c72beb5`, `25e8ab62c1`, `581487709f`, `fd73b8b7fa`), pinned staging ring + pool
    prefill overlap (`f4ccdb3f66`, `1503ce9f3b`, `2fd1fd7abf`), Fast Partial-MTP (DMTP-5) with `hipGraphs`
    (`8e70a5f43a`, `2fd1fd7abf`), and 128K–1M elastic KV + HIP pool bucket guard (`ccd9ee9547`, `f236c92c72`,
    `cc50e5915c`).
  - Note: `9b10945508` keeps the CPU expert pool off on HIP when pinned H2D probes `>= 20 GB/s`, and two-GPU EP-2
    (`--peer-device`) remains stubbed on HIP / guarded to full-VRAM CUDA pairs (`91eaa175f7`, `c245ef810f`).
- **KQP, CPU pool & determinism (`v0.2.34`–`v0.2.35`):**
  - `65db967ea3` / `1ea9abef67` / `1a456a4fec` / `41c4e33c8c` add opt-in K-quant parallel/batch switches
    (`STRATA_KQP_R9700`, `STRATA_KQP_STRIX`, `STRATA_KQP_SPILL`, `STRATA_KQP_PARALLEL=1`), dormant unless set
    (`896f87424b`).
  - `ad91cabfe7` / `e5e35d2d7c` / `07796e8878` add opt-in `STRATA_REPEATABLE` (repeatable single-chat tokens
    regardless of starting free RAM, keeping adaptive swaps).
  - `70cb1dd8d8` / `96d73b63bb` replace unbounded `_mm_pause` spinning in the CPU expert pool with bounded spin →
    yield → `30 us` sleep to prevent thread starvation under host CPU contention.

### Shape engines & user-facing highlights

- **Mistral 5 NemoChonk-Nano-95B-A7B (`strata-nemochonk`, `v0.2.35`–`v0.2.36.1`):** Full native engine for `.strata`
  v1.2/v3.1 (`Ultra` and `Compact`), community GGUFs (native zero-GGML K-quant/IQ/MXFP4 kernels), and safetensors,
  with Tekken v15 tokenizer, Pixtral vision (`ncx_vision`, CPU default on 40 GB configs with override in `v0.2.36`,
  `aacaa345c6`), Fast Partial-MTP (0.35 GiB proxy head + Hot-64 + DMTP-5, `8e70a5f43a`), 128K–1M elastic KV
  (`22e0f4b3c7`, `f236c92c72`), and `v0.2.36.1` hotfix (`04fead52f0`) restoring `pp-pool` staging writes in
  `fetch_prefill_readahead` on reset/stop.
- **Qwen4-35B-A3B (`strata`, `v0.2.34`–`v0.2.35`):** Single-engine AMD unification, GSQ-RCO K-quant parallel (KQP)
  groundwork, `verify_max_t` in `BUILD.json` (`9ea17bd063`), and clearer `strata scan` / moved-file diagnostics
  (`ae7dbdc7c3`, `fd672a42f9`).
- **Serve & Monitor (`v0.2.34`–`v0.2.36`):** Monitor and `/v1/status` display parked native conversations
  (`fdf86e67b6`) and expert counts (`7a88132c57`); `v0.2.35` adds `service_tier` reporting (`1b4d778e88`) and
  detailed `DONE` termination attribution (`dbab76d41c`).

### Package-side changes & build verification (`0.2.36.1.r1.g69332f6-1`, installed & live-verified)

- **Snapshot-chain patch regeneration (`4f07a6b18..69332f62e`):**
  - Regenerated `strata-version-commit.patch` (`engine/CMakeLists.txt` + `engine/src/program/generate.cpp` line 4104)
    and `strata-clear-cache.patch` (`engine/src/program/generate.cpp` line 23690; spill-then-clear symbols verified
    intact) with `--fuzz=0` and zero offsets; verified `git write-tree` equality to the chain tip
    (`1654b39a07f23d145386d23b08c60e42eab1bd73`).
- **Locked CMake build matrix (`gfx1030;gfx1100`):**
  - Dropped retired **`strata-q4-lite`** (`build_strata_q4lite_hip`, install lines, and symlink) and added stale
    symlink cleanup (`rm -f "$app/terminal/engine/strata-q4-lite"`) in `/usr/bin/strata`.
  - Added standalone HIP **`strata-nemochonk`** (`Strata/engine/src/nemochonk/hip`, `-G Ninja -DCMAKE_BUILD_TYPE=Release
    -DNC_HIP_ARCH="gfx1030;gfx1100" -DCMAKE_HIP_COMPILER=/opt/rocm/bin/amdclang++ -DCMAKE_SKIP_RPATH=ON`, target `ncx`
    → `strata-nemochonk`, in-process Pixtral vision, vendored `zstd-dec`) and wired it into `/usr/bin/strata`.
  - Retained `strata` (`flash_next`, `-DSTRATA_HIP_WAVE32_KERNELS=ON`), `strata-ling32`, `strata-inkling`,
    `strata-hy4`, `strata-q36`, `strata-vision-hip`, `strata-vision`, `strata-gguf`, `strata-dequant`, `strata-plan`.
  - Updated `strata-engine-git-hip/README.md`, `updpkgsums`, and `.SRCINFO`.
- **Built & verified `strata-engine-git-hip-0.2.36.1.r1.g69332f6-1-x86_64.pkg.tar.zst` (85 MiB):**
  - Clean `AMDGPU_TARGETS="gfx1030;gfx1100" makepkg -C --nocheck`: `strata --version` = `0.2.36.1 (69332f62e)`,
    `strata-nemochonk --version` = `strata-nemochonk 0.1.88 (ncx runtime, NemoChonk .strata v3.1, HIP)`,
    `strata-ling32 --version` = `0.1.88` (`strata-inkling`/`strata-hy4` retain upstream `0.1.83`).
  - `ldd` across all 11 binaries confirms **zero `libggml`/`libllama` linkage** and zero missing libs; `strings`
    confirms `CLEAR_CACHE: flushed` / `CLEARED %zu`; `BUILD.json` records `version: "0.1.88"`,
    `archs: ["gfx1030", "gfx1100"]`, and both vision readers (`vision_cpu`, `vision_gpu`).
  - `namcap PKGBUILD` is clean (0 errors, 0 warnings); package `namcap` matches accepted optional-tooling baseline
    (16 existing + `python-mistral-common-git` from NemoChonk tooling).
- **Post-install verification (2026-12-21):** Installed `strata-engine-git-hip 0.2.36.1.r1.g69332f6-1` and verified
  post-reboot (`local-inference.target` 6/6 healthy, `local-chat-strata` online with `--kv-grow` and `strata_launcher.py`
  hooks intact). Live `config/inference/strata-hipblaslt.txt` recalibration against ROCm runtime `100500` (`file=100202`
  mismatch warning) is scheduled for the Phase 11 Closing Gate.

---

## 2026-12-18 — 0.2.23.r0.g4560d03 → 0.2.33.r0.g4f07a6b (2235 commits)

Upstream window `4560d0379..4f07a6b18`: covers **v0.2.24** (2026-12-02, +258 commits, engines `0.1.72`),
**v0.2.25** (2026-12-03, +568 commits, unified `0.1.73`), **v0.2.26** (2026-12-04, +285 commits, `0.1.74`),
**v0.2.27** (2026-12-04, +16 commits, Control `0.1.74.2`), **v0.2.28** (2026-12-05, +191 commits, Control `0.1.75.0`),
**v0.2.29** (2026-12-08, +403 commits, Control `0.1.77`), **v0.2.30** (2026-12-12, +171 commits, Control / `q4-lite`
`0.1.79`), **v0.2.31** (2026-12-14, +32 commits, Control `0.1.80`), **v0.2.32** (2026-12-15, +253 commits, Control &
engines `0.1.81`), and **v0.2.33** (2026-12-16, +74 commits, Control & engines `0.1.83`). Curated for this system; raw
commit logs and patch touchpoints live in [`strata-status.md`](./strata-status.md).

### Breaking / architecture — needs action or audit on our side

- **`--kv auto` backend rule finalized (`v0.2.24`, `4ce01c3f0`):** NVIDIA defaults to FP8 KV, while **AMD (HIP)**,
  Mac, and Intel keep **FP16** under `--kv auto`. Inkling-2-Mini sets `--kv auto` to FP8 across backends
  (`ff17a139f`). Verify against our Flash-Next serve flags (already explicit where needed).
- **Clean-room ggml removal completed (`v0.2.24`, `1ce0a315a`, `2615e8862`, `7fc563863`):** Deleted
  `third_party/strata-llama` and ggml/gguf-py overrides; rewritten clean-room x86 AVX2/AVX-512 dot kernels
  (`dot_avx2`, `act_avx512`), HIP `iqdot_hip_clean.cuh`, GGUF core, and `image_resize.cpp` landed (`P-1`–`P-9`);
  `STRATA_GGML_DIR` renamed to `STRATA_ORACLE_GGML_DIR` (tests only); `check_no_ggml.py` enforces zero undeclared
  ggml/llama.cpp code. Re-benchmark CPU expert decode after upgrading to confirm throughput parity.
- **Unified engine versioning (`v0.2.25` → `v0.2.31`, `5fc48465d`, `2d7be1884`, `7275c58d6`):** `strata`,
  `strata-inkling`, `strata-ling32`, `strata-q4-lite`, and Control share one project version in `engine/CMakeLists.txt`
  (`0.1.73` in `v0.2.25` → `0.1.80` at `v0.2.31`/`main`).
- **Qwen3.8-Flash-Next → `Qwen4-35B-A3B` naming & `strata-q4-lite` / Q4S split (`v0.2.26`–`v0.2.31`):**
  - Launch/agent configs now name `Qwen4-35B-A3B` (`qwen4exp`) and `Ling-3.2-Air` instead of `Qwen3.8-Flash-Next`
    (`v0.2.27`, `0e09d9253`).
  - `v0.2.26` introduced the standalone **`strata-q4-lite`** shape engine (`engine/src/q4lite`, `-DQ4LITE_HIP=ON`) for
    `.strata` v1.1 Compact/Balanced/Ultra and Looped-Core (`--loop-adapter`), while `strata` (`flash_next` geometry)
    continues serving GGUF builds (`752535508`, `d0d5d573b`, `e360d16c5`).
  - `v0.2.30` also wired `.strata` v3/v6 per-expert **Q4S** (`STRATA_HAVE_Q4S`, `MTP.strata`) into `strata` when
    built with `-DSTRATA_GEOMETRY=q4_lite` (`07b8fab24`, `167e597dc`, `0053c807e`), keeping legacy v2 routes off main
    (`255d280c7`) and flagging AMD v3 speed regressions (`16e2622c0`). Audit whether `PKGBUILD` stays on default
    `flash_next` `strata` or also packages standalone `strata-q4-lite`.
- **MTP, vision & serve flag tightening (`v0.2.28`–`main`):**
  - Starts no longer auto-download a missing drafter or draft layer (`v0.2.28`, `33d5ddcc2`). Unsloth/GSQ-RCO GGUFs
    use the 2026-12-07 MTP draft layer (`v0.2.29`, `0645bcfe1`, `tools/qwen4_mtp_rt.py`); `main` clarifies
    `--gguf-file mtp=PATH` is not an explicit MTP sidecar (`92c938228`), `--draft-tap output` passes explicit output
    taps (`5cad43a51`), and `--expert-cache auto` caps at `n_layers * n_experts` without a profile (`0214a134a`).
  - `serve` enforces strict `reasoning_effort`/`thinking` precedence (`v0.2.28`, `ca4837d95`, `4d6733f90`). For
    vision, Qwen4 UD GGUFs use bare `--vision` instead of `--vision <file>` (`v0.2.29`, `2bdd134a2`, `2854ffc0f`),
    while `.strata` tier vision remains CUDA-only in Control (`v0.2.29`, `455f54978`) even though `strata-q4-lite`
    engine sources gained HIP `--vision Vision.strata` (`v0.2.28`, `8146b8298`).
- **New shape engine `strata-ling32` (`v0.2.25`, `28c83e754`, `b6184670d`):** InclusionAI **Ling-3.2-Air**
  (`.strata` v1.1, 35 KDA + 7 absorbed MLA, 40×512-expert ALF-LB MoE) released with HIP support targeting RDNA2 and
  RDNA3 (`-DSTRATA_BUILD_LING32=ON -DLING32_HIP=ON`, OFF by default in `engine/CMakeLists.txt`). Decide whether to
  package `strata-ling32` alongside `strata-hy4` and `strata-inkling`.

### HIP, dual-GPU & serving notes

- **RDNA2 (`gfx1030`) & RDNA3 (`gfx1100`) HIP kernel upgrades (`v0.2.26`–`main`):**
  - `main` adds opt-in **HIP wave32 IQ2/IQ3 expert decode kernels** (`-DSTRATA_HIP_WAVE32_KERNELS=ON`, OFF by default
    at configure, `20a500baf`; enabled by default on `gfx1030`/`gfx1031`/`gfx1032` when compiled in, `5fdf49b58`),
    **`STRATA_RDNA2_PERF=1`** (`546b6321d`, default without `STRATA_GR_RDNA` on `gfx103x`, `adc635c42`), and opt-in
    **`STRATA_HIP_MMVQ_IL=1`** interleaved wave32 MMVQ (`dee27396e`, registered in `d4f2b930a`).
  - `v0.2.29` adds opt-in **`STRATA_RDNA23=1`** / **`STRATA_RDNA23_EXACT=1`** (`q4_lite` RDNA2/3 + AVX-512 hybrid
    speedups: RDNA2 LDS GQA prompt attention, Phase 2B overlap, Q8 B6 MMVQ, 0-ULP AVX-512 i8 prefill share; off-card
    HIP runs stay on `0.1.75.1`, `066ec78ce`–`102954924`), drops `STRATA_PREFILL_ROUTED_STREAM` default to avoid
    16-copy ring stalls on RDNA3 (`1038736da`), and drops the RDNA2 Q6 head copy (`80a4f9b38`).
  - `v0.2.26`–`v0.2.28`: `q4_lite` HIP gains WMMA grouped-MoE prefill (ON by default for codes 1, 3..8, `2452819c6`),
    default-ON int8 prefill & WMMA GDN prompt scan on `gfx11`/`gfx12` (`b5d5ea929`, kill switches
    `STRATA_Q4_PF_I8=0`/`STRATA_Q4_PF_GDN_TC=0`), opt-in register-direct int8 WMMA (`9fd631cf9`, `f2fb0fef8`),
    2×-unrolled per-pair expert decode (+4% plain decode, `7c6efddd8`), 4-pos HC up+mix (`ad6aaaf0d`), Q5_K/Q6_K down
    coverage (`1a4b511c5`), and **one-stream speculative graphs ON by default** in HIP serve (`032fe60b2`).
  - `v0.2.24` prints expert codec class counts per layer on HIP startup (`cb6470cbd`); `v0.2.29` reports AMD
    junction (hotspot) temperature in Monitor (`d570eaad2`); `v0.2.30` documents `STRATA_HIP_WMMA=auto` on `gfx11`
    (`1d23fe620`).
- **Dual-GPU, PCIe & memory-tier controls (`v0.2.24`–`main`):**
  - `v0.2.24`: Shared `strata_mgpu` phase-0 layer (`06fd2f070`), `strata-topo --force-p2p` (`6f4425a11`) + HIP shim
    fix (`693f0700c`), and opt-in autonomous hardware-synchronized dual-GPU decode window (`peer_experts`, `4cde5a650`,
    `7e1f6a04f`, `docs/SECOND_GPU.md`) — refused when `STRATA_ADAPT_OVERLAP=1` (`0962a447f`), and asymmetric pairs
    require `--peer-asymmetric-tune` (`9b69b87c8`). Worth evaluating on `gfx1030` + `gfx1100`.
  - `v0.2.29` routes replicas by capacity & observed speed (`226809ffb`) and fixes P2P test memset ordering
    (`3d1403a3e`). `main` adds opt-in **`STRATA_PCIE_FAST_LINK=1`** (`pcie_frac=1.0` at ≥ 20 GB/s, `df7911ef7`,
    `1d7a9df1c`) and opt-in host page-cache eviction for VRAM-resident weights (`8aadbbc5f`).
- **HIP elastic K/V, VRAM guard & Inkling HIP (`v0.2.24`–`main`):**
  - Inkling HIP gains **elastic K/V and expert pool on ROCm 6+** (`v0.2.25`, `dd3ff7d98`, `47c22697c`, `71860308c`,
    `f90538328`), 8-wave grouped-MoE small-chunk prefill (`252324e32`), tiled ViT full attention (`b2fb693b4`), and a
    Linux link fix (`ec28264f1`).
  - `q4_lite` HIP keeps grown elastic KV chunks mapped instead of remapping under experts (`v0.2.26`, `34b21d389`),
    grows from free VRAM first (`9e73c0394`), maps chunks before zeroing (`v0.2.30`, `5173db096`), and receives
    extensive `shared_kv_pool` LRU eviction, borrow-guard, CoW recalc, and non-fatal OOM recovery fixes (`main`,
    `b7d5d232c`, `8e77c7230`, `ed3165e10`, `a6ac3edae`, `db211a0fd`, `ac9f891b5`).
- **Determinism, CPU pool, spill/parking & serve fixes (`v0.2.24`–`main`):**
  - Opt-in `--deterministic` / `STRATA_DETERMINISTIC=1` (`v0.2.24`, `afb43ae35`); `main` fixes `=0` env-flag polarity
    conflicts across 7 switches (`7b92161d2`).
  - CPU pool & PLE: watchdog stops stale prefetches (`v0.2.24`, `af34ea030`); `v0.2.26`/`v0.2.29` trim per-row PLE
    `madvise`/mutex overhead (`eae0e2f63`, `188b6b1f0`); `v0.2.28` adds `--ple-io auto` (`--ram-reserve-mib`, default
    2048, `1f1d3db78`), `--ple-io mmap` (`fec5e51f8`), and `--ram-budget-mib` / `--ring-slots` SSD tier (`b73574df1`,
    `70d469af6`).
  - Inkling gains host-RAM conversation parking (`--slot-cache-mib`, `#7620`, `21699a4c0`), disk conversation cache
    (`efafdee95`, `ef5ceb9e9`, `2f0566845`), default-ON picture prompt reuse (`f69ffe7cf`, `948cfa537`), and 128K
    default context (`c18992382`).
  - Serve hardening: donor-gone borrow falls back cleanly to plain prefill (`v0.2.29`, `2e2190a2e`); `STOP` after
    `GEN` is never dropped (`1a8001cf7`, `7904b010e`); `</think>` glued to a code fence closes thinking (`a16119dac`);
    unrenderable prompt prefixes no longer fail requests (`0bf690c8b`); `strata-q4-lite` image requests wait for batch
    slots instead of HTTP 400 (`v0.2.31`, `016dcec2c`); compaction checks the fixed request part (`1dfdb25a8`) and
    refuses starting agents under ~24K window (`52d8d6789`); drafting adds governor backoff (`f773a83ec`),
    `drafting="manual"` (`1fdd26bf9`), wider lookup probing (`main`, `4179c7499`), and `STRATA_DF2_BATCH_AUTO`
    (`cc12cb6ef`).

### Shape engines & user-facing highlights

- **Qwen4-35B-A3B (`strata-q4-lite` & `strata`, `v0.2.26`–`v0.2.31`):** Supports `.strata` v1.1 (v2/v3) and GGUF
  builds (`Unsloth UD-Q4_K_XL`/`UD-IQ4_XS`/`UD-IQ3_XXS`/`UD-Q5_K_XL`/`UD-Q6_K_XL`/`UD-Q8_K_XL`/`UD-Q4_K_M`,
  `ISTA-DASLab GSQ-RCO-IQ2_S`/`IQ3_XXS`/`IQ3_S`, `SC117`, `UkisAI`) up to 1M context (`8198ce896`), quantized KV
  (`--kv fp16|int8|fp8|k8v4|q4_0`, `50a36c541`, `561348bb2`), `--parallel` multi-slot batching (`14322b227`),
  **Looped-Core** (`--loop-adapter`, `--loop-passes 2`, `858ee0744`, `781d9ab62`), `MTP.strata` + DFlash2 drafting,
  `Vision.strata` (`8146b8298`), and the Phase 1–4 suite (`62d4ff75a`: `SpecMoEOff++` & `MoRE` `04bc7e159`, `MonoMoE`
  `78c384e0a`, `UniEP` `44b637336`, `Strata Cache Bridge` `3b4c803c4`, `STRATA_PREFILL_YIELD_TOKENS` `89fb25d6b`).
- **Ling-3.2-Air (`strata-ling32`, `v0.2.25`):** Full HIP support on RDNA2/RDNA3 (`b6184670d`), `--mtp auto`
  (skipped on unified-memory HIP `10b6694fa`), lazy latent KV growth (`1ad43851d`), single-stream MoE default with
  tier store on AMD (`55f85aab4`), expanded-form MLA for MTP prefill chunks (`faab5cb66`), and optional
  `--expert-skip medium` (`--skip-tau 0.05`, off by default, `20f1700ac`).
- **Hy4-Flash (`strata-hy4` / `hy4-flash` GGUF, `v0.2.24`):** CPU experts moved onto Strata's own row kernels
  (`30f5457cc`, bit-exact with GPU `97509d187`), actionable exception reporting (`08e7dba24`), `--hy4-device` /
  `--hy4-peer-device` (`109e89c29`); `hy4-flash` GGUF (`STRATA_BUILD_HY4_FLASH`) remains CUDA-only (`OFF` on HIP).
- **Vision, Web UI & TUI (`v0.2.24`–`v0.2.31`):** `qwen4_vision_strata_to_gguf` (`002bc7acf`), OpenCode image input
  advertisement (`94301cfda`), graceful missing/unreadable vision fallback (`f9f5e3599`, `2ab986f25`), Liquid Glass UI
  overhaul with live tok/s + ppts meter, SQLite cognitive memory & RRF workspace index (`a0fb0aa89`), reduced SSD
  write amplification (`62064d707`), `"Use model files I have"` (`strata scan`, `f1a48f4e3`) + background Download
  service (`94ef73409`) with Hugging Face/ModelScope selector (`17ec1cbc0`), `strata models reset` (`b0363ef12`), and
  TUI auto-pruning of older engines (`02d2159d8`).

### Package-side changes & build verification (`0.2.33.r0.g4f07a6b-1`)

- **Additional `v0.2.32`–`v0.2.33` AMD/HIP highlights:**
  - `v0.2.32` (`ec97dba777`, `90bfe5c787`): keeps standalone `strata-q4-lite` on HIP while preserving non-R9700 `gfx11`
    hipBLASLt `K>2048` dispatch when `STRATA_R9700_Q4` is off, adds ISTA-DASLab GSQ-RCO kquant builds + optional BF16
    word table (`PLE`), and wires one-engine auto-migration on CUDA/SYCL/Metal.
  - `v0.2.33` (`7b1e6c81aa`, `24fb096867`, `c901d5f8d8`, `72d68f0b24`, `3c6d051c4a`, `97505a51aa`): adds HIP
    `gfx11`/`gfx12` WMMA prompt-expert tile for Q4S (`STRATA_Q4S_WMMA`), turns batched verify-window router ON by default
    on HIP, turns auto CPU prefill share OFF when Q4S WMMA runs, sets AMD RDNA3 MTP depth to `--spec 4` (DFlash2 on
    RDNA4), and keeps `--kv-grow` disabled only on the Q4S HIP main route (`b156aa1996`, unaffected on `flash_next` GGUF).
- **Host launcher audit (`strata-launcher`):** Removed legacy `STRATA_PREFILL_ROUTED_STREAM=1` default from the launcher
  (upstream `v0.2.29` `1038736da` dropped it on RDNA3 to prevent 16-copy ring stalls).
- **Snapshot-chain patch regeneration (`4560d0379..4f07a6b18`):**
  - Regenerated `strata-version-commit.patch` (`engine/CMakeLists.txt` + `engine/src/program/generate.cpp` line 4082) and
    `strata-clear-cache.patch` (`engine/src/program/generate.cpp` line 22710) cleanly with zero offsets and verified
    `git write-tree` identical to the chain tip (`1472422aa8de06139b70b6d5024d451f707c481f`).
- **Locked CMake build matrix & verification (`gfx1030;gfx1100`):**
  - Kept default `flash_next` geometry for `strata` so existing GGUF models remain drop-in compatible.
  - Enabled `-DSTRATA_HIP_WAVE32_KERNELS=ON` (RDNA2 `gfx1030` wave32 IQ2/IQ3 expert decode kernels).
  - Added standalone `strata-q4-lite` (`engine/src/q4lite`, `-DQ4LITE_HIP=ON -DQ4LITE_HIP_ARCH="gfx1030;gfx1100" -DQ4LITE_VENDORED_ZSTD=OFF`)
    for `.strata` v1.1 / Looped-Core Qwen4-35B-A3B.
  - Added `strata-ling32` (`-DSTRATA_BUILD_LING32=ON -DLING32_HIP=ON -DLING32_HIP_ARCH="gfx1030;gfx1100" -DLING32_VENDORED_ZSTD=OFF`)
    for InclusionAI Ling-3.2-Air.
  - Verified clean `makepkg -C --nocheck` build (`0.2.33.r0.g4f07a6b-1`): `strata --version` prints
    `strata version: 0.2.33 (4f07a6b18)`, `strata-q4-lite --version` prints `strata-q4-lite 0.1.83`,
    `strata-ling32 --version` prints `strata-ling32 0.1.83`; `ldd` across all 11 shipped binaries confirms zero
    `libggml`/`libllama` linkage and zero missing libraries; `strings` confirms `CLEAR_CACHE: flushed` / `CLEARED %zu`;
    `BUILD.json` records `version: "0.1.83"` and `archs: ["gfx1030", "gfx1100"]`; `namcap PKGBUILD` is clean and
    `namcap strata-engine-git-hip-0.2.33.r0.g4f07a6b-1-x86_64.pkg.tar.zst` matches the accepted baseline.

---

## 2026-11-28 — 0.2.21.1.r0.g2af30cc → 0.2.23.r0.g4560d03 (271 commits)

Upstream window `2af30ccaa..4560d0379`: covers **v0.2.22** and **v0.2.23** (Control / `strata-inkling` `0.1.70`,
Qwen engine `0.1.69`, `strata-hy4` `0.1.67`, +271 non-merge commits).

### Breaking / adopt now

- **Greedy-under-MTP scoped to Qwen3.6 only (`#7070`):** Flash-Next and Gyro take the model card's sampling when a
  client omits sampling parameters — narrows the `#6536` default. No effect on our serve path (`local-chat-strata.sh`
  pins `temperature`/`top_p`/`top_k` in the generated config).
- **4-row dot kernels became the CPU-expert default from 2 tokens per expert call (`#7075`):** Was opt-in
  `STRATA_DOT_X4=1` (previously kept OFF due to `#6552`). Measured on this host (2026-11-28 battery): DOT_X4 ON
  75.65 vs OFF 76.1 median (+0.6%, inside noise), lend-reserve 50 −3.7%, parallel=2 −3–5% → **zero env pins
  adopted; straight upgrade**.
- **Inkling sampling & thinking defaults:** Unnamed requests get model-card sampling (temperature 1.0, `#7092`);
  thinking budgets cap at the level's default (coding clients' default `budget_tokens: 31999` on `/v1/messages` caps
  at 8192, `#7133`). Inkling-only; no Flash-Next effect.
- **Conversation cache RAM gate growth (`#7044`):** Inert for us (`LCHAT_STRATA_CONV_CACHE_MIB=16384` pinned
  explicitly; spill-then-clear `CLEAR_CACHE` + `LCHAT_STRATA_IDLE_CACHE_CLEAR=3600` remain the reclaim path).
- **Layer-split lend reservation (`STRATA_SPLIT_LEND_RESERVE`, `#7089`):** Stays whole by default; opt-in half
  reservation tested and not adopted.
- **`.strata` v1.1 16 KiB-aligned layout variant (`382dd7d55`, `55cff4c93`):** Both C++ and Python readers accept
  4 KiB and 16 KiB files transparently.

### Host-adoption & serving notes

- **`local-chat-strata.sh`:** No required changes.
- **`strata-launcher.py`:** Removed legacy `/slots` save-on-`SIGUSR1` / restore-on-`SIGUSR2` path (`SIGUSR2` kept
  as explicit no-op so the sleep hook's resume signal cannot terminate the service).
- **Docs synced:** Updated `docs/inference/chat-strata.md` (removed dead `STRATA_DENSE_MMQ=1` and
  `STRATA_ROUTE_TAIL_SKIP=7`, resolved `HSA_USERPTR_FOR_PAGED_MEM=1`, documented persistent
  `--conversation-spill-persist` + `SIGUSR1` spill-then-clear flow).
- **Inkling DFlash 2 on RDNA2/RDNA3 (`60aedcda9`):** HIP wave32 drafter port, loaded residency-first, reading
  pre-quantized `strata-dflash2-q1` sidecar; embedded DSpark retired on GPU backends. Flash-Next MTP setup
  unaffected.
- **RDNA2 (`gfx1030`) Inkling prefill:** 64×64 tiled `fdot2` dense GEMM default ON (+22% prefill,
  `STRATA_HIP_RDNA2_GEMM=0` rolls back); tiled grouped-MoE prefill opt-in `STRATA_HIP_RDNA2_MOE=1`; KV stays FP16 on
  ≤12 GB cards.
- **Native GGUF expert decode (`e1ff7b5f9`):** `IQ2_XXS`/`IQ2_XS`/`IQ2_S`/`IQ3_S`/`IQ1_S`/`Q2_0` on RDNA2+RDNA3;
  `--turbo` / `--turbo-max` tail-skip presets (`STRATA_INK_TAIL_SKIP`); custom local `.gguf`/`.strata` builds.
- **Serve / tool-calling fixes:** `--parallel 2` long-chat protection + slot-0 DFlash 2 preference (`#7226`); tool
  result preserves call name (`#7051`); `/v1/responses` keep-alive during custom tool-call streaming (`#7132`);
  progress-aware engine READY wait (`#7060`); Inkling CPU vision 0.8 MP scaling + silence-watchdog exemption
  (`#7043`); `strata launch` keypress freeze fix (`#7183`); engine crash no longer blamed on RAM (`#7245`).

### Package-side changes this iteration

- **Re-anchored `strata-version-commit.patch`:** Upstream 0.2.22 inserted `include(.../cmake/strata_symbols.cmake)`
  into the `engine/CMakeLists.txt` hunk context; regenerated at `v0.2.23`, zero-offset clean apply.
- **`strata-clear-cache.patch`:** Applied unchanged (no drift).
- **No PKGBUILD metadata change:** Build targets and `-D` flags carried over (upstream `libgomp` bundling is
  release-bundle-only).
- **Verified:** `strata --version` = `0.2.23 (4560d0379)`; `strata-inkling` = `0.1.70`, `strata-hy4` = `0.1.67`;
  zero `libggml`/`libllama` linkage across all shipped binaries; spill-then-clear `CLEAR_CACHE` strings present;
  `BUILD.json` archs `gfx1030+gfx1100`; `namcap PKGBUILD` clean; package scan unchanged vs. accepted 0.2.21.1
  baseline (same 16 optional-tooling python-dep errors); `.SRCINFO` regenerated.

---

## 2026-11-25 — 0.2.16.r4.g58ee322 → 0.2.21.1.r0.g2af30cc (770 commits)

Upstream window `58ee32277..2af30ccaa`: spans **v0.2.17**–**v0.2.21.1** (Control `0.1.68`, engines `0.1.67`, +770
non-merge commits).

### Breaking / adopt now

- **`STRATA_DENSE_MMQ=1` dead no-op (`#6269`):** Dead since 0.2.16 and now warns on startup — removed from
  `local-chat-strata.sh` and `strata-launcher.py`.
- **Persistent SSD conversation-spill tier (`--conversation-spill-persist`, `0f1738e61`, `#6833`):** Parked
  conversations evicted to NVMe persist across restarts/reboots under `<spill-dir>/fp-<model-fingerprint>/` with
  built-in LRU (`--conversation-spill-mib`). Adopted (`LCHAT_STRATA_CONV_SPILL_PERSIST=true`), retiring the legacy
  Python NVMe janitor.
- **`CLEAR_CACHE` upgraded to spill-then-clear (`strata-clear-cache.patch`):** Evicts parked RAM conversations
  through `conversations.evict_oldest()` → `evict_sink` → `spill_writer->wait_idle()` → `spill_reclaim()` before
  trimming host heap. Paired with `LCHAT_STRATA_IDLE_UNLOAD=0` and `LCHAT_STRATA_IDLE_CACHE_CLEAR=3600` + S3
  pre-suspend `SIGUSR1`.
- **Default API requests stay greedy under MTP (`#6536`):** Model-card sampling defaults no longer silently disable
  MTP drafting when clients omit sampling parameters.

### HIP & serving notes

- **HIP & RDNA2–3:** Linux HIP disables kernel NUMA balancing on engine memory (`#4866`); `STRATA_POOL_DEP=1`
  default ON; `STRATA_GR_FUSED` fixed on HIP (`#6730`/`#6760`); RDNA3 Wave-2 WMMA/LDS decode + Unsloth WMMA/DP4A
  dispatch (`5ea521afe`, `7c3f971e1`); ROCm 10.2+ `hipblaslt_ext::getKernelNameFromAlgo` compat (`a34979fc9`).
- **Batched MTP & QSA stream batching (`0f1738e61`):** `STRATA_BATCH_MTP_FUSED=1` (`LCHAT_STRATA_BATCH_MTP_FUSED`)
  for `parallel > 1`.
- **Serve / tool-calling:** `/v1/models` publishes `max_model_len`, `context_length`, `max_context_length`,
  `meta.n_ctx`, output cap, and `GET /v1/models/{model_id}`; tool-call & reasoning recovery fixes (`#4923`, `#5183`,
  `#5605`, `#5804`, `#5883`, `#6022`, `#6120`, `#4035`); crash-loop guard (`264b155dd`); per-key `api_keys`
  concurrency limits (`#5004`).

### Package-side changes this iteration

- **Expanded build targets (B1):** Added `strata-q36`, `strata-inkling` (`-DSTRATA_BUILD_INKLING=ON
  -DSTRATA_BUILD_INKLING2=ON`), `strata-hy4` (`-DSTRATA_BUILD_HY4=ON`, added `zstd` to `depends`), CPU fallback
  `strata-vision` alongside GPU `strata-vision-hip`, and CLI tools (`strata-gguf`, `strata-dequant`, `strata-plan`).
  `/usr/bin/strata` symlinks all shipped binaries into `$app/terminal/engine/`; `BUILD.json` records `vision_cpu`
  and `vision_gpu`.
- **Upgraded `strata-clear-cache.patch`:** Re-anchored to `v0.2.21.1` and upgraded from drop-only to
  spill-then-clear.
- **Re-anchored `strata-version-commit.patch`:** Zero-offset clean apply.
- **PKGBUILD hygiene:** Removed redundant `python` from `makedepends` (`namcap PKGBUILD` 0 warnings/errors).
- **Verified:** `strata --version` = `0.2.21.1 (2af30ccaa)`, `--expert-support 22,20,2560,640` = `supported`,
  `strata-hy4`/`strata-inkling` = `0.1.67`, zero `libggml`/`libllama` linkage, `CLEAR_CACHE` spill-then-clear
  strings present, `namcap` clean, `.SRCINFO` regenerated.

---

## 2026-11-19 — 0.2.15 → 0.2.16.r4.g58ee322 (609 commits, split out to standalone package)

Upstream window `c77572806..58ee32277`: **v0.2.16+4** (Control/Terminal `0.2.16`, engines `0.1.61`–`0.1.62`, +609
non-merge commits). First build as standalone `strata-engine-git-hip` (split out of `libggml-git-hip`'s
`strata-engine-git-ggml-hip`).

### Breaking / adopt now

- **Engine fully left llama.cpp ("own-stack" steps 1–10):** MMQ build path and vendored `ggml-cuda` removed; x86
  CUDA/HIP release builds link no `ggml-base`/`ggml-cpu`; `strata-vision` runs without `mtmd`/`llama`/`ggml`.
- **Strata 0.2.16 tree layout move (`4058aa782`):** Top level reorganized into `app/`, `engine/`, `terminal/`,
  `docs/`, `tools/`.
- **Conversation cache SSD tier (`#5697` P2):** Evicted parked conversations spill to disk in the background per
  engine process; `CLEAR_CACHE` stays ours.
- **Serving API origin check:** Without an API key, cross-origin web pages cannot access `/v1`.
- **`/v1/models` context window metadata (`#3931`, `#5893`):** Publishes `meta.n_ctx` and `context_length`.

### HIP & serving notes

- **HIP on RDNA2/RDNA3:** `gfx103x` uses FP16 prompt GEMMs and `PcieAuto` by default (`#5151`, `#4007`); `gfx1100`
  takes Gyro trellis experts on fused prompt kernels (`#6067`); ROCm 10.1 `lib/llvm/bin` HIP compiler discovery
  (`#6071`).
- **Tool-calling & drafting:** Malformed tool-call recovery (`#6032` R1–R6, linear-time >4 KB streamed strings
  `#4686`, `/v1/responses` `tool_choice: required` + Anthropic errors + `include_usage`); DFlash 2 slot-size
  pricing and `HF_ENDPOINT` support; `--expert-support` without GPU (`#6059`); `run-defaults.json`.

### Package-side changes this iteration

- **Standalone split:** `replaces=('strata-engine-git-ggml-hip')`, `provides`/`conflicts` for `strata-engine` and
  `strata-engine-git`; `pkgver()` now derives from Strata's own git tags.
- **Removed `strata-system-ggml.patch`** and `STRATA_USE_SYSTEM_GGML`/`STRATA_NO_PREFILL_MMQ` flags.
- **Layout migration:** Builds `-S Strata/engine` and `-S Strata/terminal/tools/vision`; installs read-only tree
  under `/usr/share/strata` and binaries under `/usr/lib/strata/engine`; `/usr/bin/strata` materializes
  `$STRATA_HOME/app/{terminal,engine}` and migrates pre-0.2.16 `Strata-data` via symlink.
- **Re-anchored** `strata-version-commit.patch` and `strata-clear-cache.patch` onto the new `engine/` paths.
- **Verified:** `strata --version` = `0.2.16 (58ee32277)`, zero `libggml`/`libllama` linkage, `CLEAR_CACHE` handler
  strings present, clean `updpkgsums && makepkg -C --nocheck`.

---

## 2026-11-18 — 0.2.13.1 → 0.2.15 (736 commits, built as split package)

Upstream window `v0.2.13.1..c77572806`: **v0.2.15** (Control/Terminal `0.2.14`–`0.2.15`, engines `0.1.60`, +736
non-merge commits), built as `strata-engine-git-ggml-hip` inside `libggml-git-hip`.

### Breaking / adopt now

- **`CLEAR_CACHE` split into `strata-clear-cache.patch`:** Legacy `--disk-spill*` flags removed upstream (`#5697`
  releases parked-conversation RAM on eviction); `CLEAR_CACHE` retained for pre-suspend RAM reclamation.
- **CPU expert path moved to `STRATA_OWN_CPU_QUANT` (default ON on x86):** Expert pool and DeepSeek/Flash CPU lanes
  moved off `ggml-cpu` onto Strata's own AVX2/AVX-512-VNNI quant layer.

### Features & verification

- Boolean tool-argument parsing (`True`/`False`), stop-without-timeout draining, per-model drafting on/off/auto
  config, and HIP build of upstream's own Qwen ViT tower (`strata_vit_own`).
- Verified `strata --version` = `0.2.15 (c77572806)` and `CLEAR_CACHE` handler strings (`CLEARED %zu`).

### Provenance

Pre-0.2.16 split-package history (`libggml-git-hip` `11753.r0.gd8d9297-1` through `12522.r0.g2cbfc3c-1`) lives in
[`../libggml-git-hip/PKG-CHANGELOG.md`](../libggml-git-hip/PKG-CHANGELOG.md).
