# oh-my-pi — system-facing status summary & upgrade log

What each harness upgrade brings to **our system** (the mypai omp sandbox: the LifeOS hooks bridge, the local
llama.cpp router, the Pulse voice pipeline, multi-session agent mesh). Privacy-neutral by design: no hostnames,
users, or home paths. Other mypai infrastructure may consume and extend this file; entries are append-only at the
top, one per upgrade: version range, commit range, curated upstream changes with breaking ones first.

Raw per-release upstream changelogs and exact commit deltas are auto-generated in
[`oh-my-pi-status.md`](./oh-my-pi-status.md). Package modifications vs. upstream live in
[`../oh-my-pi-git/README.md`](../oh-my-pi-git/README.md).

---

## Maintenance: updating to a new upstream HEAD

Run from `submodules/aur-packages/` (steps 1–2) and `submodules/aur-packages/oh-my-pi-git/` (steps 3–4):

1. **Refresh upstream & regenerate raw status dump:**
   ```bash
   python scripts/update-oh-my-pi-status.py --days 7 --write
   ```
   This fetches `origin` into the makepkg bare mirror (`oh-my-pi-git/oh-my-pi/`) without touching `src/`,
   auto-detects the installed `oh-my-pi-git` commit (`pacman -Q oh-my-pi-git` → `src/oh-my-pi` → `PKGBUILD`,
   overridable via `--since <ref>`), computes the exact commit delta (including partial-tag commits), extracts
   `## [Unreleased]` on `main`, and writes `research/oh-my-pi-status.md`.
2. **Draft / finalize the top entry in this file (`research/oh-my-pi-status-summary.md`):**
   - Review `research/oh-my-pi-status.md` (especially **Installed vs. Upstream Status**, any partial-tag commit list,
     **Unreleased on `main`**, and newly tagged releases).
   - Filter out entries already landed in the installed snapshot or duplicated across upstream changelog
     consolidations.
   - Maintain an **Upcoming (preview)** entry at the top before upgrading; once built and installed, convert it
     into a dated finalized entry (version range, commit range, breaking changes first, system-facing notes, and
     package-side changes). Keep it privacy-neutral: no hostnames, users, or home paths.
3. **Patch regeneration (from `oh-my-pi-git/`):** do not hand-fix offsets. On a clean checkout of HEAD (scratch
   worktree: `git -C oh-my-pi worktree add ../../scratch/omp-head-wt main`), create a snapshot chain on a temp
   branch: for each patch in `PKGBUILD` `prepare()` order → `patch -p1`, `git add -A`, `git commit`; the
   regenerated patch is `git diff <prev-sha> <new-sha>` — capture each snapshot's SHA with `git rev-parse HEAD`
   immediately after committing; a literal `HEAD` variable self-compares and yields empty diffs (which then look
   like "patch merged upstream" — verify against clean HEAD via `git show <head>:<file>` before concluding any
   patch is no longer needed). Check each patch's output for "Reversed (or previously applied)". Verify applying
   all regenerated patches onto clean HEAD yields a tree identical to the chain tip (`git write-tree` == chain-tip
   tree). Replace the old files, run `updpkgsums`, and regenerate `.SRCINFO` (`makepkg --printsrcinfo > .SRCINFO`).
4. **Build hygiene (from `oh-my-pi-git/`):** a full build needs a pristine checkout (`rm -rf src/oh-my-pi pkg`).
   makepkg reuses a VCS working copy and its reset does not remove untracked files; worse, when the computed
   `pkgver` is unchanged it skips the update entirely — then `prepare()` re-applies onto an already-patched tree
   ("Assume -R? / already exists"). A probe build (`makepkg --nobuild`) leaves this residue. To keep Bazel's
   incremental caches (full rebuild ~40 min; warm resume minutes), reset the reused checkout surgically instead:
   `git -C src/oh-my-pi checkout -- <each patched file>` and delete files the patches create
   (`bazel/patches/opusic-sys-dynamic.patch`); never run `git clean -fd` there — it holds Bazel output dirs.

---

## 2026-12-21 — 19.6.1.r137.g53f784a → 19.8.6.r103.gaa4def4 (+1,205 commits)

Upstream window `53f784a..aa4def4`: spans the remaining **60 commits** (55 first-parent) of **v19.7.0**
(2026-12-15; ~70% already landed in `53f784a` and covered in the 2026-12-15 entry), **v19.7.1** (2026-12-17)
through **v19.8.6** (2026-12-20, +1,102 commits ahead of installed), and **103 unreleased commits** on `main`
(`v19.8.6..aa4def4`; +17 bug/CI commits past `b74e692`, including `#23624`, `#23748`, `#23754`). Curated for this
system; raw upstream notes live in [`oh-my-pi-status.md`](./oh-my-pi-status.md).

### Breaking / architecture — needs action or audit on our side

- **Subagent thinking effort capped at parent level by default (`v19.8.5`, `Unreleased on main`, `#23614`):**
  `v19.8.5` capped subagents at the spawning parent's resolved thinking level (across `auto`, `:level`, agent
  definitions, and `effort` hints); `Unreleased on main` adds `task.capEffortAtParent` (default **on**) to opt
  back out.
  **Action (done in repo):** Added `task.capEffortAtParent: false` in `omp/agent/config.yml` and
  `omp/agent/lifeos-config.yml` so `:medium` parents do not silently downgrade `:xhigh` specialists (`reviewer`,
  `debugger`, `security-reviewer`) to `medium`; deploy via Principal Gateway after installing the package.
- **Stdio MCP servers shared across concurrent sessions by default (`Unreleased on main`) & tool namespacing
  (`v19.8.2`):** Stdio MCP servers are now shared across concurrent `omp` sessions by default (matching
  `mcp.shared: true` / `mcp.idleStopMinutes: 15` already set in `omp/agent/config.yml`), and servers above
  `mcp.namespaceThreshold` (12 tools by default) collapse into one `mcp-<server>` Bash command and `eval`
  namespace (`v19.8.2`).
  **Audit & fix (done in Phase 11 Track 1):** Verified in `packages/coding-agent/src/mcp/host/contract.ts`
  (`mcpIdentity`) that shared stdio units hash `["stdio", command, args, cwd, config.env, CREDENTIAL_ENV-filtered spawnEnv]`
  and that `PEERS_ROLE`, `MYPAI_CALLER_*`, and `MYPAI_SESSION_*` do **not** match `CREDENTIAL_ENV`. Without explicit
  `env` keys in `omp/agent/mcp.json`, concurrent `omp`/`lifeos` sessions in the same `cwd` (`~/agent-private/lifeos`)
  would share one `peers-mcp` or `principal-mcp` process (causing cross-session role escalation/downgrade and
  attribution bleed). Added explicit `${VAR:-...}` `env` keying on `peers` (`PEERS_ROLE`, `MYPAI_CALLER_*`,
  `MYPAI_SESSION_ID`) and `principal` (`MYPAI_CALLER_*`, `MYPAI_SESSION_*`) in `omp/agent/mcp.json` (expanded via
  `expandEnvVarsDeep` in `discovery/builtin.ts`), isolating per-role/per-session units while keeping stateless
  `local-tools` and `workflow` shared. All four servers remain <=12 tools (`local-tools`: 6, `peers`: 9,
  `principal`: 6, `workflow`: 4 with `dagu_watch`).
- **`AgentState.model` nullable & `modelRoleStorage: session` (`Unreleased on main`, `#23675`):**
  `AgentState.model` is now `Model | undefined`, `Agent.setModel` accepts `undefined`, and `Agent.requireModel()`
  throws `"No model configured"` if unset. New `modelRoleStorage: session` scopes `/models` role edits and preset
  switches to the current session without mutating config.
  **Action (done in Phase 11 Track 1):** Confirmed `src/omp-extensions/{OmpHooksBridge,PrincipalIoExtension,LoopGuard,EphemeralStatus}.ts`
  do not read `AgentState.model` or call `setModel`. Adopted **`modelRoleStorage: session`** in `omp/agent/config.yml`
  so ad-hoc `/models` role edits and preset switches never mutate derived `~/.omp/agent/config.yml` (enforcing repo
  SSOT). Evaluated `model-instructions/` (`#23546`) and **skipped** for now: all active roles run on local
  `qwen3.8-flash-next` / `nanbeige4.3-3b` with role-scoped prompts (`APPEND_SYSTEM.md`, `LIFEOS_OMP_APPEND_SYSTEM.md`,
  `prompts/*.md`), so adding a separate model-glob prompt directory would create an unused second prompt surface.
- **Extension, RPC & subpath API breaks (`v19.7.0` – `v19.8.3`):**
  - **`RpcClient.handoff` signature (`v19.8.3`, `#23369`):** TS `RpcClient.handoff` now takes
    `{ customInstructions?, local? }`, and the Python `omp-rpc` SDK's `handoff` accepts keyword arguments only.
    (`src/mypai/rpc/process.py` does not currently call `handoff`; check any external callers.)
  - **RPC `extension_ui_request` & `get_state` (`v19.7.1`, `v19.8.3`):** Tool approval requests now carry
    `toolCallId`, `parentToolCallId` (`#22870`), and `planFilePath` — updated `src/mypai/gateway/chat_forms.py`
    (`_handle_approval_select_ui_request`) with unit tests to propagate `tool_call_id`, `parent_tool_call_id`, and
    `plan_file_path` into gateway approval metadata (and `Plan:` line in summary);
    `get_state` adds `advisorEnabled`, `advisors`, `dictationAvailable`, `extendedContextEnabled`,
    `computerActive`, `planModeEnabled`, and `fastModeSupported` (`#23206`, `#23372`, `#22892`, `#23176`,
    `#23207`).
  - **Subpath import moves:** `splitBtwInject` / `BtwInjectParts` moved from
    `@oh-my-pi/pi-coding-agent/session/btw-history-model` to `.../session/btw-inject` (`v19.7.1`, `#22962`);
    `flattenLine` moved from `@oh-my-pi/pi-tui/text/sanitize` to `@oh-my-pi/pi-utils` / `@oh-my-pi/pi-utils/format`
    (`v19.8.3`, `#23299`). (Confirmed unused in `src/omp-extensions/`.)
  - **`/reload` replaces `/reload-plugins` and `/refresh` (`v19.7.1`):** `/reload-plugins` is removed (replaced by
    `/reload keep`), and `/refresh` is renamed to `/reload` (alias retained). (Confirmed zero occurrences in
    `omp/`, `src/`, `bin/`, `docs/`.)
  - **Natives voice API (`v19.7.0` post-`53f784a`, `#23002`):** `LiveWebRtcPeer` now captures its own mic (remove
    `pushAudio()`, `onLevels` passes `{ input, output }`); `AudioCapture.open(sampleRate, onAudio)` replaces the
    constructor with async `wait()`/`cancel()`. (No direct `@oh-my-pi/natives` voice bindings in `mypai`;
    Pulse/TTS/STT route via `:21080`.)
