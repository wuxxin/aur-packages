# Arch `ggml` / `llama-cpp` / `whisper-cpp` — system-facing status summary & upgrade log

What each official Arch Linux `extra` upgrade of **`ggml`** (+ `ggml-hip`, `ggml-vulkan`, `ggml-blas`), **`llama-cpp`**,
and **`whisper-cpp`** brings to **our system** (the mypai `local-inference` stack: `local-tiny` `:20081` serving
`Nanbeige4.3-3B` on iGPU `Vulkan0` with `--kv-unified --flash-attn on` `q4_0` KV, `local-embedding` `:20082` serving
`Qwen3-Embedding-0.6B` on `Vulkan0`, `local-stt` `:20090` serving `whisper-server` `large-v3-turbo-q5_0` on `Vulkan0`,
disabled `local-rerank` `:20086`, plus ad-hoc `gfx1100` RDNA3 HIP/Vulkan and `zen4` CPU runs).

We use **only official Arch `extra` binaries** (the former custom `libggml-git-hip` split package is retired; see
[`docs/inference/llama-usage.md`](../../../docs/inference/llama-usage.md)). Privacy-neutral by design: no hostnames,
users, or home paths. Entries are append-only at the top, one per Arch upgrade wave.

Raw installed-vs-latest Arch status, live Arch GitLab PKGBUILD flag checks, and filtered upstream commit deltas are
auto-generated in [`llama-status.md`](./llama-status.md).

---

## Maintenance: tracking official Arch `ggml` / `llama-cpp` / `whisper-cpp` updates

Run from `submodules/aur-packages/`:

1. **Refresh Arch status & regenerate raw delta dump:**
   ```bash
   python scripts/update-llama-status.py --days 14 --write
   ```
   This checks installed Arch versions (`pacman -Q`), local sync DB (`pacman -Si`), and live Arch GitLab `extra`
   PKGBUILDs (`ggml`, `llama-cpp`, `whisper-cpp`) — including GPU target & FlashAttention flag checks — updates
   lightweight blobless bare caches under top-level `scratch/{ggml,llama-cpp,whisper-cpp}.git`, and writes
   `research/llama-status.md`.
2. **Draft / finalize the top entry in this file (`research/llama-status-summary.md`):**
   - Review `research/llama-status.md` (especially **Installed Arch vs. Latest Arch & Upstream Status**, **Arch `extra`
     PKGBUILD Flag Check**, **Pending Arch Upgrade Delta**, and **Unreleased on `master`**).
   - Maintain an **Upcoming (preview)** entry while newer Arch packages are queued in `extra` / GitLab; once
     installed via `sudo pacman -Syu` and services are live-verified, convert it into a dated finalized entry.
3. **Install & verify on host:**
   ```bash
   sudo pacman -Syu
   llama-cli --list-devices
   systemctl --user restart local-tiny.service local-embedding.service local-stt.service
   ```
   Verify `http://127.0.0.1:21080/health` (`status: "ok"`), `local-tiny` & `local-embedding` logs (`kv_unified = 'true'`),
   and iGPU VRAM headroom via Principal Gateway.

---

## Upcoming (preview) — Arch `ggml 1.2.0-3 → 1.3.0-1`, `llama-cpp 1.1.1-1 → 1.2.0-1` (plus upstream `whisper-cpp v1.9.6`)

Pending Arch `extra` updates already tagged in Arch GitLab (waiting to land in local sync mirrors): **`ggml` `1.3.0-1`**
(`v1.2.0..v1.3.0`, +215 commits, 2026-12-16) and **`llama-cpp` `1.2.0-1`** (`v1.1.1..v1.2.0`, +391 commits, 2026-12-16),
plus **`whisper-cpp` `v1.9.6`** upstream (Arch `extra` still at `1.9.5-2`, +454 commits in `v1.9.6` + 305 on `master`).
Curated for this system; raw deltas and PKGBUILD flag checks live in [`llama-status.md`](./llama-status.md).

### Breaking / architecture — check before `pacman -Syu`

