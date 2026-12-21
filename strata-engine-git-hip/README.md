# strata-engine-git-hip

AUR-style private HIP/ROCm build of [Niko1221/Strata](https://github.com/Niko1221/Strata) for AMD RDNA GPUs,
tracking upstream `main`.

Upgrade history, upcoming changes, and maintenance/patch-regeneration workflow live in
[`../research/strata-status-summary.md`](../research/strata-status-summary.md) (paired with auto-generated
upstream details in [`../research/strata-status.md`](../research/strata-status.md)).

## Local modifications to upstream Strata

| Patch | What it does | Upstream touchpoint |
|---|---|---|
| `strata-version-commit.patch` | Extends `STRATA_VERSION` with `STRATA_TAG_VERSION` and `STRATA_BUILD_COMMIT` (read from git/BUILD_ID) so `strata --version` prints e.g. `strata version: 0.2.23 (4560d0379)`. | `engine/CMakeLists.txt`, `engine/src/program/generate.cpp` |
| `strata-clear-cache.patch` | Adds a `CLEAR_CACHE` stdin serve-protocol command that evicts parked RAM conversations through `evict_sink` (flushing to persistent SSD spill when enabled), waits for `spill_writer`, shrinks idle pools, and trims host heap, replying `CLEARED <n>`. Used by idle cache-clear timers and S3 pre-suspend hooks. | `engine/src/program/generate.cpp` |

## Shipped binaries (`/usr/lib/strata/engine/`)

- `strata` — main HIP engine (`flash_next` geometry with `-DSTRATA_HIP_WAVE32_KERNELS=ON`, Qwen4-35B-A3B / Qwen3.8-Flash-Next, DeepSeek, etc.)
- `strata-nemochonk` — standalone HIP engine (`engine/src/nemochonk/hip`, target `ncx`, `-DNC_HIP_ARCH=...`) for Mistral 5 NemoChonk-Nano-95B-A7B (`.strata` v1.2/v3.1, GGUF, safetensors) with in-process Pixtral vision and DMTP-5
- `strata-ling32` — standalone HIP engine (`-DSTRATA_BUILD_LING32=ON -DLING32_HIP=ON`) for InclusionAI Ling-3.2-Air (`.strata` v1.1)
- `strata-q36` — dedicated HIP engine for Qwen3.6-35B-A3B
- `strata-inkling` — standalone HIP engine for Inkling-2-Mini (`.strata` v1.1) with in-process vision and 1..64 batching
- `strata-hy4` — standalone HIP engine for Tencent Hy4-Flash 220B-A12B (`.strata`, linked against system `zstd`)
- `strata-vision-hip` / `strata-vision` — self-contained GPU (HIP) and CPU fallback Qwen ViT picture readers
- `strata-gguf`, `strata-dequant`, `strata-plan` — CLI artifact and planning utilities

**PKGBUILD specifics (not patches):** standalone package since Strata 0.2.16 (links zero `ggml`/`llama.cpp`/`mtmd`;
`provides`/`conflicts` `strata-engine`, `strata-engine-git`, `strata-engine-git-ggml-hip`, `replaces`
`strata-engine-git-ggml-hip`); tag-based `pkgver()` via `git describe --long --tags`; RDNA HIP target whitelist
derived from `rocm-supported-gfx` (override with `AMDGPU_TARGETS=`); `BUILD.json` metadata generation; read-only
`/usr/share/strata` tree materialized into `${STRATA_HOME:-~/.local/share/strata}/app` by `/usr/bin/strata`
(including pre-0.2.16 `Strata-data` symlink migration).