- **Removed/renamed settings, compat flags & providers (`v19.8.0` – `v19.8.3`):**
  - `providers.stencilDeltaTunnel` (`v19.8.0`) renamed to `providers.deltaTunnel` (`v19.8.3`);
    `DEFAULT_SPOTLIGHT_URL` removed (`v19.8.0`).
  - `stripDeepseekSpecialTokens` compat flag and `strip-deepseek-special-tokens` catalog axis removed (`v19.8.2`,
    now automatic on all hosts).
  - `factory-droid` provider (`factory-droid-agent`, `/login factory-droid`), `resolveModelPolicy(...).request`
    (`on-upstream`, `effort-beta`, `extended-cache-ttl-beta`, `between-tools-effort`),
    `alwaysRefetchDynamicModels`, `geminiNativeContent`, `disableServerSideFallback`, `omitClaudeCodeAppHeaders`,
    `omitStainlessTimeoutHeader`, and `shouldStripThinkingHistory` removed (`v19.8.3`, `#23382`).
  - `tools.textToolCalls` (default **on**, `v19.8.2`) controls text-formatted tool-call execution and
    `edit.recoverInlineEdits` fallback.

### Hooks-bridge, RPC, daemon & local-router notes

- **Local router (`llama.cpp` / OpenAI-compatible) & `models.yml`:**
  - OpenAI-compatible endpoints now pass the configured `maxTokens` from `models.yml` / `modelOverrides` without
    a silent 64,000-token cap (`v19.7.1`, `#23190`) — directly applies to `qwen3.8-flash-next`
    (`maxTokens: 65536` in `omp/agent/models.yml`).
  - `modelOverrides` keys support `*` wildcards (`v19.8.5`), and `models.yml` adds
    `compat.encryptedReasoningTrace` (`Unreleased on main`, `#23704`).
  - Local proxies now time out if upstream never responds, while local serving engines (`llama.cpp`) still wait
    indefinitely for the first event (`v19.8.3`, `#22092`).
  - Non-`tool_call` text-call execution (`tools.textToolCalls`) and `<think>` tag parsing no longer misfire on
    quoted file/web content (`v19.8.2`), and invalid tool schemas or omitted `Object.prototype`-named args
    (`toString`, `constructor`) no longer abort turns (`v19.8.1`, `#23293`).
  - Advisor reviews now honor configured thinking budgets and Kimi API format (`v19.8.3`, `#22842`), relevant to
    `WATCHDOG.yml` under `lifeos-config.yml`.
- **Hooks bridge, extensions & subagent mesh:**
  - **Linux file-locking & OOM priority (`v19.7.1`, `v19.8.3`):** Fixed a Linux issue where many concurrent `omp`
    processes slowed file locking system-wide and delayed startup by minutes (`v19.8.3`, `#23233`); Bash, Eval
    kernels, and DAP adapters now receive higher OOM-kill priority to protect the parent `omp` session
    (`v19.7.1`).
  - **Long-session & prompt-cache stability (`v19.7.1` – `Unreleased on main`):** Reduced memory after compaction
    (`#23077`), faster message saving and compaction lookups (`Unreleased`, `#22680`, `#23024`), side requests
    (`composer` predictions, `/btw`, handoff, auto-learn) preserving prompt cache in Persistent mode (`v19.7.1`,
    `#22767`), and evicted images staying evicted while the prefix cache is warm (`v19.8.6`).
  - **Subagents, `wait` & daemon:** `task` adds `wake: "all"` batching (`v19.7.1`, `#21446`); `-p --wait-async`
    no longer aborts an `eval` cell awaiting its own subagents (`v19.8.5`); daemon upgrades no longer stall on
    suspended/unresponsive `omp` processes (`v19.7.1`, `#23152`, `#22857`, `#22868`) and clean up
    replaced/completed services on reconnect (`v19.8.3`, `#22845`); loop guard catches repeated empty `wait` calls
    (`v19.8.3`, `#23194`); widget factories that throw warn instead of crashing the session (`v19.8.1`, `#23296`).
  - **ACP, RPC & Antigravity CLI:** ACP replay hides internal reminders (`v19.7.0` post-`53f784a`); ACP steering
    during background runs waits for the client prompt's run (`v19.8.3`, `#19316`); RPC `/plan on|off|<task>` +
    `btw` honoring `btw.inject` (`v19.8.3`, `#23176`, `#23067`); `antigravity-cli` gets 120 s steer timeout
    (`#23238`), immediate cleanup of side-request `agy` processes (`#22085`), overflow compaction on replay
    (`#23376`), and 14-day idle sweep (`providers.antigravity-cli.conversationSweep: false` disables, `v19.7.1`).
- **Voice (`/live`), TTS & STT:**
  - `/live` adds async turns while working, device pickers (`i`/`o`, `live.inputDevice`, `live.outputDevice`),
    AEC/NS/AGC (`live.echoCancellation`, `live.noiseSuppression`, `live.autoGain`), TSP `live-audio` viewer
    routing, and non-blocking mic open on macOS (`v19.7.0` post-`53f784a`, `#23002`), plus `live.provider`
    (`auto|codex|stencil`, `v19.8.2`), 10-min `live.idleStopMinutes` (`v19.8.5`, `#23409`), and `read` audio/video
    dedup cache fix (`v19.8.3`, `#22710`).

### Interactive / user-facing highlights

- **Reload & instruction scoping (`v19.7.1`, `Unreleased on main`):** `/reload` (replacing `/refresh`, `/reload
  keep` replacing `/reload-plugins`) reloads prompts, skills, task agents, commands, plugins, and TUI MCP servers
  (with `/reload tree` for descendant subagents); `~/.omp/agent/model-instructions/` and `.omp/model-instructions/`
  allow model-glob-scoped prompt sections without forking the full prompt (`Unreleased`, `#23546`).
- **Tern, TUI & composer (`v19.7.0` post-`53f784a` – `Unreleased on main`):** Editable pasted-text chips and
  clickable attachments (`v19.7.0`, `v19.7.1`), `paste.autoFileThreshold` (2,000 lines, `v19.8.4`), hibernated
  Tern chats keeping transcript visible while waking (`Unreleased`), live output for redirected/piped commands
  (`cmd > build.log`, `Unreleased`), over-composer prompts/sheets preserving focus (`v19.7.1`, `v19.8.1`),
  non-blocking `Ctrl+R` history search (`v19.7.1`), `display.requestStatusDelaySeconds` (default raised from 20 s
  to 60 s, `v19.8.5`), and `steeringTarget: aside` (`v19.8.2`). (Note: `/wrapped` was added in `v19.7.1` and
  removed in `v19.8.4`.)
- **Tools, browser & Linux desktop (`v19.7.0` post-`53f784a` – `Unreleased on main`):**
  - `read` renders PDF pages without external tools and supports `?q=` jq selectors on `git://show` / `skill://`
    (`v19.7.1`, `#23187`), keeps exact 64-bit SQLite integers (`v19.8.5`, `#23556`), and defaults local
    charset-less HTML tabs to UTF-8 (`Unreleased`).
  - `edit` handles `*** End Patch` in `@@:open`/custom grammar tools (`v19.7.0` post-`53f784a`), avoids trailing
    stray blank lines before `@@:` headers (`v19.8.4`), and no longer executes quoted edit blocks (`v19.8.2`,
    `v19.8.3`).
  - Browser relay no longer brings Chrome/Brave to the front on tab activation (`v19.8.1`, `#23227`), tracks
    agent-colored cursors (`tools.agentCursorStyle`, `Unreleased`, `#23503`), and rejects non-omp connections
    (`v19.8.3`).
  - Symlink-safe worktree restore/checkout (`v19.8.3`, `#19315`) and `git://` / `agent://` chip punctuation
    parsing fixes (`v19.7.1`).
  - **Note on upstream cloud services:** `stencil` (omp pass, WebSocket `deltaTunnel`, `STENCIL_CLOUD_URL`) and
    `subq` providers were added/expanded across `v19.8.0`–`v19.8.3`, while `spotlight.experiment.enabled` stays
    strictly opt-in (`v19.8.3`). `omp/agent/config.yml` keeps `spotlight.experiment.enabled: false`.

### Package-side changes & build verification (`19.8.6.r103.gaa4def4-1`, installed & live-verified)

- **Removed deleted `python/robomp/` (`7aad50fb382`):** Removed `python/robomp/web` build, `python/robomp` wheel
  build/install, `"python-robomp"` from `provides`/`conflicts`, and the 7 `robomp`-only `depends` (`python-fastapi`,
  `uvicorn`, `python-httpx`, `python-pydantic`, `python-pydantic-settings`, `python-dotenv`, `python-click`).
  Cleaned `depends=('glibc' 'opus' 'pcre2' 'python')`.
