# Dagu — system-facing status summary & upgrade log

What each Dagu upgrade brings to **our system** (the mypai workflow plane: `mypai-dagu` coordinator `:50055` + Web UI
and MCP server `:22080/dagu`, `mypai-dagu-local` & `mypai-dagu-cron` workers, 7-queue `worker_selector` topology,
`workflow-mcp`, 18+ production DAGs under `workflows/dagu/dags/`, and the Principal Work Board pipeline).
Privacy-neutral by design: no hostnames, users, or home paths. Entries are append-only at the top, one per upgrade:
version range, commit range, curated upstream changes with breaking ones first, workload opportunities, and
package-side notes.

Raw per-release commit logs and watched-path diffs are auto-generated in [`dagu-status.md`](./dagu-status.md). Package
definition lives in [`../dagu/PKGBUILD`](../dagu/PKGBUILD).

---

## Maintenance: updating to a new upstream release

Run from `submodules/aur-packages/` (steps 1–2) and `submodules/aur-packages/dagu/` (steps 3–4):

1. **Refresh upstream & regenerate raw status dump:**
   ```bash
   python scripts/update-dagu-status.py --days 14 --write
   ```
   This maintains a lightweight blobless bare cache of `dagu-org/dagu` in top-level `scratch/dagu.git`, auto-detects
   the installed `dagu` version (`pacman -Q dagu` → `dagu version` → `dagu/PKGBUILD`, overridable via `--since <ref>`),
   computes commit deltas across SemVer release tags and `main`, summarizes diffs on watched schema/coordinator/MCP/UI
   paths, and writes `research/dagu-status.md`.
2. **Draft / finalize the top entry in this file (`research/dagu-status-summary.md`):**
   - Review `research/dagu-status.md` (especially **Installed vs. Upstream Status**, **System & Build Touchpoints**,
     **Unreleased on `main`**, and newly tagged releases).
   - Maintain an **Upcoming (preview)** entry at the top before upgrading; once built/installed and live-verified,
     convert it into a dated finalized entry (version range, breaking changes first, workload/agent/MCP opportunities,
     and package-side notes). Keep it privacy-neutral: no hostnames, users, or home paths.
3. **Package update (from `dagu/`, if building locally instead of AUR):**
   - Update `pkgver` (and reset `pkgrel=1`) in `dagu/PKGBUILD`, run `updpkgsums`, and regenerate `.SRCINFO`
     (`makepkg --printsrcinfo > .SRCINFO`).
   - Check `go.mod` Go version and `ui/package.json` Tailwind/pnpm changes before building; note `PKGBUILD` keeps the
     temporary `.git` boundary during `pnpm build` so Tailwind v4's Oxide scanner does not walk up into a parent
     repo's `.gitignore` and skip `ui/src/`.
4. **Build & verification:**
   - Clean build with `makepkg -C`, verify `namcap PKGBUILD` and `namcap dagu-*.pkg.tar.zst`, verify `dagu version`
     and Tailwind CSS in embedded UI assets, then restart Dagu units (`mypai-dagu`, `mypai-dagu-local`,
     `mypai-dagu-cron`) via Principal Gateway and confirm `:22080/dagu/mcp` + worker registration.

---

## Upcoming (preview) — v2.31.1 → main (`d4605d46d9`, +57 unreleased commits)

Upstream `main` window `v2.31.1..d4605d46d9` (2026-12-20 – 2026-12-21, **+57 non-merge commits** ahead of installed
`dagu 2.31.1-1`). Curated for this system; raw commits and watched-path diffs live in
[`dagu-status.md`](./dagu-status.md).

### Breaking / architecture — watch before next release (`v2.32.0`)

