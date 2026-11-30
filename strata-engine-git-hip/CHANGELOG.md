# Curated changes — Strata update windows for this system

Consumer-facing digest of upstream Strata deltas between two `strata-engine-git-hip` builds, filtered to what is actionable on **this system**: an Arch Linux x86_64 workstation with two AMD RDNA GPUs (gfx1030 + gfx1100), running strata-engine serving a Qwen3.8-Flash-Next MoE (MTP drafter, web chat/agent tooling over `strata serve`). The llama.cpp-suite digest lives in [../libggml-git-hip/CHANGELOG.md](../libggml-git-hip/CHANGELOG.md); complete per-source commit listings for all components (incl. Strata) in [../libggml-git-hip/full-changes.md](../libggml-git-hip/full-changes.md). "This system" means the deployment described above — no hostnames, no personal paths.

## How to regenerate this file (next iteration):

Append a new "Window:" section; never rewrite older ones. Procedure:

1. **Baseline pin**: the installed pkgver encodes Strata directly (`0.2.x.rN.gHASH` = tag + N commits + `HASH`); live pins from `strata --version` and `/usr/lib/strata/engine/BUILD.json`.
2. **Fetch**: run `updpkgsums` in this package dir (refreshes the local Strata git mirror). VCS sum stays SKIP.
3. **Range log**: `git -C Strata log --no-merges --date=short --pretty='%h %ad %an: %s' <old-tag-or-hash>..HEAD`. Save to `../scratch/chlog/`; append the complete listing to a "Strata" section in [../libggml-git-hip/full-changes.md](../libggml-git-hip/full-changes.md).
4. **Filter** for this system: `hip|rocm|gfx|amd|kfd`, `serve|launch|engine|prefill|expert|quant|iq[0-9]|mtp|draft|cache|spill|nvme|vision|qwen3|deepseek`; drop `windows|strix|arc|sycl|metal|arm|neon|780m|integrated` noise. Read every surviving line fully — this component is the workload, not a dependency.
5. **Prove**: after building, re-check `strata --version`, `ldd` on the engine (must stay ggml/llama-free), the `CLEAR_CACHE` strings, and any new CLI surface before writing "Verified".
6. Record patch drift fixes in [PKG-CHANGELOG.md](PKG-CHANGELOG.md) (package history), consumer consequences here — keep the two roles separate.

## Window: 2026-11-14 → 2026-11-18 (`v0.2.13.1` → `v0.2.15`, built as split package)

| from (installed) | to (built, pending install) |
|---|---|
| v0.2.13.1, engine 0.1.59.1 | **v0.2.15**, Control/Terminal 0.2.14–0.2.15, engines **0.1.60** (`c77572806`), +736 commits (range, no-merges) |

### Breaking / adopt now