- **Kept pure-stdlib `python-omp-rpc`:** Retained `sdk/python/omp-rpc` wheel build (`omp_rpc-0.1.0-py3-none-any.whl`,
  73 KiB), system site-packages install, and `/usr/share/oh-my-pi/python/omp-rpc/` source+wheel staging for
  `$OMP_PYTHON_VENV`.
- **All 6 patches verified (`--fuzz=0`, zero offset on `aa4def4c570`):** `skip-native-embed-for-aur.patch`,
  `external-relay-extension-for-aur.patch`, `relative-json-asset-paths.patch`, and
  `transcription-forward-model-headers.patch` applied unchanged; regenerated `tree-sitter-no-strict-aliasing.patch`
  (+10-line offset in `MODULE.bazel`) and `use-system-opus-pcre2.patch` (+10-line offset in `MODULE.bazel` +
  added `"libm.so.6"` to `GLIBC_ADDON_NEEDED` in `scripts/bazel-natives.ts` for `exp2f@GLIBC_2.2.5`). Updated
  `oh-my-pi-git/README.md`, `updpkgsums`, and `.SRCINFO`.
- **Built & verified `oh-my-pi-git-19.8.6.r103.gaa4def4-1-x86_64.pkg.tar.zst` (161.9 MiB):** Warm-cache Bazel
  build; `omp --version` = `omp/19.8.6`; `ldd pi_natives.linux-x64.node` confirms dynamic links to
  `/usr/lib/libopus.so.0`, `/usr/lib/libpcre2-8.so.0`, `/usr/lib/libm.so.6` with zero missing libs;
  `browser-relay-extension.json.zst` (320 KiB) and `omp_rpc` wheel present; `namcap PKGBUILD` 0 errors/0 warnings;
  `namcap *.pkg.tar.zst` 0 errors (9 expected Bun `!strip`/PIE/RELRO warnings).

---

## 2026-12-15 — 19.4.3.r0.g95ebe3e → 19.6.1.r137.g53f784a (+2,983 commits)

Upstream window `95ebe3e..53f784a`: spans **v19.4.4**–**v19.4.6** (+719 commits), **v19.4.7**–**v19.4.8** (intermediate
releases prior to the 7-day raw dump), **v19.4.9** through **v19.6.1** (2026-12-08 – 2026-12-14), and **137 unreleased
commits** on `main` (`v19.6.1..53f784a`). Curated for this system; raw upstream notes for `v19.4.9`–`main` live in
[`oh-my-pi-status.md`](./oh-my-pi-status.md).

### Breaking / architecture — needs action or audit on our side

- **Bash `async` parameter, `bash.autoBackground.*` & `async.enabled` removed (`v19.4.10`):** `bash` no longer accepts
  `async` (`cmd &` backgrounds immediately, including `nohup`/`disown`; `notify` watches output without backgrounding;
  bash and eval share a 60 s foreground window). `async.enabled`, `bash.autoBackground.*`, `eval.autoBackground.*`, and
  `bash.reapBackground` are removed; interactive sessions stop unregistered shell children on exit even under `nohup`
  (use `setsid -f` for detached jobs; non-interactive sessions do not reap external children or expose `o2ctl services`).
  **Action:** remove `bash.autoBackground` / `eval.autoBackground` from `omp/agent/config.yml`, keep only
  `async.widgets: false` in `omp/agent/lifeos-config.yml`, and update `async: true` guidance in
  `LIFEOS_OMP_APPEND_SYSTEM.md`, `agents/orchestrator.md`, and `agents/task.md` to `cmd &`.
- **`out://` mid-turn reply channel & `out.enabled` removed (`v19.6.1`):** Agents now reply in their final message.
  **Action:** remove `out://` references from `omp/agent/config.yml` (`toolInterceptor` evalWrite rule),
  `LIFEOS_OMP_APPEND_SYSTEM.md`, and `agents/orchestrator.md`.
- **Stable prompt prefix replaces `provider.appendOnlyContext` & `AppendOnlyContextManager` (`Unreleased on main`):**
  Every session now keeps its system prompt and tool specs pinned across turns by default; `provider.appendOnlyContext`
  is dropped on load, `system-prompt-digest` entries become `committed-head`, and `AppendOnlyContextManager` /
  `InheritedToolDescriptions` are replaced by `Agent.commitWireTools()` / `WireTools`. Mid-conversation edits
  (settings, skills, MCP servers, `/reload-plugins`) notify the model and wait for the next cache cold-break/compaction
  or `/refresh` unless `context.applyToolChangesImmediately` is set.
- **Model presets decoupled from `modelRoles` (`v19.6.1`, `#22741`):** `/modelpreset switch` sets `modelPreset` rather
  than overwriting `modelRoles`, and sessions track their preset by name (`null` unsets a role; omitted roles fall back
  to `modelRoles`; `--config` takes precedence). Session-local overrides to preset roles or `defaultThinkingLevel` warn
  until `/modelpreset save` (fixes cross-session preset leakage). Audit `omp/agent/config.yml` and `lifeos-config.yml`
  `--config` layering.
- **Additive `disabledExtensions`, extension handler scoping & edit/read/subagent shifts (`v19.4.9` – `v19.6.1`):**
  - Project/`--config` `disabledExtensions` now appends to the global list (`disabledExtensions: []` clears; new
    `enabledExtensions` re-enables; SDK `cfgDisabledExtensions` is read-only — write `cfgDisabledExtensionList`,
    `v19.4.11`, `#22389`).
  - Extension widgets and `onTerminalInput` listeners are conversation-scoped and must re-register in `session_switch`
    on `/new`, `/resume`, `ctx.newSession`, or `ctx.switchSession` (`v19.4.10`, `#22277`).
  - Default edit mode is now `sloppy` (`@@:open path`, `@@:find`/`@@:rep`/`@@:repn`, `@@:before`/`@@:after`, unknown
    `@@:` headers rejected, `v19.5.0`, `Unreleased`); `encourageEdits` is removed (`v19.4.9`); `read`'s `rev` parameter
    is removed in favor of `git://show/<rev>:<path>` (`v19.6.0`); `@mcp:` / `mention.mcp` rename to `@int:` /
    `mention.integration` (`v19.5.0`); subagents now edit a shared working tree validated once per wave (`v19.6.1` —
    audit `agents/orchestrator.md`).
- **RPC, SDK, daemon & native API breaks (`v19.4.4` – `Unreleased on main`):**
  - **RPC stdout spool 128 MiB cap & 30 s shutdown deadline (`v19.4.4`, `#21437`):** Exceeding 128 MiB undelivered
    stdout or stalling >30 s on shutdown exits `1`; ensure `omp-rpc` / `peers-mcp` clients drain stdout to EOF.
  - **RPC OAuth & approval typing:** Masked RPC login prompts raise `OAuthError` (`kind: "configuration"`, `v19.4.4`,
    `#21556`); RPC `select` prompts for tool approvals include `approval: true` (`v19.5.1`, `#22046`, `#22406`) — audit
    `src/mypai/rpc/` alongside `tool_approval_requested`.
  - **Removed/replaced internals:** `getSessionOwnersDir()` removed (`v19.5.0`, daemon tracks live ownership);
    `DesktopCapabilities.displayCount` optional (`v19.4.5`, `#19618`); `DesktopSession.axQuery` replaced by `axFind`
    (`Unreleased`); `PipeStreamInfo.kind` replaces `file` (`v19.4.10`); `@oh-my-pi/pi-utils/xml` removed in favor of
    `Bun.XML.parse` (`v19.4.10`); `TempDir.create()` drops `@` prefix (`v19.4.9`); `StreamOptions.relocateDemotedReasoning`
    removed (`v19.5.0`).
  - **Provider retirements & signed updates:** Yolo-Auto (2026-12-18) and Inception (after 2026-12-28) retire; OpenCode
    Zen renames to OpenCode Console; Umans AI flat plans & retired OpenRouter/Ollama-Cloud models removed; `omp update`
    and automatic WebKit installs verify signed manifests (`v19.4.11`, `v19.5.0`, `#22419`, `#22420`, requiring `openssl`
    on Linux).

### Hooks-bridge, RPC, daemon & local-router notes

- **Extensions, hooks & subagent isolation (`v19.4.4` – `Unreleased on main`):**
  - `session.compacting` handlers merge cleanly (`context` arrays concatenate, `preserveData` shallow-merges, `prompt`
    takes last setter, `v19.4.4`, `#20004`, `#21546`); failed memory context resets no longer silence new sessions
    (`#21762`).
  - Extensions gain `ctx.startAsyncJob()` (`v19.4.9`, `#20785`), `ctx.startAgent()` with `agent://`/`history://`/Agent
    Hub/RPC `steer_subagent` & `cancel_subagent` integration (`#20818`), `ctx.ui.searchSelect` with RPC/ACP dialog
    fallback (`v19.6.1`), select option `icon`s (`Unreleased`), and external `credentials` sources (`v19.4.10`).
  - `ctx.sessionModes` is `undefined` inside advisors and `mode_changed` ignores `busy` on resume (`v19.4.10`);
    `onTurnEnd` receives `continuesTurn` (`v19.5.1`, `#22363`); `Agent.setOnModelCallDispatch()` fires post-gate
    (`Unreleased`).
  - Subagent controls: `skills` allowlist (`v19.4.4`, `#21665`), `mcp:` allowlist / `task.agentMcp` (`v19.4.9`, `#8599`),
    `task.agentCacheRetentionOverrides` (`v19.4.10`, `#22154`), `task.maxIdleAgents` (default 16, `v19.4.10`; woken
    subagents preserve hidden skills, `#22610`), and `task.pendingJobs` (`handoff` vs `block`, `v19.4.9`).
  - Bash & env hygiene: saved bash results strip expanded program arguments so secret-tool tokens stay out of
    session transcripts (`v19.6.0`, `#22555`); `eval` runs `o2ctl` and per-call `{ signal }` cancellations (`v19.5.1`,
    `#22369`, `Unreleased`); bash-launched Python hides OMP's internal hook module and honors `.venv/bin/python`
    (`v19.4.10`, `#22309`, `#22316`); pre-forked warm Python cuts bash `python` startup to ms (`PI_DISABLE_WARM_PYTHON=1`
    opts out, `v19.4.9`); hook/eval caches move to `$XDG_CACHE_HOME/omp/cache` (`#22145`).