- **Arch `ggml 1.3.0-1` drops `gfx9*`/`gfx10*` from `ggml-hip`:** Arch PKGBUILD now filters
  `grep -Ev '^gfx(9|10)'` with `-DCMAKE_HIP_FLAGS=-mcmodel=large` to stay within the ±2 GiB relocation limit.
  - **`gfx1100` (RDNA3, active dGPU):** Fully supported (no impact).
  - **`gfx1030` (RDNA2, currently uninstalled):** Official `ggml-hip` will no longer contain `gfx1030` device code;
    use `ggml-vulkan` or a local narrow-target `ggml-hip` rebuild if `gfx1030` returns (documented in
    `docs/inference/llama-usage.md`).
  - **HIP FlashAttention quants:** Continues compiling upstream's default symmetric KV set
    (`f16/bf16/q8_0/q4_0/f8_e4m3`); our `q4_0`/`q4_0` KV stays fully accelerated.
- **`llama-cpp 1.2.0`: `RANK` pooling rejected on `/embeddings` & `/v1/embeddings` (`cc063c92c`, `#30068`):**
  Reranker models must be called on `/rerank` (already matches our `local-rerank` config in `config/inference/router.yml`).
- **`llama-cpp 1.2.0`: oversized batches return an error instead of aborting (`d293b7dad`, `#30523`):**
  Batch requests exceeding `n_batch`/`n_ubatch` return a clean HTTP error instead of crashing `llama-server` (good
  hardening for `local-embedding`).

### Direct `mypai` wins (`Vulkan0` iGPU, `gfx1100` HIP/Vulkan, `zen4` CPU)

- **`Vulkan0` (`local-tiny` & `local-embedding` — directly accelerates our `q4_0` KV + `--flash-attn on` setup):**
  - `ggml 1.3.0` (`7cdfcb5c`, `#30738`): **dequant+transpose fast path for `Q4_0` KV cache in Vulkan Flash Attention**
    (plus `7795d579`, `#34371` for `Q5_1`/`Q5_0`/`Q4_1`/`IQ4_NL`) and scalar FA fix for narrow KV tiles (`2ed4795b`,
    `#33779`).
  - On-demand Vulkan shader compilation via `shaderc` (`6082bfc5`, `#33639`), in-place `rms_norm_mul_rope` with OOB
    read clamp (`610dbb0b`, `43892f0c`), and `ggml-alloc` in-place view reuse (`b02d499c`) + in-place scheduler growth
    (`53e34e36`).
- **`llama-server` 1.2.0 reliability (`local-tiny` `--parallel 2`, `local-embedding`):**
  - Clears prompt state on slots aborted by a failed decode (`b40e0def7`, `#33777`), thins old checkpoints
    (`882eca0e0`, `#34101`), fixes KV idle-slot handling (`4f0f9685e`, `#34790`), preserves stop requests during model
    load (`7c02357ab`, `#33901`), adds async-signal-safe signal handling (`df636cd87`, `#33481`), fixes `oneOf`/`anyOf`
    JSON schema properties (`6606b17dd`, useful for `llm-judge`), adds `/models/unload?wait=1` (`0a78c1a33`), and
    introduces `.sock` control / service mode (`ab8c2a34c`, `cb25b1e17`).
- **`gfx1100` (RDNA3) HIP & Vulkan:**
  - **Vulkan RDNA3:** Disables FA `q_in_regs` above head size 64 (`11b82749`, `#34072`), disables RADV `cm1` MMQ magic
    bias (`4b68d565`, `#33651`), tunes FA flip shader for large `ubatch` (`9c6a0009`, `#33683`), optimizes RDNA3/4
    vision encoders (`b76f1ae0`, `#33800`), and fixes AMD allreduce slowdown (`28d6f7f2`, `#34027`).
  - **HIP RDNA3:** Raises MMF cutoff from 8 to 14 columns (`a99b8796`, `#34229`), adds staged uploads for mmapped
    weights (`78c7797c`, `#33482`), fixes LLVM 21 segfault in `gated-delta-net-mma` (`aba8add6`, `#34354`), adds DPP
    `warp_prefix_inclusive_sum` (`b8f6a72b`, `#32867`), and uses `q4_0`/`q8_0` K/V in the tile kernel (`1e5dabf9`,
    `#31234`).