- **Projects renamed to `namespaces` across config, CLI, state, distributed runs, API, UI, and specs (`#5349`,
  `#5351`, `#5352`, `#5356`, `#5358`, `#5362`, `#5378`, `#5388`):** Major cross-cutting rename replacing `project`
  contracts with `namespace` (plus `state` step key `namespace` renamed to `store`, `#5348`).
  **Audit (2026-12-21, Phase 11 Track 1 — CLEAN):** Audited `workflows/dagu/{config.yaml,base.yaml,dags/*.yaml}`,
  `src/mypai/mcp/workflow.py`, `src/mypai/gateway/{workflow.py,dagu_proxy.py}`, and `bin/workflow-*`: zero
  `project`/`projects`, `/api/v2/projects`, or `state.namespace` (`#5348`) references exist; guarded in
  `tests/unit/test_dagu_gateway.py`.
- **Stricter spec validation (`#5341`, `#5346`):** Rejects `fail_on.output` on `dag.run` steps with nodes (`#5341`)
  and preserves string type of plain stdout captures (`#5346`).

### New workload & agent-orchestration possibilities

- **Interactive chat steps for `agent.run` and `harness.run` + `dagu chat` CLI & UI panel (`#5343`, `#5344`,
  `#5345`):** Completes RFC 040 so DAG steps using `agent.run` or `harness.run` (including `omp`) can hold
  multi-turn conversations via the Web UI chat panel or `dagu chat` CLI, with transcript masking (`8ce2f5330`).
- **MCP Git Sync (`dagu_sync`, `#5319`):** Exposes git-sync publish operations directly over `:22080/dagu/mcp`.
- **Reliability & operations:** Keeps launched runs tracked until exit handling finishes (`#5387`), resumes waiting
  child runs even after a parent DAG is disabled (`#5315`), marks missed backfill slots in the DAG list (`#5313`,
  `#5361`), isolates browser `foreach` artifacts by full item path (`#5373`), masks URL secrets in write-gate events
  (`#5329`), and adds fullscreen YAML editor toggle (`#5367`) + non-JSON SSE error handling (`#5350`).

---

## 2026-12-21 — v2.29.2 → v2.31.1 (+246 commits)

Upstream window `v2.29.2..v2.31.1` (`c610b0cf33..e9611b9377`, 2026-12-15 – 2026-12-20): covers **v2.29.3** (+16),
**v2.29.4** (+31), **v2.30.0** (+37), **v2.30.1** (+3), **v2.31.0** (+147), and **v2.31.1** (+12). Installed on host
as `dagu 2.31.1-1`; raw commit logs live in [`dagu-status.md`](./dagu-status.md).

### Breaking / architecture — audit on our side

- **`disabled: true` strictly blocks all new runs (`v2.31.0`, `#5191`):** Every trigger path (manual, API, MCP,
  child) now refuses new runs on DAGs declaring `disabled: true`.
- **Spec & harness tightening (`v2.29.3` – `v2.31.0`):** Rejects non-UTF-8 parameter values (`#5102`), rejects
  DAG-level `harness.session_config` (`#5156`), keeps run launch values isolated from step environments (`#5106`),
  refuses run secrets leaking into agent CLI files (`82ebcfe59`), and strips host `CLAUDE_CODE_*` / `GITHUB_COPILOT_*`
  / Claude effort / Goose thinking vars in agent adapters (`v2.29.4`).
- **Refusal & streaming error detection (`v2.31.0`):** LLM steps now return errors on Anthropic refusal `stop_reason`
  (`#5173`), OpenAI/OpenRouter/Local refusal fields (`#5163`, `#5176`), Gemini `promptFeedback.blockReason` (`#5175`),
  and premature streaming EOF (`ErrStreamClosed`, `#5159`).

### New workload & agent-orchestration possibilities

- **First-class Oh-My-Pi (`omp`) support in `harness.run` & `agent.run` (`v2.30.0`, `#5127`; `v2.29.4`, `#5098`):**
  Dagu now natively supports `omp` as an agent CLI harness (alongside `with.args` CLI pass-through in `v2.31.0`
  `#5259`, skills directory injection from `v2.29.2` `#5101`, and unified CLI definitions `#5098`). Worth evaluating
  for future DAGs vs. shell wrappers (`omp-call` / `llm-call`), while keeping `mypai` worker/secret isolation rules
  in mind.