- **RPC, ACP, Python `omp-rpc` SDK & `agent://` mesh (`v19.4.4` – `Unreleased on main`):**
  - `sdk/python/omp-rpc`: `RpcClient.send_ui_data()` accepts `bool` (`<booldeck>`, `v19.4.4`).
  - RPC / headless controls: `advisor_catchup_start`/`advisor_catchup_end` events (`v19.4.10`); `omp collab list --json`
    exposes `inputKind` (`approval`|`ask`|`dialog`, `#22028`); print/RPC/ACP/SDK runs skip background widget/title LLM
    calls unless `async.widgets: true` (`v19.4.9`, `#22063`); `omp -p --output-schema <json|path>` enforces strict JSON
    (`v19.5.1`, `#22397`); `-p --wait-async` awaits finite-timeout shell jobs (`#22422`); worker-thread subagents shut
    down cleanly in `-p` (`v19.6.0`, `#22629`).
  - ACP reliability: permission cards tied to tool calls (`#21473`), bounded cancel waits (`#21525`), `tool_call` edit
    line locations (`#22551`), live retry notifications (`#22172`), `plan` role restore (`#22112`, `#22426`), and
    on-disk rule/context reload per `session/new|load|fork` (`#22627`).
  - `agent://` & `history://` mesh: `agent://` reporting and wake-up fixes (`v19.4.6` `#21945`–`#21947`, `#21739`,
    `#21806`, `#22348`, `#22353`); chips require explicit `agent://`/`proc://` URIs (`Unreleased`); `history://` omits
    alien reasoning (`v19.4.9`), includes pre-compaction turns (`Unreleased`), adds `?detail=brief,user:full` overrides,
    and fixes `history://current` params (`#22441`); `@` completion deduplicates peers (`Unreleased`) and finds
    cross-project live sessions (`v19.4.10`); extension/SDK subagents persist in parent custom storage (`#22327`).
- **Daemon, `daemon.sock`, auth-broker & `agent.db` (`v19.4.4` – `Unreleased on main`):**
  - `spawnBreakaway` double-forks on Linux (`v19.6.0`, `#22618`), preventing process-tree supervisors from killing the
    shared `omp` daemon on single-session exit; `daemon.sock` `EACCES`/`EPERM` fails fast (`#21720`); named bash
    services inherit the requesting project's `.env` and honor `OMP_DAEMON_IDLE_GRACE_MS` (`#22264`); daemon `upgrade`
    distinguishes `no-exe`|`not-newer`|`busy` with backoff (`#21943`); `omp read proc://` reconnects to older daemons
    (`#22111`); `omp mv` coordinates live session moves (`v19.5.0`) and `omp gc --archive` skips active sessions
    (`#22121`).
  - `agent.db` & `auth-broker`: `SqliteAuthCredentialStore` releases SQLite write locks before keyring prompts
    (`#21953`), `CredentialPool.poll()` serializes reloads (`#22632`), vault key startup false warnings are fixed
    (`#22606`), concurrent sessions don't revoke brokered OAuth tokens (`v19.4.9`), `omp auth-broker` tracks client
    versions (`#19592`), `omp auth-gateway serve` resolves `@<role>` selectors (`v19.4.9`), forwards `models.yml` headers
    for judges (`v19.6.0`), and accepts 32 MiB compressed Spotlight payloads (`v19.4.10`).
- **Local router (`llama.cpp` / OpenAI-compatible), Mnemopi, Hindsight & MCP (`v19.4.4` – `Unreleased on main`):**
  - **Local `llama.cpp` / OpenAI-compatible router:** Thinking probes settle on plain requests on HTTP 500 (`#21656`) or
    template `reasoning_effort` collisions (`#21672`); `models.yml` honors flat `context_window` (`#21581`),
    `compat.extraBody` for image gen/edit (`#22140`), `compat.uncachedInstructions: false` (`#22716`),
    `compat.signingEndpoint: true` (`#21933`), and `fallbackImageCountBudget` (`#20477`). Chat Completions / Ollama
    deduplicate native vs inline thinking (`v19.6.0`) and fix Qwen-Coder tool-call XML/Hermes parsing (`#22359`);
    side requests forward parent `session-id` for sticky prompt-cache hits (`#22582`, `#22717`); `x-should-retry: false`
    jumps straight to fallbacks (`#22735`) and sessions return to primary after cooldown (`#22363`); local ONNX title
    model initialization fixed (`v19.4.11`).
  - **Mnemopi & Hindsight:** Qwen3/Harrier dense recall threshold lowered from `0.65` to `0.5` (overridable via
    `mnemopi.denseMinCosine` / `MNEMOPI_DENSE_MIN_COSINE`, `v19.5.1`, `#21805` — directly affects `qwen3-embedding` in
    `omp/agent/config.yml`); faster short-query recall embeddings (`#22355`); fixed turn-1 `omp -p`/RPC mnemopi recall
    (`#22729`) and `/skill:<name>` query extraction (`#22543`); 15 min `INFER_EMBED_INIT_TIMEOUT_MS` reaper (`#21552`);
    CUDA `onnxruntime-node` skipped (`#21740`). Hindsight adds `hindsight.conversationTags` (`#22282`) and crash-safe
    final-turn retry (`#22024`).
  - **MCP:** Fixed `properties` param schema crash (`#22536`), bash `cd` with path-named MCP args (`#22738`), mounted
    `--help` / `"x-omp-path": "cwd"` (`#22234`), live cross-session OAuth token pickup (`#22632`), refresh scopes
    (`#22631`), expired-credential warnings (`#22633`), SDK v2 probing (`#21673`), and Streamable HTTP notifications
    (`#21699`).

### Interactive / user-facing highlights

- **Session tree, rewind, fork & imports (`v19.4.5` – `v19.6.1`):** `/tree` Branches graph (`Alt+B`), `/resume` folded
  families (`Alt+E`), and Tern's side-by-side `/rewind` branch map with flat lane capping (`v19.4.5`, `v19.4.11`,
  `v19.5.0`); Esc before first output withdraws prompt to editor (`v19.5.1`); fast long-session `/fork` and resume
  (`v19.6.1`); instant `/switch` / `Alt+P` deferring compaction (`v19.6.0`); `/modelpreset clear` (`v19.6.1`);
  `--from-agy` / `/resume @agy` (`v19.4.11`, `#22386`) and `omp session import-claude` (`#22184`).
- **Compaction, git URIs & diagnostics (`v19.4.4` – `Unreleased on main`):** Idle compaction (`compaction.idleEnabled`,
  200K) and Claude `cacheKeepalive` default on (`v19.5.0`); `/handoff --local` offline briefs (`v19.5.0`); `/refresh`
  (`Unreleased`); `providers.anthropic.dumpRefusals` (`v19.5.0`); `git://status`, `git://log`, `git://show/<rev>:<path>`,
  and `git://` diff ranges (`v19.5.1`, `v19.6.0`); `/debug request`, `/debug <tool>`, 20 s stalled-request timelines
  (`v19.4.9`), `dev.perfSampling` / `/perf` (`v19.4.10`), `wait.watchdog` (`v19.6.1`), and `omp spot` /
  `omp render-system` (`v19.4.10`).
- **Tern, TUI, Kitty & rich Markdown (`v19.4.9` – `Unreleased on main`):** Callouts, details, tabs, columns, cards,
  timelines, stat tiles, trees, line-highlighted diffs, clickable `file:line` and commit chips (`v19.6.1`, `Unreleased`);
  auto-charts (heatmaps, scorecards, treemaps, scatter, Sankey, `v19.4.9`); Kitty/Ghostty `t=f` blob-file image
  transport (`PI_NO_KITTY_FILES=1`, `Unreleased`) and non-blocking resize/scrollback (`Unreleased`); live `/tan` tangent
  cards (`v19.5.0`), Work Tape per-program breakdown (`v19.4.9`), `display.usage.items` (`v19.6.0`),
  `display.stepSummaries` (`v19.4.11`), and `/precise` verification mode (`v19.6.0`, `v19.6.1`).
- **Linux, Wayland/X11, browser & input hygiene (`v19.4.4` – `Unreleased on main`):** Wayland screen-share stays open
  120 s on Hyprland/wlroots (`v19.4.5`, `#19615`); X11/Wayland `scroll` normalized to pixels (`Unreleased`), Linux
  Qt/disabled-control `press()`/`setValue()` fixes (`#22650`), X11 pointer/focus fixes (`#22379`, `#22651`), and scoped
  window capture/canvases/AX deltas (`Unreleased`); multi-session shared Chrome relay & Helium support (`v19.4.9`,
  `v19.4.10`); `read` auto-converting extensionless PDF/Office URLs (`Unreleased`), `glob` `!exclusion` globs
  (`Unreleased`), `usage.refreshInterval` (`#21208`), and reduced false-positive pasted secret warnings (`v19.4.6` –
  `Unreleased`).

### Package-side changes this iteration