- **CPU (`zen4`):** Quantized & asymmetric KV in CPU tiled Flash Attention (`15ea01c5`, `#33664`), decode prefetch
  (`84539d25`, `#34580`), and AVX-VNNI `Q4_K` 8×8 repack GEMM (`68310cab`, `#33343`).

### Horizon watch (upstream `master` / future Arch releases)

- **`llama-cpp` `master` (`v1.2.0..38551e82b`, +204 commits — next release `v1.3.0`):**
  - **Unified KV hardening (directly relevant to `local-tiny`):** Pauses and recomputes when `--kv-unified` is full
    (`a537382b2`, `#33562`), shares common prefixes across parallel slots (`7de71dc21`, `#32358`), sizes unified k-pool
    reserve by stream count (`0c4e8c850`, `#34964`), and re-creates KV if FA resolves off (`8f3abefc7`, `#26460`).
  - **Vulkan & HIP:** Vulkan command-buffer capture/reuse (`0e2d1bcc0`, `#34011`), RDNA scalar FA speedup (`50e24fd01`,
    `#34153`), graceful `VK_ERROR_DEVICE_LOST` recovery instead of abort (`37ef73b56`, `#27183`), HIP RDNA3 `J=32` MMQ
    register-spill fix (`b06819177`, `#31751`), and persistent disk KV/prompt cache (`571cefad8`, `#32303`).
- **`whisper-cpp` `v1.9.6` & `master` (not yet packaged in Arch `extra`, still on `1.9.5-2`):**
  - **`v1.9.6`:** Fixes Flash Attention attending to padded K/V in encoder/cross-attention (`e4acdfdf`, `#4127` —
    directly relevant to `local-stt --flash-attn`), fixes missing language ID when VAD strips all audio (`bd9e1a12`,
    `#4158`), clamps segment end times (`727d3e76`, `#4137`), and adds Unix `.sock` support in `whisper-server`
    (`482279b8`, `#4124`).
  - **`master`:** Fixes KV realloc use-after-free (`9f255e3b`, `#4218`), `offset_ms` in `--language auto` (`422ffdd9`,
    `#4177`), greedy decode `expf` skip (`45acbbae`, `#4230`), and `whisper-bench --device` (`e96e4ce1`, `#4135`).

---

## 2026-12-21 — Migration from custom `libggml-git-hip` (`12550`) to official Arch 1.x

Retired all 8 custom `libggml-git-hip` (`12550.r4.g7fce543-1`) split packages and switched to official Arch `extra`
binaries:

- **Installed baseline (live-verified post-reboot 2026-12-21):** `ggml 1.2.0-3`, `ggml-hip 1.2.0-3`,
  `ggml-vulkan 1.2.0-3`, `ggml-blas 1.2.0-3`, `llama-cpp 1.1.1-1` (`b12977`), `whisper-cpp 1.9.5-2` (`local-inference.target`
  6/6 healthy; Arch `extra` sync mirrors confirmed still on `1.2.0-3` / `1.1.1-1` / `1.9.5-2` as of 2026-12-21, with
  `ggml 1.3.0-1` / `llama-cpp 1.2.0-1` queued above as `Upcoming (preview)`).
- **Service tuning & verification:** Switched `local-tiny` (`:20081`) and `local-embedding` (`:20082`) in
  `local-inference.yml` to `--kv-unified --flash-attn on --cache-type-k q4_0 --cache-type-v q4_0`, saving ~929 MiB of
  iGPU VRAM (`7,836 → 6,907 MiB` on `card2`). Confirmed `llama-cli --list-devices` loads `ROCm0`/`ROCm1`/`Vulkan0`/
  `Vulkan1`/`BLAS`/CPU from `/usr/lib/ggml/` and all 5 active `local-router` backends are online.
- **Full usage & retired-package restoration guide:** [`docs/inference/llama-usage.md`](../../../docs/inference/llama-usage.md).