- **Richer `:22080/dagu/mcp` server (`v2.29.3`, `v2.31.0`, `v2.31.1`):**
  - `dagu_watch` (`#5153`): wait for run and DAG changes over MCP instead of polling.
  - Nested step retry preview & targeting over MCP (`#5149`).
  - Read/update skills over MCP (`#5103`) and upgrade Dagu over MCP (`#5314`).
- **Failure diagnosis, `fail_on` & lifecycle handlers (`v2.31.0`, `v2.31.1`):**
  - `fail_on` (`#5285`, canvas/inspector UI `#5335`): fail a step even when its command exits `0` (e.g., matching
    output/conditions without extra wrapper scripts).
  - `DAG_FAILED_STEPS` env var passed to lifecycle handlers (`#5192`) and run-tree failure diagnosis (`#5150`) —
    directly useful for our `base.yaml` failure notifications to Principal Gateway.
  - Step retry output isolation (`#5235`): captured stdout/stderr no longer leaks across retry attempts.
- **Chat steps & conversation store groundwork (RFC 040, `v2.31.1`):** Adds conversation store (`#5321`),
  `chat.completion` chat steps (`#5322`), and Claude/Codex conversation adapters (`#5323`).
- **ACP, A2A & telemetry (`v2.30.0`, `v2.31.0`):** Local ACP agents support `mcp_servers` (`#5162`), session
  continuation (`#5148`), clean post-run session close (`#5160`), and opt-in filtered A2A progress streaming
  (`#5161`); per-step model usage reporting (`#5263`) and agent CLI token accounting (`#5232`, `#5256`).
- **Testing & runtime reliability (`v2.30.0`, `v2.31.0`):** `dagu test` can mock steps inside real child DAGs
  (`#5112`) and reports DAG test coverage gaps (`#5118`); SSE streams auto-recover on tab resume and server restart
  (`#5311`); `fsync` on initial status files (`#5172`); worker log cleanup skips creating empty dirs on enqueue
  (`#5174`); cgroup working-set memory clamping fix (`#5205`); SSH/git `ssh-agent` support (`#5113`, `#5119`);
  JSON output preserves `<`, `>`, `&` unescaped (`#5251`–`#5257`).

### Package-side & Stage 6 adoption notes

- Host upgraded and live-verified on **`dagu 2.31.1-1`** (matching AUR `dagu 2.31.1-1`; `mypai-dagu`, `mypai-dagu-local`,
  and `mypai-dagu-cron` healthy post-reboot).
- **Phase 11 Track 1 Stage 6 adoptions (2026-12-21):**
  - Kept `bin/omp-call` / `bin/llm-call` as the sole canonical agent runners (did not introduce a competing Dagu
    `harness.run` path).
  - Wired `DAG_FAILED_STEPS` (`#5192`) into canonical `handler_on.failure` in `workflows/dagu/base.yaml` (giving
    `multimodal-ingest.yaml` and future DAGs default failure alerting) and into all 18 explicit DAG failure handlers
    (10 scheduled DAGs + 8 Work Board stage DAGs).
  - Adopted `fail_on.output` (`#5285`) on `assay-evals.yaml` (`'"no_latest":true'`) to catch missing suite results on
    exit `0` while keeping the other 18 DAGs on strict `set -euo pipefail` non-zero exit codes.
  - Adopted `dagu_watch` (`#5153`) in `src/mypai/mcp/workflow.py` (`TOOL_EXAMPLES` + `330 s` read timeout accommodating
    max `waitTimeoutSeconds: 300`) and `docs/mcp-servers.md`.
- Note: local `submodules/aur-packages/dagu/PKGBUILD` is still at `2.29.2-1`; sync it to `2.31.1` (or keep tracking
  AUR `dagu`) on the next local packaging pass.