- **Built `oh-my-pi-git-19.6.1.r137.g53f784a-1-x86_64.pkg.tar.zst` (159.0 MiB) at `53f784a5701`:** All 5 patches
  (`tree-sitter-no-strict-aliasing.patch`, `use-system-opus-pcre2.patch`, `skip-native-embed-for-aur.patch`,
  `external-relay-extension-for-aur.patch`, `relative-json-asset-paths.patch`) applied cleanly with unchanged
  checksums. Refreshed `.SRCINFO` to `19.6.1.r137.g53f784a`; `namcap` passed with 0 errors on both `PKGBUILD`
  and `.pkg.tar.zst`.

---

## 2026-12-04 — 19.4.1.r122.gb90846d → 19.4.3.r0.g95ebe3e (856 commits)

Upstream window `b90846d..95ebe3e`: covers the remaining **728 commits** of **v19.4.2** (2026-12-03; ~14% of
`v19.4.2` was already in `b90846d`) and **v19.4.3** (2026-12-04, +128 commits), with **0 unreleased commits** on
`main`. Curated for this system; raw upstream notes live in [`oh-my-pi-status.md`](./oh-my-pi-status.md).

> Note: Items from the first ~14% of `v19.4.2` that already landed in `b90846d` (initial Linux `seccomp`
> file-change tracking, XDG startup artifacts `#21388`, `mnemopi` `#21162`, revived subagent cache-warming fix
> `#21385`, duplicate tool-inventory fix `#21168`, tmux `extended-keys` paste fix `#21159`, named background job
> slugs, flat `/resume` sorting, grouped `/login` rows, `edit` >4 MB fast path) are omitted here.

### Breaking / architecture — needs action or audit on our side

- **Parallel tool execution within a single assistant message (`v19.4.2`, `f972b51`):** Independent tool calls in
  the same model reply now run concurrently. `AgentTool.concurrency` and `resolveToolConcurrency` are removed in
  favor of `AgentTool.effect` (`read` | `write` | `exec`) and `ctx.toolCall.earlierSettled(matches)` (replacing
  `earlierEffectsSettled`). Speculative execution is narrowed to tool stream sessions only. Audit custom
  extensions/hooks (`OmpHooksBridge`, `LoopGuard`) for any assumption of strictly sequential `tool_call` /
  `tool_result` ordering within a turn.
- **OpenAI-compatible `top_k` omitted by default (`v19.4.2`):** Requests no longer send `top_k` unless the route
  advertises it or `compat.samplingParameters` explicitly includes it. Check against the local `llama.cpp` router
  if `top_k` overrides are used.
- **`images.autoResize` replaced by `images.noAutoResize` (`v19.4.2`, `25fed53`):** Opt-out
  `images.noAutoResize: true` replaces `images.autoResize: false` with no automatic migration (not currently set in
  our profile `config.yml`).
- **CLI / RPC / internal API renames (`v19.4.2`, `v19.4.3`):**
  - RPC `switch_session` now accepts `sessionId` instead of `sessionPath` (`v19.4.2`).
  - `/slow` toggles bare (`on`/`off`); `/slow status` removed (`v19.4.2`).
  - Browser `select()` now returns `{value, label, index}` (or `null` / array for multi-select) instead of raw
    values (`v19.4.2`).
  - Async/API shifts: `resolveSnapcompactFont()` / `scanRenderability()` / `resolveShapeAndScan()` / `frames()`
    now return promises (`#21366`); `suppressTerminalStderr` family replaced by `guardTerminalOutput` (`v19.4.3`);
    `TtyWriter` removed (`v19.4.3`); `TerminalIdentity.glyphs` moved to `TerminalCapabilities.glyphs` (`v19.4.2`).

### Hooks-bridge, local router & agent-mesh notes

- **Local router & serving-engine detection (`v19.4.2`, `v19.4.3`):**
  - `models.yml` providers accept `type` for serving engines (`llama.cpp`, `vllm`, `sglang`, `lm-studio`, `ollama`,
    `tensorrt-llm`, `dynamo`, `lmdeploy`, `mlx-lm`, `mistral.rs`, `tabbyapi`, `koboldcpp`, `localai`, `xinference`)
    and gateways (`litellm`, `openrouter`), plus GET-only auto-detection (7-day cache) and thinking-on/off dialect
    probing (30-day cache in `models.db`) for unverified custom OpenAI-compatible endpoints. Providers named after
    an engine (like our `llama.cpp`) inherit its rules automatically.
  - `models.yml` `discovery:` and extension providers refetch every 2 hours instead of up to a day (`#21441`);
    stopped warning when default local model servers aren't running (`v19.4.3`).
  - Streamed tool-call arguments now publish live on `openai-completions` hosts (`#19960`); thinking-loop and
    repetition stops now cut and continue within the same request (preserving prompt cache) rather than failing
    (`v19.4.2`); Gemini 64-header planning runaways continue in-place (`loopGuard.toolCallReminder`).
  - `completion(model="@<role>")` resolves configured model roles with `retry.fallbackChains` (`#21497`);
    `prewalk.escalateTimeoutMs` (default 1000 ms) accommodates slower local judges (`#21432`).
- **Hooks-bridge, extensions & approvals (`v19.4.2`, `v19.4.3`):**
  - Extensions can answer tool approvals programmatically (`#21356`, first answer wins and closes the terminal
    dialog), hide/unhide skills (`ctx.hideSkill`/`unhideSkill`, `#21279`), and read Vim composer state (`#20861`).
  - ACP permission requests emit `tool_approval_requested` / `tool_approval_resolved` (`#18637`) and save approvals
    in session files (`v19.4.3`).
  - Failure to list leftover bash processes no longer skips `session_stop` hooks (`#21435`).
  - `tools.approvalKeys: strict` ignores Enter/arrows on approval prompts, accepting only click, `Ctrl+Enter`, or
    `Esc` (`#21419`).
- **Multi-session agent mesh, RPC & daemon hygiene (`v19.4.2`, `v19.4.3`):**
  - `agent://peers` includes cwd, session file/ID, last activity, and `agent://peers?json` (`#21567`); queued peer
    IRC messages interrupt running bash/eval tools even in `interruptMode: wait` (`v19.4.2`).
  - Subagent controls: `--agent-name <name>` for rule `agents` scoping in `--mode rpc` / `-p` (`#21415`), agent
    frontmatter `memory: false` (`#19785`), `task.peerMessaging: false` (`#20963`), `task.maxEffortByModel`
    (`#16728`), sanitized subagent IDs protected from `local`/`mcp` folder collisions (`#21518`), and explicit
    relative-path guidance for parent-cwd subagents (`#13370`).
  - Caller-chosen session UUIDs via `--session-id` and RPC `open_session`/`new_session` (`v19.4.2`); RPC `btw`
    gains `inject` (`#21389`); RPC backpressure spool merges streaming deltas to prevent multi-GB growth (`#16139`).
  - Daemon & Linux fixes: stopped attached sessions launching redundant daemons during in-place upgrades (`#21595`),
    added dial-failure backoff (`#19628`), fixed Unix `FileLock.release()` across forked children (`#21514`), and
    routed stray stdout/stderr to the omp log instead of corrupting the terminal (`v19.4.3`).
- **Prompt cache, memory, MCP & providers (`v19.4.2`, `v19.4.3`):**
  - Resumed sessions reuse their initial memory block so cross-session lessons no longer invalidate the prompt
    cache (`#21557`); `skill://` misses no longer rebuild the base system prompt (`#21535`); skill descriptions reach
    the system prompt in full (`#21105`).
  - Hindsight: no mid-session injection after failed first-turn recall (`#21426`), retains unsaved turns on session
    end (`#21290`), weekly full refresh for seeded mental models (`#21353`).
  - MCP: `--only-mcp <names>` / `mcp.allowedServers` (`#19573`), per-server `platforms` filter (`#20909`),
    `mcp.acpServers` (`#16783`), and Markdown/labels in elicitation forms (`#21195`).
  - Anthropic/Claude (`v19.4.3`): OAuth requests aligned with Claude Code 2.1.336, resumable paused replies
    continue in-place, `anthropicCacheKeepalive`, `thinkingProgressUpdates`, and `/api/hello` warm-up. Added
    `MiniMax-M4` (1M context) across MiniMax providers (`#21592`).

### Interactive / user-facing highlights

- **Named secrets & RichText chips (`v19.4.2`, `v19.4.3`):** Pasted credentials become lock chips (`@s:`
  autocomplete, `/secrets`, `omp secrets`, `secrets.enabled`); attachments/pastes/models keep chips and support
  `$$IMG1$$`/`$$ATT1$$`/`$$MDL1$$` citations; `v19.4.3` restores streaming under secret redaction and fixes false
  positives on readable filenames (`#21586`).
- **Model/sampling controls & TUI speed (`v19.4.2`, `v19.4.3`):** `/sampling temperature|top_p|top_k <value>`
  persistent session overrides; `:fast`/`:std` tier suffixes on `/model`, `/switch`, `--model`, and `@model`
  mentions; `/session unpin` (`#21368`); major TUI rendering speedup (non-blocking TTY writes, eliminated O(N)
  transcript/diff/markdown hot paths, `#21365`), `find` up to 1.8× faster, and eliminated pauses on large bash/eval
  previews, shell replay, and git tag loading (`v19.4.3`).
- **Safety, ergonomics & voice (`v19.4.2`, `v19.4.3`):** Opt-in `input.confirmExit` (`Ctrl+D`),
  `input.confirmClear` (`Ctrl+C`), `input.confirmInterrupt` (`Esc`); `tui.titlePrefix`; `live.sleepPrevention`;
  prompt-editor redo (`Ctrl+^`); `eval.envPassthrough.{names,prefixes}`; `lsp.{projectConfig,localBinaries,workspaceDiagnostics}`;
  `PI_DISABLE_TIMEOUT_BUILTIN`; `omp wm-bench` & `omp size-bench`; `local/gigaam-multilingual-v2` dictation (21
  languages, `#21425`) and multilingual local Whisper auto-language detection (`#17409`); bash traces trim old
  replay records (`#21490`) and flag truncated tails (`#18250`); dotfile repos load `AGENTS.md`/`CLAUDE.md`
  (`#21590`).