- **`CLEAR_CACHE` stays** — split out of the removed spill scaffold into `strata-clear-cache.patch`; the pre-suspend hook works unchanged (drops parked conversations, trims heap, answers `CLEARED <n>`). What is gone: the `--disk-spill*` flags (they never persisted anything; upstream #5697 now releases parked-conversation RAM on eviction and park pools are budget-accounted).
- **CPU expert path changed**: engine 0.1.60 builds the expert pool and DeepSeek/Flash CPU lanes on Strata's own quant layer (`STRATA_OWN_CPU_QUANT`, default ON on x86) — ggml-cpu is out of the pool, bit-exact against it (AVX2/AVX-512-VNNI/Q4_0/Q5/IQ4_NL/MXFP4; NVFP4 scale decode 5× faster). Expect changed CPU-side decode throughput on our dynamic expert offloading; benchmark before/after on upgrade.

### Features worth wiring in

- **Serve/chat**: declared boolean tool arguments accept `True`/`False` (tool-calling agents), stop-without-timeout drains requests, parked-message routing and agent-question notifications fixed; Drafting on/off/auto control per model — our MTP-drafted Flash-Next setup can pin drafting from config instead of environment.
- **Vision**: upstream own Qwen ViT tower (`tools/vision/own`) now has a HIP build; our package built it (`strata_vit_own` linked into `strata-vision`). Upstream default was mtmd — try `--tower own|auto` when testing the multimodal reader.
- **Strix/integrated-GPU arena work** (unregistered expert arena, KFD quiet switches): not applicable to gfx1030/gfx1100 desktop cards; ignore unless a second machine joins.

### Verified in this build

- `strata --version` printed `strata version: 0.2.15 (c77572806)`; the built engine binary contained the `CLEAR_CACHE` handler (`CLEARED %zu`).

## Window: 2026-11-18 → 2026-11-19 (`v0.2.15` → `v0.2.16+4`, split out into this package)

| from (installed) | to (built, pending install) |
|---|---|
| v0.2.15 (`c77572806`) | **v0.2.16+4** (`58ee32277`), Control/Terminal 0.2.16, engines 0.1.61–0.1.62, +609 commits (range, no-merges) |

### Breaking / adopt now
- Up to 2026-11-18 Strata shipped as the split package `strata-engine-git-ggml-hip` of `libggml-git-hip`; from v0.2.16 it is this standalone package (the engine links no ggml/llama.cpp at all).
- **Strata 0.2.16 layout move**: the top level is now `app/`, `engine/`, `terminal/`, `docs/`, `tools/` (commit `4058aa782`). Every path our PKGBUILD and patches reference has moved — this build carries the patch/packaging migration. A clone's first run renames old state into `terminal/`; `setup.py --update` now self-updates via git pull.
- **Engine fully leaves llama.cpp** ("own-stack" steps 1–10): the MMQ build path and vendored ggml-cuda are removed, x86 CUDA/HIP builds link no ggml-base/ggml-cpu, quant format headers are Strata's own, docs state "the engine build does not fetch or use llama.cpp". The picture reader `strata-vision` runs without mtmd/llama/ggml (mtmd fallback and the "Picture reader" setting removed; our tower under `auto` on every GPU). Consequence: `strata-system-ggml.patch` deleted, package split out of `libggml-git-hip` into this directory.
- **Conversation cache SSD tier** (#5697 P2): evicted parked conversations are written to disk as session files in the background, matched and read back; one budgeted folder per engine process (dead ones cleaned); a park that cannot fit is refused before anything is evicted, and the RAM gate stops evicting when memory does not come back. This is upstream's answer to our parked `strata-spill-plan.md` — conversation-level persistence, not raw KV bytes; `CLEAR_CACHE` stays ours.
- **Serving API security default**: without an API key, web pages from other origins cannot use `/v1` (Origin check incl. empty Origin and GET /v1). Local browser-based clients must send the key or be same-origin.
- `/v1/models` now reports each model's context window (`meta.n_ctx`, `context_length`) — clients can drop engine-private port probes (#3931, #5893).

### Features worth wiring in

- **HIP on our cards**: RX 6000 (gfx103x) reads prompts with FP16 GEMMs by default and PcieAuto is on by default (#5151, #4007 — measured on gfx103x); the start-up tip asking for `STRATA_HIP_PROMPT_F16=1` is gone on gfx103x. RX 7000 (gfx1100–1102) takes Gyro trellis experts on fused prompt kernels (#6067). Package-side: HIP builds against kpack ROCm carry rocBLAS device code in-package and point the loader at it (#5060); setup finds the HIP compiler under `lib/llvm/bin` (rocm-core 10.1, #6071); engine test-starts only see cards the package has code for (#6015). RX 6600-class (gfx1032) joins the RX 6000 package and setup vocabulary (#5174).
- **Tool-calling robustness** (agents on `strata serve`): full recovery parser family for damaged/malformed tool calls (`#6032 R1–R6`, Claude `<invoke>/<parameter>` dialect, XML-element parameters, `anyOf/oneOf` types, >4 KB streamed string values made linear-time #4686); a reply ending in unrunnable tool markup is retried once and marked `strata_unread_tool_markup`; failed tool calls feed the model a tool error (max twice) instead of dead turns; `/v1/responses` honors `tool_choice: required`, accepts Codex multi-agent v2 items, answers Anthropic-shaped errors, streams usage in its own final chunk on `include_usage`.
- **Drafting**: DFlash2 confidence priced at the pack's real slot size (IQ3_S and above), stock-pack-missing falls back to the tuned pack not to no drafter, explicit `--draft-model` files are kept, DFlash2 downloads honour `HF_ENDPOINT`, drafting decisions follow the config's card family on mixed NVIDIA+AMD machines.
- **Engine ops**: `--expert-support` reports GPU expert-kernel support without a GPU (#6059); `--ple-gguf` recognizes PLE-table-only files (#6026); `STRATA_CKPT_ASYNC` single-owner checkpoint staging; `--prompt-cache-every` checkpoints sit on the resumed request's grid; refused parks counted by reason in `/metrics`; `run-defaults.json` for user-wide launch defaults.

### Verified in this build

- Built standalone at `0.2.16.r4.g58ee322`: `strata --version` prints `strata version: 0.2.16 (58ee32277)`; `ldd` on the engine shows **no libggml/libllama linkage**; the `CLEAR_CACHE` handler strings are present; `/usr/bin/strata`, `/usr/share/strata/{terminal,engine,tools}` install as designed.
- Package split verified: `replaces=('strata-engine-git-ggml-hip')`, provides/conflicts `strata-engine`/`strata-engine-git`; builds clean via `updpkgsums && makepkg -C --nocheck`, zero patch rejects (`strata-system-ggml.patch` deleted as no longer needed).

## Window: 2026-11-19 → 2026-11-24 (`v0.2.16+4` → `v0.2.21.1`)

| from (installed) | to (built, pending install) |
|---|---|
| v0.2.16+4 (`58ee32277`), engine 0.1.62 | **v0.2.21.1** (`2af30ccaa`), Control **0.1.68**, engines **0.1.67**, +770 commits (range, no-merges, across `v0.2.17`–`v0.2.21.1`) |

### Breaking / adopt now

- **`STRATA_DENSE_MMQ=1` is a dead no-op** since 0.2.16 and now emits a startup warning (`#6269`) — removed from `local-chat-strata.sh` and `strata-launcher.py`.
- **Persistent SSD conversation-spill tier (`--conversation-spill-persist`, `0f1738e61`, `#6833`)**: parked conversations evicted to NVMe now persist across engine restarts and reboots under `<spill-dir>/fp-<model-fingerprint>/`, self-managed by Strata's own LRU (`--conversation-spill-mib`). Superseded snapshots are dropped instead of spilled (`#6833`). Adopted as the sole disk-persistence mechanism (`LCHAT_STRATA_CONV_SPILL_PERSIST=true`), retiring the legacy Python NVMe janitor (`_run_prune()`).
- **`CLEAR_CACHE` upgraded to spill-then-clear** (`strata-clear-cache.patch`): evicts parked RAM conversations through `conversations.evict_oldest()` → `evict_sink` → `spill_writer->wait_idle()` → `spill_reclaim()` before trimming host heap. Paired with `LCHAT_STRATA_IDLE_UNLOAD=0` (weights stay warm in VRAM) and `LCHAT_STRATA_IDLE_CACHE_CLEAR=3600` (1 h idle RAM cache flush + S3 pre-suspend `SIGUSR1`).
- **Default API requests stay greedy under MTP (`#6536`)**: model-card sampling defaults no longer silently disable MTP drafting on clients that omit sampling parameters.

### Features worth wiring in

- **HIP & RDNA2–3**: Linux HIP disables kernel NUMA balancing on engine memory (`#4866`); `STRATA_POOL_DEP=1` (per-expert CPU pool dependency queue) is now default ON; `STRATA_GR_FUSED` fixed on HIP (`#6730`/`#6760`); RDNA3 Wave-2 WMMA/LDS decode + Unsloth WMMA/DP4A dispatch (`5ea521afe`, `7c3f971e1`); ROCm 10.2+ `hipblaslt_ext::getKernelNameFromAlgo` compat (`a34979fc9`).
- **Batched MTP & QSA stream batching (`0f1738e61`)**: `STRATA_BATCH_MTP_FUSED=1` (exposed as `LCHAT_STRATA_BATCH_MTP_FUSED`) for `parallel > 1` runs.
- **Serve / tool-calling / `omp` 19.1.1**: `/v1/models` now publishes `max_model_len`, `context_length`, `max_context_length`, `meta.n_ctx`, and output cap (`limit.output`, `meta.llamaswap.max_output_tokens`), plus `GET /v1/models/{model_id}`; tool-call & reasoning recovery fixes (`#4923`, `#5183`, `#5605`, `#5804`, `#5883`, `#6022`, `#6120`, `#4035`); crash-loop guard (`264b155dd`); per-key `api_keys` concurrency limits (`#5004`).
- **Shape engines (B1 package scope)**: `strata-q36`, `strata-inkling` (Inkling-2-Mini `.strata` v1.1 + Vision + 1..64 batching), `strata-hy4` (Hy4-Flash 220B-A12B `.strata`, system `zstd`), real CPU `strata-vision` fallback alongside `strata-vision-hip`, plus `strata-gguf`/`strata-dequant`/`strata-plan`.

### Verified in this build

- Built standalone at `0.2.21.1.r0.g2af30cc-1` for `gfx1030;gfx1100`: `strata --version` prints `strata version: 0.2.21.1 (2af30ccaa)`; `strata --expert-support 22,20,2560,640` prints `supported` (rc=0); `strata-hy4 --version` = `0.1.67`; `strata-inkling --version` = `0.1.67`; `strata-q36`, `strata-vision-hip` (859K), CPU `strata-vision` (496K), and CLI tools (`strata-gguf`, `strata-dequant`, `strata-plan`) all built and packaged.
- `ldd` across all GPU and vision binaries confirms **zero `libggml`/`libllama` linkage and zero missing libs**; `strings` confirms `--conversation-spill-persist`, `CLEARED %zu`, and the new `CLEAR_CACHE: flushed %zu parked conversation%s` handler; `namcap PKGBUILD` passed with 0 warnings/errors and `namcap *.pkg.tar.zst` passed with 0 errors; `.SRCINFO` regenerated.

## Window: 2026-11-25 → 2026-11-28 (`v0.2.21.1` → `v0.2.23`)

| from (installed) | to (built, pending install) |
|---|---|
| v0.2.21.1 (`2af30ccaa`), Control 0.1.68, engines 0.1.67 | **v0.2.23** (`4560d0379`), Control/strata-inkling **0.1.70**, Qwen engine **0.1.69**, +271 commits (range, no-merges, across `v0.2.22`–`v0.2.23`) |

### Breaking / adopt now

- **Greedy-under-MTP is scoped to Qwen3.6 only (`#7070`)**: Flash-Next and Gyro take the model card's sampling when a client omits sampling parameters — narrows the `#6536` default. No effect on our serve path: `local-chat-strata.sh` pins `temperature/top_p/top_k` in the generated config; only raw clients omitting sampling change behavior.
- **4-row dot kernels are the CPU-expert default from 2 tokens per expert call (`#7075`)** — was the opt-in `STRATA_DOT_X4=1`, which we kept OFF on this host (DRAM-bound regression, `#6552`). This is the one production-path change in the window: the engine default now applies to our decode. Benchmark Oracle A after install; if it regresses, pin `export STRATA_DOT_X4=0` in `local-chat-strata.sh`'s kernel-flags block + env template.
- **Inkling sampling defaults**: an unnamed request gets the model-card sampling (temperature 1.0), not engine-greedy (`#7092`); a client's thinking budget is capped at its level's default, and coding clients' DEFAULT `budget_tokens: 31999` on `/v1/messages` thinks at most 8192 (`#7133`). Inkling-only; no Flash-Next effect.
- **Conversation cache RAM gate can grow with host RAM** through the engine's own option (`#7044`) — inert for us: `LCHAT_STRATA_CONV_CACHE_MIB=16384` is pinned explicitly, and spill-then-clear `CLEAR_CACHE` + `LCHAT_STRATA_IDLE_CACHE_CLEAR=3600` stay the reclaim path.
- **Layer-split lend reservation stays whole by default**; taking half on a fast drive claims ~9% decode back as opt-in (`STRATA_SPLIT_LEND_RESERVE`, `#7089`) — Round 7 benchmark candidate for our RAM/VRAM expert split, not adopted by default.
- **.strata v1.1 gains a 16 KiB-aligned layout variant** (SQ-20 re-adjusted); the C++ artifact reader and Python tool readers take both layouts, existing 4 KiB files read unchanged (`382dd7d55`, `55cff4c93`).

### Adopt on host (`.sh` + mypai parts)

- `local-chat-strata.sh`: **no required change in this window.** Verified against current defaults: no `STRATA_DENSE_MMQ` (removed at 0.2.21.1), sampling pinned, conv-cache mib explicit, DFlash2 auto-discovery path (`<model-dir>/dflash2/*.pack`) untouched by the new Inkling-only sidecar rule, S3 hook's `SIGUSR1` contract unchanged. The conditional `STRATA_DOT_X4=0` pin was **measured and rejected** (2026-11-28 battery, `docs/research/strata-tuning.md` §10.6): DOT_X4 ON 75.65 vs OFF 76.1 median (+0.6%, inside noise), lend-reserve 50 −3.7%, parallel=2 −3–5% → **zero env pins adopted; straight upgrade**.
- `strata-launcher.py`: legacy `/slots` save-on-SIGUSR1 / restore-on-SIGUSR2 path removed (dead at empty `slot_save_path`; SIGUSR2 kept as explicit no-op so the sleep hook's resume signal cannot terminate the service); `CLEAR_CACHE`/spill flow and keep-alive behavior improve upstream (`#7132`).
- Docs updated with this window: `docs/inference/chat-strata.md` stale items fixed — `STRATA_DENSE_MMQ=1` and `STRATA_ROUTE_TAIL_SKIP=7` flag lines removed (not set in the `.sh`; dead since 0.2.16), `HSA_USERPTR_FOR_PAGED_MEM` contradiction resolved (=1, as in the `.sh`), legacy Tier-3 `--disk-spill`/slot-save/janitor narrative replaced by the persistent `--conversation-spill-persist` tier, pre-suspend flow documented as spill-then-clear via `SIGUSR1`, host RAM figures aligned to 117.76 GiB visible / DDR4-2666, PLE described as mlocked (`--ple-io ram`).
- Not adopted: R9700 (gfx1201) default set, sm_120/RTX-50 tables, Metal/SYCL paths — no such cards here.

### Features worth wiring in

- **Inkling DFlash 2 on our cards**: drafter port for HIP RDNA2/RDNA3 wave32 (`60aedcda9`), loaded residency-first (never at the cost of moving experts off the card; `--draft on` forces it); reads the shipped pre-quantized mix sidecar `strata-dflash2-q1` (pinned HF copy `strata-engine/Inkling-2-Mini-DFlash2`, 551 MB, Apache statement of changes — MIT unchanged). The model file's embedded DSpark is no longer used on any backend; GPU backends are DFlash 2 only. Flash-Next MTP setup unaffected (Session 6's keep-MTP conclusion stands).
- **RDNA2 (gfx1030) inkling prefill**: the 64×64 tiled fdot2 dense GEMM is default ON, bit-identical, +22% prefill (`STRATA_HIP_RDNA2_GEMM=0` rolls back); tiled grouped-MoE prefill kernels are opt-in `STRATA_HIP_RDNA2_MOE=1` (+3%, KL 0.0006). K/V stays FP16 on ≤12 GB cards (FP8 only when the post-load check says FP16 does not fit; `STRATA_HIP_KV_FP8_SMALL=1` restores the old default).
- **Native GGUF expert decode for IQ2_XXS/IQ2_XS/IQ2_S/IQ3_S/IQ1_S/Q2_0 on RDNA2+RDNA3** (`e1ff7b5f9`); compact trunk + 256-token prefill chunk for GSQ-RCO GGUF files on ≤13 GB cards.
- **`--turbo` / `--turbo-max` tail-skip presets** (`STRATA_INK_TAIL_SKIP`) with a Terminal-only row; `--tail-kl` chunked prompt prefill before the first scored row.
- **Custom builds**: your own `.gguf`/`.strata` files of a supported family run in place under their own name (Control import; TUI lists, imports, removes).
- **Serve / tool-calling fixes**: with `--parallel 2` a request that continues nothing no longer wipes a long chat, slot-0 preference holds for DFlash 2 (`#7226`); a tool result keeps the name of the call it answers (`#7051`); `/v1/responses` sends keep-alive while a custom tool call (Codex `apply_patch`) streams (`#7132`); the engine READY wait moves while the engine shows progress, so slow disks are not cut at 15 min (`#7060`); Inkling pictures on the CPU reader scale to 0.8 MP and are exempt from the silence watchdog (`#7043`); `strata launch` no longer freezes on a key press during hardware re-read (`#7183`); an engine crash is no longer blamed on RAM (`#7245`).

### Verified in this build

- Built standalone at `0.2.23.r0.g4560d03-1` for `gfx1030;gfx1100`: `strata --version` prints `strata version: 0.2.23 (4560d0379)` (the re-anchored version patch stamps tag + commit); `strata-inkling --version` = `0.1.70`; `strata-hy4 --version` = `0.1.67` (upstream did not bump the hy4 package this window); `strata-q36`, GPU `strata-vision-hip`, CPU `strata-vision`, and CLI tools all built; `BUILD.json` records archs `gfx1030+gfx1100` with both vision readers.
- `ldd` across engine, shape, and vision binaries: **zero `libggml`/`libllama` linkage**; `strings` confirms the spill-then-clear `CLEAR_CACHE` handler and `--conversation-spill-persist`. The `$srcdir` strings makepkg reports in `strata`/`strata-q36`/`strata-hy4` are `.hip.h` source paths embedded by HIP offline compilation, not build leakage.
- Patches: `strata-version-commit.patch` re-anchored at v0.2.23 (upstream inserted a `cmake/strata_symbols.cmake` include into the old hunk context of `engine/CMakeLists.txt`) — regenerated against the new tree, zero-offset clean apply; `strata-clear-cache.patch` applies unchanged. Build via `updpkgsums && makepkg -C --nocheck`, no patch rejects.
- `namcap PKGBUILD`: clean (rc=0). Package scan: same 16 optional-tooling python-dep errors as the accepted 0.2.21.1 baseline (`strata-gguf-py` converters, TUI monitor, test trees under `/usr/share/strata`) — no new classes; RELRO warnings are the known `!buildflags` stance. `.SRCINFO` regenerated.