### Package-side changes this iteration

- **Regenerated patches at `95ebe3e61da` via the snapshot chain:** `skip-native-embed-for-aur.patch` rebased
  `+15` lines in `packages/coding-agent/scripts/compile-binary.ts` (zero fuzz); the other 4 patches
  (`external-relay-extension-for-aur.patch`, `relative-json-asset-paths.patch`, `use-system-opus-pcre2.patch`,
  `tree-sitter-no-strict-aliasing.patch`) applied unchanged with zero offset. Verified by chain-tip
  `git write-tree` equality; built `oh-my-pi-git-19.4.3.r0.g95ebe3e-1-x86_64.pkg.tar.zst` (156.3 MiB), `namcap`
  0 errors on both `PKGBUILD` and `.pkg.tar.zst`, `ldd` confirms dynamic links to `/usr/lib/libopus.so.0` and
  `/usr/lib/libpcre2-8.so.0`.

---

## 2026-12-02 — 19.2.1.r1112.g49dc75e → 19.4.1.r122.gb90846d (2,111 commits)

Upstream window `49dc75e..b90846d`: covers the remaining **161 commits** of **v19.3.0** (2026-11-29; ~87% of
v19.3.0 was already in `49dc75e`), **v19.4.0** (2026-11-30, +1,444 commits), **v19.4.1** (2026-12-01, +384
commits), and **122 unreleased commits** on `main` (2026-12-02, through `#21388` XDG startup artifacts). Curated
for this system; raw upstream notes live in [`oh-my-pi-status.md`](./oh-my-pi-status.md).

> Note: Most `v19.3.0` changes (and several older bullets upstream accidentally repeated in `v19.4.1`'s
> `coding-agent/CHANGELOG.md` — such as `bash.cwd` removal, `providers.fetch: local`, `~/.claude` auto-import
> removal, `auth.encrypt`, `display.toolActivity`, `tui.screen: fullscreen`, `--preset`, OSC 7577) are **already
> present** in `49dc75e` and are not repeated here.

### Breaking / architecture — needs action on our side

- **Single x64 native addon (`v19.4.1`, `25a1c0e`):** Upstream dropped the `linux-x64-baseline` /
  `linux-x64-modern` (AVX2) split and `PI_NATIVE_VARIANT`, shipping one `x86-64-v2` addon
  (`pi_natives.linux-x64.node`, halving package size; smollm kernels now dispatch AVX2 at runtime). Requires
  updating `PKGBUILD` (`bazel-natives.ts` target + `package()` install lines) and auditing
  `skip-native-embed-for-aur.patch`.
- **Prompt templates → strict Jinja2 subset (`v19.4.0`):** System prompt overrides and command templates moved
  from Handlebars to Jinja2 (`{% if %}`, `{% for %}`, `{{ val | filter }}`, `??`, `{% block %}`/`{% slot %}`).
  `prompt.registerHelper`, partials, and `{{{ }}}` are removed; `undefined` throws unless lenient. Audit any
  custom prompt/command templates in the omp profile before upgrading.
- **Subagent nesting default (`v19.4.0`):** `task.maxRecursionDepth` now defaults to `1` (subagents can no longer
  spawn nested subagents unless explicitly set to `2+` or `-1`). Verify against LifeOS orchestrator/subagent
  delegation expectations.
- **Session headers no longer inferred from base URL (`v19.4.1`, `85cda98`):** Custom provider endpoints must set
  `providerType` or `compat.promptCacheSessionHeader` / `compat.sessionHeader` (now accepting any header name) if
  a gateway/router relies on custom session headers.

### Hooks-bridge, local router & agent-mesh notes

- **Tool interceptor (`v19.4.1`, #19642):** New `toolInterceptor.enabled` / `toolInterceptor.rules` can intercept
  matching tool calls before approval using regex patterns and/or `judge`-model questions and redirect the agent
  with custom guidance — overlaps/complements our LifeOS `LoopGuard` / pre-tool guard hooks.
- **Prompt-cache preservation (`v19.4.0`, `v19.4.1`):** Mid-conversation MCP connect/reconnect/disconnect now
  delivers hidden notices instead of rewriting the system prompt; fixed prompt-cache reuse after rewinds, forks,
  branches, resumes, and Codex GPT-6.2 remote compaction / side requests; extensions appending to the base system
  prompt in `before_agent_start` no longer trigger duplicate MCP/extension tool-inventory notices (Unreleased).
- **Multi-session agent mesh & RPC (`v19.4.1`, Unreleased):** RPC-mode sessions (`--mode rpc`) now join
  `task.crossInstance` messaging with an automatic 20-message budget refresh on user/RPC prompts; slash commands
  (`/tools`, `/context`, `/stats`, `/fast`) now run against focused or headless subagents; revived subagents stop
  cache-warming once finished (#21385); idle background results/notices/IRC messages batch into one turn.
- **Local router & memory stack (`v19.4.0`, `v19.4.1`, Unreleased):**
  - `mnemopi`: first-turn auto-recall falls back to keyword recall after 10 s if the embedder is busy (`v19.4.1`),
    hosted embedding rebuilds no longer loop on over-limit inputs (`v19.4.0`), and a single rejected memory no
    longer blocks the rest of the batch or model switches (Unreleased, #21162).
  - Offline model-specific tokenizers added for Gemini 4, Gemma 3/4, Qwen 2–3 / MiMo, MiniMax, and Llama 4
    (`v19.4.0`, `omp toks` + `MessageCounter`).
  - `auth-gateway` passes structured `response_format` (`json_schema`/`json_object`) through to Chat Completions
    upstreams (`v19.4.1`).
  - Saving settings now preserves comments and formatting in `config.yml` (`v19.4.0`, #11477).
  - Linux hygiene: fixed `PowerAssertion` D-Bus thread-pool leaks, `systemd-logind` prompt hangs, multi-process
    SQLite `database is locked`, 256 MiB shell read cap, and orphaned sessions lingering after parent terminal exit.

### Interactive / user-facing highlights

- **External file-change tracking via Linux `seccomp` (Unreleased):** Every file modified by programs launched
  under `bash`/`sh()`/eval (`sed -i`, `rustfmt`, `cargo fix`, etc.) appears as its own Edit/Write card in the
  transcript and is credited to the agent for `/commit` / `commit.draft()`.
- **Scheduling, services & runtime MCP (`v19.4.0`, `v19.4.1`):** `/schedule <when> <prompt>` (duration, clock
  time, or provider limit `reset`); `o2ctl mcp` (runtime mount/reconnect/unmount) + MCP form elicitation from the
  session UI; `o2ctl services` status/logs/restart/unregister; `omp mv <src> <dst>`; `omp debug
  profile|report|memory <pid>`; `/restart` crash-style resume of interrupted turns and running subagents.
- **Tools, editor & TUI (`v19.3.0` tail – Unreleased):** `tab.act`/`tab.expect` & `win.act`/`win.expect`
  judge-driven automation; `edit` `Insert Before/After Block` + >4 MB fast path; GitHub `pr_update` / `file_read`;
  `bash` file-access/diff cards & named background job slugs (`cargo-build` vs `bg_N`); `<booldeck>` swipeable
  `ask` cards; `tui.codeFrame`; ~220 `highlightCode` grammars; grouped `/login` rows; flat cross-project `/resume`
  sorting; `tmux` `extended-keys` multi-line paste fix.

### Package-side changes this iteration

- **Dropped `builtins-perl-charnames-compile-data.patch`:** Fixed upstream in `8652d88b73c` (`v19.3.0` tail).
- **Single x64 native addon (`25a1c0e12e4`):** Updated `PKGBUILD` (`bazel-natives.ts linux-x64` + single
  `pi_natives.linux-x64.node` install); `skip-native-embed-for-aur.patch` needed no changes.
- **Regenerated all 5 remaining patches** at `b90846d` via the snapshot chain (`use-system-opus-pcre2.patch`
  adapted for `opusic-sys` `0.7.5` → `0.7.7` in `MODULE.bazel` and `-8` line offset in `scripts/bazel-natives.ts`;
  `tree-sitter-no-strict-aliasing.patch` rebased `-2` lines). Verified by chain-tip `git write-tree` equality;
  built `oh-my-pi-git-19.4.1.r122.gb90846d-1-x86_64.pkg.tar.zst` (155 MiB), `namcap` 0 errors, `ldd` confirms
  dynamic links to `/usr/lib/libopus.so.0` and `/usr/lib/libpcre2-8.so.0`.

---

## 2026-11-28 — 19.1.1.r184.g0aefd54 → 19.2.1.r1112.g49dc75e (1,571 commits)

Upstream window `0aefd54..49dc75e`: covers releases **v19.2.0**, **v19.2.1** (both 2026-11-25), plus post-tag
commits on `main`. Curated for this system; full upstream text lives in `packages/coding-agent/CHANGELOG.md`
(`[Unreleased]` + `[19.2.0]` + `[19.2.1]`).

### Breaking / architecture — needs action on our side

- **`bash.cwd` parameter removed** (Unreleased): a leading `cd <path> && …` inside the command selects the working
  directory; eval's `sh()` lost its `cwd` argument likewise. All profile agent prompts and skills instructing
  "pass `bash.cwd`, NEVER `cd … &&`" must be inverted — done for `omp/agent/agents/orchestrator.md` and
  `LIFEOS_OMP_APPEND_SYSTEM.md`.
- **Extension/hook/custom-tool UI migrated to the host's `@oh-my-pi/pi-tui` (19.2.0)**: renderers return pi-tui
  nodes; extensions importing bundled/alternate pi-tui packages no longer load; `ctx.ui.setEditorComponent` /
  `getEditorComponent` removed, tools use `renderCall`/`renderResult` instead of `describe*`. Our three profile
  extensions (OmpHooksBridge, EphemeralStatus, LoopGuard) use only `setStatus`/`notify`/`theme.fg` — no API on the
  removal list; verify with `make bridge-test` after install.
- **Speculative execution removed** (Unreleased): settings `tools.speculativeExecution.enabled` /
  `.maxInFlight` and speculative `read`/eval shadow cells are gone (`task.speculativeLaunch` unchanged). Removed
  the block from `omp/agent/config.yml`.
- **`display.hideToolActivity` replaced by `display.toolActivity`** (`detailed|concise|hidden`) with a new concise
  one-row mode; saved values auto-migrate. Config cleaned to the new key.
- **omp no longer reads other agents' user-level config** (`~/.claude`, `.claude/{tools,extensions,hooks,settings.json}`,
  `~/.codex`, OpenCode plugins/settings, Cursor/Windsurf/VS Code/Cline discovery): settings `enabledProviders`,
  `skills.enableClaudeUser`, `commands.enableClaudeUser` etc. are gone; opt-ins migrate to `~/.omp/…` on first
  launch. The LifeOS bridge's transcript mirror under `~/.claude/lifeos-bridge-transcripts/` is a data home, not
  config — unaffected.
- **Eval-defined tools now disabled by default** (19.2.0): the eval loopback bridge (`omp_rpc`, `@tool`/`tool(fn)`)
  needs `eval.tools.enabled: true`. Cross-instance agent messaging is on by default (`task.crossInstance`).
- **RPC**: `logout` drops its `disconnect` parameter; new `clear_context` command; SDK bindings updated. JSON-mode
  shims unaffected.

### Hooks-bridge & local-stack notes

- OmpHooksBridge: mapped extension events unchanged; additive only — `parentToolCallId`/`itemIndex` on
  `before_subagent_spawn`, new `agent_view_changed` event, `ctx.cancelAsyncJob(id)`, todo-backend `apply` veto.
- Task progress traffic to RPC clients/session observers cut ~8x (#20810); broadcast from a parent now interrupts
  waiting subagents (steers instead of queueing until the `wait` window).
- Shared-daemon memory fixes: LSP watcher over huge trees no longer balloons (#20853); mnemopi embedding server +
  tiny-model workers unload 15 min after last request (#20452); catalogs/relay/perturbation data lazy-loaded.
- `providers.maxInFlightRequests` is now coordinated across omp processes through the daemon — relevant for the
  single llama.cpp router slot budget shared by multiple sessions.
- Config files reload via 500 ms polling (no inotify dependency).

### Voice / speech

- Local speech runtimes updated to sherpa-onnx 2.0.3 and Transformers.js 4.3.2 — they reinstall on first use;
  local dictation default moves from `local/parakeet-tdt-0.6b-v3` to `local/fluid-speech-pro` (roles migrate
  automatically). `models.yml` speech models gain `voice`/`speechFormats` (tts tool matches MP3/WAV); new
  `speech.cloud` opt-in; xAI STT dictation support.

### Interactive / user-facing highlights

- Background-process reaping: bash-started processes detected when the agent stops, adoptable as services via
  `o2ctl services`, session-end cleanup via `bash.reapBackground` (19.2.1). Agents can switch their own/child
  models through `agent://<id>/model|effort`; peer mesh spans projects with `agent://peers?all`.
- `wait.idleTimeout` setting (`ladder|duration|none`); fullscreen TUI opt-in (`tui.screen`); mention palette
  categories (`@m:`, `@p2p:`, `@ses:`, `@git:` …); `/fast`/`/ultrafast`/`/computer` become plain toggles;
  auth-credential encryption via OS vault (never on headless hosts); LSP servers idle-shutdown after 15 min.

### Package-side changes this iteration

- All five local patches **still required** and regenerated at `49dc75e` via the snapshot chain: content identical,
  hunk offsets only (`relative-json-asset-paths` +6 in `legacy-pi-virtual-module.ts`, `-7` in the two
  `MODULE.bazel` annotations). Verified by chain-tip tree equality; PKGBUILD structure unchanged (patches + crate
  repin retained — our MODULE.bazel annotations still change the crate graph).
- Added `builtins-perl-charnames-compile-data.patch`: upstream `03afeb2960c` embedded Perl's UCD names table via
  `include_bytes!("crates/builtins/src/perl/charnames.zst")` without adding it to the Bazel target's
  `compile_data`, so `//crates/builtins:builtins` fails under a Bazel build at HEAD. One-line glob addition; drop
  when upstream fixes it (their CI path evidently doesn't exercise this Bazel target).

## 2026-11-23 — 19.0.0.r1.gd4ebe4d → 19.1.1.r184.g0aefd54 (1,387 commits)

Upstream window `d4ebe4d..0aefd54`: covers releases **v19.0.1**, **v19.1.0**, **v19.1.1**, plus 184 post-tag
commits on `main`. Curated for this system; full upstream text lives in `packages/coding-agent/CHANGELOG.md`.

### Breaking / architecture — needs action on our side

- **`xd://` virtual tool devices replaced by tool commands (19.1.0)**: discoverable tools now run as bash
  commands (`<tool> --help`, `<tool> <args>`) while `bash` is active (top-level otherwise). Staged previews,
  plan submission, and Auto-QA reports use `resolve`, `reject`, `propose`, and `report_issue`; doc topics moved
  from `xd://<tool>/<topic>` to `help://<tool>/<topic>`. All profile agent prompts and skills must migrate off
  `xd://`.
- **Settings renamed/replaced**: `tools.xdev*` → `tools.commands` / `tools.commandDocs` / `tools.commandInline`
  / `tools.commandNotices` (19.1.0); `computer.backgroundFallback` → `computer.takeover`
  (`fallback|refuse|foreground|always`, 19.1.1); `tui.completeScrollback` removed (19.1.0, always-on).
- **Browser relay moved to Chrome native messaging host (19.1.0)**: `omp browser-relay` server command removed;
  `omp browser-relay install` writes the unpacked extension and Chrome `NativeMessagingHosts` manifests and
  auto-syncs on upgrades. Reload the Chrome extension once after upgrading.
- **MCP servers moved into the per-user omp daemon (19.1.0)**: `mcp.shared` (default on) + `mcp.idleStopMinutes`
  (default 5), lazy startup, shared discovery cache, MCP `2026-07-28` + handshake fallback (#20208). Daemon no
  longer loads the model catalog, AI providers, or most TUI (~24 MB less RSS, #20224).
- **RPC `ask` form breaking change (19.1.0)**: RPC hosts must handle `ask` as one complete HTML-form request
  (no impact on `--mode=json` shims).

### Hooks-bridge & local-stack fixes

- **OmpHooksBridge: zero adapter work.** All mapped extension events unchanged; additive `parentToolCallId` on
  `tool_call`/`tool_result`, `pi.registerTodoBackend()` + `todo.backend`, and `registerProvider` overrides.
- Fixed `read` hanging on images/non-text files when `speculativeExecution` and `beforeToolCall` hooks are both
  enabled (19.1.1).
- LSP servers without progress (`pyright`, `ty`, `ruff`, `typescript-language-server`) no longer stall 15 s on
  first diagnostics — ends after 2 s (#20204); Linux LSP file watching adapts to inotify limits (19.1.1).
- Claude-format plugin skills/commands/agents now resolve `${CLAUDE_PLUGIN_ROOT}` / `${OMP_PLUGIN_ROOT}` (#20186)
  and map Claude tool names (`WebFetch`, `TodoWrite`, `AskUserQuestion`, `Agent`, etc.) (19.1.1).
- `openai-completions` stream replay stops re-running HTTP 500s (#20215); speculative/auto compaction falls back
  to the next method on oversized handoffs (19.1.1); Hindsight `/tan` forks retain only new turns (#20259).

### Interactive / user-facing highlights

- New `magic` edit mode (`edit.mode: magic`, `edit.magic.model`, 19.1.0/19.1.1); opt-in `tree` status segment
  (19.1.1); `pty.notify` when a bash PTY waits for input (19.1.0); `/session` shows `local://` path & `/copy local`
  (19.0.1); `column` shell builtin (19.1.1); `/wt` runs `post-checkout` hooks (19.1.1); full-text `archive.search()`
  (19.1.0).
- Vim mode overhaul (#20037): Vim in ask forms/dialogs, `Ctrl+R` redo in Normal mode, `/` & `?` history search,
  `:` slash commands, `tui.vimStartMode`, `tui.vimShowCommand`, `tui.vimYankToClipboard` (plain `y` no longer
  copies to system clipboard by default).

### Package-side changes this iteration

- `skip-native-embed-for-aur.patch` updated for upstream's `embeddedRelayExtensionFiles()` addition in
  `compile-binary.ts`.
- Added `external-relay-extension-for-aur.patch`: externalizes the zstd-compressed browser-relay bundle out of
  the `omp` binary into `/usr/share/oh-my-pi/browser-relay-extension.json.zst` (keeping `omp browser-relay install`
  and auto-sync intact). Dropped redundant `omp-browser-relay-extension.zip` (unpacked `/usr/share/oh-my-pi/browser-relay`
  retained).
- Added runtime `optdepends`: `libpulse`, `alsa-lib`, `pipewire`.

## 2026-11-19 — 18.22.2.r190.g2cdc756 → 19.0.0.r1.gd4ebe4d (41 commits)

Upstream window `2cdc756..d4ebe4d`: the **v19.0.0 release** (`57771ae`) plus post-release fixes and one docs
commit. Most user-facing features of 19.0.0 were already recorded in the previous entry (they shipped inside
that window as unreleased commits); this entry lists what is new at or after the tag, breaking first.

### Breaking / architecture — needs action on our side

- **SDK renames now tagged**: `createAgentSession.cacheWarming` takes mode caps `"off"|"streaming"|"idle"`
  (was boolean); `session.handoff(focus)` → `session.compact(focus, {mode:"handoff"})` + `abortCompaction()`;
  `deferSkillDescriptionCompression` → `deferHintCompression`, `startSkillDescriptionCompression()` →
  `startHintCompression()` (now also covers MCP namespace hints). SDK/extension code in the workspace must audit.
- **Daemon consolidation shipped as breaking**: older daemons/services are not adopted, `omp ps` is global
  (one `{daemon, reports}` JSON); one restart of omp-managed services after install. New `OMP_DAEMON_TCP`
  keeps running services/PTYs/language servers alive across future daemon upgrades — worth enabling on the
  sandbox host.
- **Auth broker startup**: interactive no longer blocks 30 s retrying an unreachable broker; CLI/print/SDK keep
  the 30 s window with a stderr notice. Sidecar/headless launches (`omp -p` under systemd) get a defined
  behavior instead of hanging silently. `OMP_LOG_LEVEL` now also controls console output from services like
  `omp auth-broker serve`.

### Hooks-bridge feature set (OmpHooksBridge)

- **No change to any mapped event.** The v19 tag carries the #19550 payload support (`excludeFromContext`) the
  bridge's in-session stats rows were written against — rows are now zero-context on a tagged release; drop any
  `OMP_BRIDGE_SESSION=0` opt-outs.
- Extension imports of `@oh-my-pi/pi-natives` resolve again (the v19 crate rename had rewritten the npm dir to
  `omp-natives`; restored in `003818b`). Any host extension importing it was broken on unreleased tips between
  the rename and this fix.
- Compaction barrier fix (#5800): messages queued during `/compact` re-drain after the barrier clears. Adjacent
  to the queue-steering re-emission our UserPromptSubmit dedup guard compensates for — the guard stays required,
  no per-model-call re-emission was removed.

### Memory / agent-mesh relevant

- **Mnemopi: retention on yielded pauses is retained and retains are serialized (#19690)** — fixes duplicate and
  dropped memories in runs with async work, subagents, or peer messages. Directly improves the auto-learn path
  this harness uses.
- Ask forms open each question at its preselected answer; Enter accepts the recommendation (#19657). Permission
  prompts driven by bridge `ask → ui.confirm` benefit from the same flow changes (scrolling details, persistent
  Approve/Deny).
- Shell process worker owns SIGTERM/SIGHUP and lets trapped programs finish (`postmortem.exitCleanlyOnStopSignals`) —
  omp-managed services under systemd stop cleanly with exit 0 instead of orphaning children; unit configs need no
  `TimeoutStopSec` workarounds.
- Hosted judgment (>32 questions) fixed for TypeSafe/OpenRouter/Command Code/OpenCode Zen — relevant to
  gateway-fronted routers. Kiro API-key auth (`ksk_…`) works end-to-end again.

### Package-side changes this iteration

- Patches verified against `d4ebe4d` via the snapshot chain: final tree byte-identical (chain-tip
  `git write-tree`). `relative-json-asset-paths.patch` regenerated — upstream's pi-natives rename fix touched
  its second file (`legacy-pi-virtual-module.ts`), only the index preimage line changed. The other three apply
  with zero offset in prepare() order.
- **Package rename completed**: added `replaces=('oh-my-pi-git-tag')` + matching conflict (the pkgbase rename
  c1d54a2 left no migration edge). Verified: built `.PKGINFO` carries both; `pacman -U` of the new package
  removes the old-named install in one step.

## 2026-11-18 — 18.21.0.r32.g6e8ab5f → 18.22.2.r190.g2cdc756 (795 commits)

Upstream window `6e8ab5f..2cdc756`, covering releases 18.22.0/18.22.1/18.22.2 plus unreleased commits.
The build fetched a newer tip than the curated snapshot (`08cb444`); the extra `08cb444..2cdc756` range is
fixes/docs only (auth-broker startup, catalog effort-class rules, macOS natives reads) — no feature changes.
Curated for this system; full upstream text lives in the source checkout's `packages/coding-agent/CHANGELOG.md`.

### Breaking / architecture — needs action on our side

- **One per-user daemon replaces per-project brokers + separate host processes** (services, language servers,
  disassembler DBs, local models, speech, text prediction). Daemons/services started by older versions are **not
  adopted**; a newer omp re-execs the daemon in place on update. After install: restart any long-running
  omp-managed services once; Pulse is unaffected (systemd unit, not an omp unit). `omp ps` changed (`--global`
  gone, one `{daemon, reports}` JSON object).
- **`artifact://` removed**: shaped tool output now lands as `local://N.log` at the session's `local://` root.
  Old sessions' artifact links are not migrated — prompts/docs referencing `artifact://` follow upstream text.
- **AgentSession run lifecycle** (18.21.0): `agent_end` fires once per non-resumable run, new `agent_pause`;
  `hasPendingAsyncWork()/settleAsyncWork()` replaced by `isRunActive/wakeSources/waitForRunEnd`. Extension
  streams keep the old per-loop `agent_end` — the hooks bridge is unaffected.
- `/restart` re-execs **through the launcher**, so an open session moves onto the upgraded binary (the `lifeos`
  launch path benefits).
- MCP tool calls default to a 10-minute deadline, extended up to 1 h by progress notifications — affects the
  configured MCP servers.
- STT/TTS models load **once per machine** and unload after 15 min idle (was per session) — shared with the
  Pulse/voice stack.
- Keyless-aux controls: `providers.webKeyless` off-switch; `--no-judge` / `--no-spotlight` / `--offline`;
  `find` self-disables when judge endpoints reject the account. Worth enabling for a localhost-only router to
  avoid paid/keyless fallbacks.

### Hooks-bridge feature set (OmpHooksBridge)

- **No change to any event the bridge maps** (session_start, message_start, tool_call/result, turn_end,
  session_shutdown, session_clear, tool_approval_requested, context). No adapter work required for this upgrade.
- New extension API: `pi.sendMessage` payloads can carry `excludeFromContext: true` (#19550) — drawn and saved,
  never sent to the model; a good fit for surfacing bridge audit/stats rows in-session.
- Native approval dialogs: details scroll so choices stay visible; compound bash prompts show per-segment
  allow/ask. Improves the bridge's `ask → ui.confirm` path; the "suppress duplicate Notification, keep
  PermissionRequest" rule stays correct.
- Voice stack: local TTS default is now Phonon 31M (Kokoro settings auto-migrate); `live.endpoint` /
  `live.apiKey` allow self-hosted OpenAI-Realtime-compatible voice servers; a `say` builtin speaks through omp
  speech or system voices. All overlap the existing OMP_VOICE/Pulse-notify pipeline — no bridge changes needed,
  but these are native paths to prefer over shims going forward.

### Interactive / user-facing worth knowing

- **Composer predictions are on by default** (one extra billed request per turn against the local router) —
  disable in `/settings → Interaction` if the local box should not pay for ghosts.
- `ask` renders as one inline card above a preserved composer; `?` prefix submits a `/btw` side question.
- Model switching keeps the thinking level; the switcher shows auto's settled level; provider search ranks by
  provider prefix.
- Session accounting now includes side-channel calls (compaction, recaps, memory extraction, image generation,
  web search) — `/stats` becomes honest about local inference spend; compaction spend is journaled per method.
- Cache warming bridges long tool calls: keepalive vs. priced buy-out, `providers.cacheWarmingStrategy`
  (`auto|keepalive|compact`); Anthropic on-demand compaction extends to custom-API models and opted-in
  gateways — relevant for router-fronted Claude-style endpoints.
- Providers: native **Kiro** (+credits in `/usage`), Bifrost gateway, Factory Droid models, GPT-6.2 Astra/Sol;
  Claude subscription plan shown in usage reports.
- Embedded shell gains builtins (`entr`, `fswatch`, `watchexec`, `direnv`, `file`, `say`, `open/xdg-open`,
  `flock`, `urlmap`); bare `sh/bash/zsh` run as child shells of the engine; named services and pty commands run
  inside omp's shell with internal-URL resolution — launcher scripts and build helpers should assume this.
- `task.crossInstance` (off by default): same-folder omp instances list via `agent://peers` and message each
  other by PID — a native fit for the multi-session mesh; evaluate enabling deliberately (digit-only task names
  get an `Agent` prefix while on).
- `wait` returns at once naming the deadlock chain ("B is waiting on you via C") — removes the idle-poll failure
  mode observed in long tool loops.
- `/wt` worktrees use ovnfs when installed (isolation.backend: auto); sessions stay resumable from the source
  repo after their checkout is removed.
- Tern-only UI features (subagent/job tray cards, plan-review editing) — no effect on terminal surfaces.

### Package-side changes this iteration

- All four patches regenerated against `08cb444` with zero offset/fuzz; resulting tree verified byte-identical to
  the previous chain (`git write-tree`). The old `tree-sitter-no-strict-aliasing.patch` had drifted (−2 lines,
  fuzz 1).
- `use-system-opus-pcre2.patch` extended: upstream added an addon verifier in `scripts/bazel-natives.ts` that
  rejects any `.node` with `DT_NEEDED` outside the glibc set (their builds embed vendored static opus/pcre2).
  Our intentional shared-lib links failed it, so the patch now adds `libopus.so.0` and `libpcre2-8.so.0` to the
  verifier's allow-list (`GLIBC_ADDON_NEEDED`).
- Gotcha recorded in Maintenance above: a probe `makepkg --nobuild` leaves patch-created untracked files in the
  VCS working copy; makepkg's reset keeps them and prepare() then fails on "already exists". Clean with
  `rm -rf src/oh-my-pi pkg` before real builds.
