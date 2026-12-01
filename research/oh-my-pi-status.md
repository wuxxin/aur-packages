# 📦 Oh-My-Pi: 7-Day Release Activity & Module Breakdown

This document tracks releases of [`can1357/oh-my-pi`](https://github.com/can1357/oh-my-pi) published over the last 7 days (November 24, 2026 – December 01, 2026), moving chronologically from the oldest release (**v19.2.0**) to the newest release (**v19.4.0**). It focuses specifically on **Breaking Changes**, **Added** features, and **Changed** behavior per module.

---

## 📋 Instruction Guide: Recreating this Analysis

### Automated Reproduction
1. **Run the Automated Extraction Script**:
   ```bash
   python scripts/update-oh-my-pi-status.py --days 7 --write
   ```
2. **Add / Update the Executive Summary**:
   - After script generation, read through the newly generated changelog entries below.
   - Synthesize and distill the key cross-cutting themes (e.g. major breaking changes, native module optimizations, UI/TUI revamps, new settings/commands) and add/update them under `## 🌐 Executive Summary`.

### Manual Step-by-Step Procedure
1. **Fetch Upstream Tags (into makepkg bare mirror, without touching `src/`)**:
   ```bash
   git -C oh-my-pi-git/oh-my-pi fetch origin '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*'
   # Query tags from the last 7 days sorted chronologically (oldest to newest)
   git -C oh-my-pi-git/oh-my-pi tag -l --sort=creatordate --format='%(creatordate:short) %(refname:short)'
   ```
2. **Inspect Monorepo Package Changelogs (directly from git objects)**:
   `can1357/oh-my-pi` maintains modular changelogs under `packages/*/CHANGELOG.md`. Inspect them directly from the bare mirror at `refs/heads/main` without checking out a working tree:
   ```bash
   for dir in $(git -C oh-my-pi-git/oh-my-pi ls-tree -d --name-only refs/heads/main packages/); do
       echo "=== $dir/CHANGELOG.md ==="
       git -C oh-my-pi-git/oh-my-pi show "refs/heads/main:$dir/CHANGELOG.md" 2>/dev/null | sed -n '/## \[17.3.0\]/,/## \[/p'
   done
   ```
3. **Filter and Group by Category**:
   - Prioritize **`Breaking Changes`**, **`Added`**, and **`Changed`** under each `@oh-my-pi/<package>` module.
   - Include relevant **`Fixed`** and **`Removed`** sections to capture behavioral adjustments and deprecations.
4. **Format Markdown & Distill Summary**:
   - Present releases in chronological order (`v17.3.0` → `v17.4.0`).
   - Read the distilled content and write an Executive Summary highlighting the top cross-cutting changes.

---

## 🌐 Executive Summary

Across **4 releases** (`v19.2.0` → `v19.4.0`, Nov 25–30, 2026), `can1357/oh-my-pi` completed the `@oh-my-pi/pi-tui` UI migration, overhauled prompt templating to Jinja2, tightened subagent/tool defaults, and added major workflow and observability features:

- **Major Breaking Changes & Migrations:**
  - **UI & Extension Migration (`v19.2.0`, `v19.2.1`):** Interactive UI, extensions, hooks, and custom tools migrated to host `@oh-my-pi/pi-tui` (removed `setEditorComponent`/`getEditorComponent`, `describeCall`/`describeResult`, and several internal utility exports). `--no-tools` now strictly isolates built-in tools and disables extensions/LSP/memory/goal/plan.
  - **Prompt Templates → Jinja2 (`v19.4.0`):** Replaced Handlebars-style prompt templates with a strict Jinja2 subset (`{% if %}`, `{% for %}`, `{{ val | filter }}`, `??`, `{% block %}`/`{% slot %}`). Removed `prompt.registerHelper`, partials, and `{{{ }}}`; `undefined` throws unless lenient.
  - **Subagent Recursion Default (`v19.4.0`):** `task.maxRecursionDepth` now defaults to `1` (subagents no longer spawn nested subagents unless set to `2+` or `-1`).
  - **Config & Tool Defaults (`v19.3.0`):** Stopped auto-importing other agents' user configs (first launch offers migration to `~/.omp/agent`); `bash` / eval `sh` no longer accept `cwd`; `providers.fetch: local` replaces `native`/`trafilatura`/`lynx`; `display.toolActivity` (`detailed`/`concise`/`hidden`) replaces `display.hideToolActivity`; `/fast`/`/ultrafast`/`/computer` now toggle with no args; Snapcompact uses one installed font (`silver16-bw` → `cjk16-bw`).
  - **Providers & Auth (`v19.2.0`, `v19.3.0`):** Removed `google-antigravity` and `google-gemini-cli` (`v19.3.0`); `KnownProvider`/`OAuthProvider` removed (plain strings); `KIMI_API_KEY` now maps to Kimi Code while Moonshot requires `MOONSHOT_API_KEY`; OpenAI `promptCache.breakpoint` renamed `latest-stable-message` → `message-boundaries`; `maxInFlightRequests` coordinated via daemon `ProviderSlotBroker` instead of lease directory.
- **Headline Features:**
  - **Scheduling, Services & Runtime MCP (`v19.2.1`, `v19.4.0`):** `/schedule <when> <prompt>` (duration, clock time, or `reset`), `o2ctl services` (adopt/list/logs/restart/stop background processes + `bash.reapBackground`), `o2ctl mcp` (runtime mount/reconnect/unmount), `omp mv <src> <dst>` (moves folder + sessions), and `omp debug profile|report|memory <pid>`.
  - **TUI, Fullscreen & Tern (`v19.2.0`–`v19.4.0`):** Opt-in `tui.screen: fullscreen` with scrollback search and selection, `tui.codeFrame`, expanded Vim mode (`tui.vimStartMode`/`vimYankToClipboard`/`vimShowCommand`), `/annotate` diff/code highlighting, `<booldeck>` swipeable `ask` cards, Tern `/hub` Tape timeline, direct `@agent` draft addressing, Chrome side panel session switcher, and `/restart` crash-style resume of running turns/subagents.
  - **Credentials, Providers & Models:** SQLite credential encryption at rest via OS vault (`auth.encrypt` / `OMP_AUTH_ENCRYPT`, `omp auth key`), Anthropic 1-year OAuth login, `/login google`, `kimi-code-global`, Verda Inference, ArkaneCloud, Refuseless, `xai-stt`, OpenAI `gpt-transcribe`, Fluid Speech Pro default local dictation, `gpt-live-1.1-codex` live voice, GLM-5.4, GitHub Copilot AI-credit tracking, and offline model-specific tokenizers (Gemini 4, Gemma 3/4, Qwen 2–3, MiniMax, Llama 4).
  - **Agents, Browser & Tools:** Opt-in `gitlab` tool + `mr://` resources, `tab.act`/`tab.expect` & `win.act`/`win.expect` judge-driven multi-step automation, cross-project `agent://peers?all` & `@chat:`, prewalk escalation (`prewalk.auto: escalate`), in-process Perl 5.34 shell builtin, and `archive` evaluation APIs.
- **Reliability & Performance:**
  - **Prompt Cache & Compaction:** 1M-class models default to 690K compaction threshold; MCP mid-conversation changes no longer invalidate the system-prompt cache; fixed Anthropic cache rebuilds after 4.5m pauses and cache reuse after rewind/branch/fork/resume; fixed `config.yml` preserving comments on save.
  - **Linux, Native & Memory:** Fixed PTY/blocking-pool thread exhaustion, D-Bus thread pools on `open`/`PowerAssertion`, `systemd-logind` prompt hangs, SQLite `database is locked` on multi-process startup, mnemopi embedding worker 15m idle unload, LSP 15m idle shutdown, and extensive GNU `grep`/`sed`/`rg`/`xargs`/`env` compatibility fixes.

---

## 📅 Release-by-Release Detailed Changelog

### 🚀 Release `v19.2.0` (2026-11-25)

#### Module: `@oh-my-pi/agent`

##### **Added**
- Added customizable notices for unmet soft tool requirements, allowing hosts to specify the text shown when a required tool call does not satisfy its requirement.
- Added `AgentLoopError` and turn-level error metadata so hosts can distinguish an agent loop that ended because a soft tool requirement was not met from a failed request.
- Added abort-signal support to provider-context transformation and side-request context building.
- Added optional tool detachment when aborting an agent run, allowing tools that support background execution to continue instead of being terminated.
- Agents can accept an asynchronous Cursor handler factory; a session opens its execution bridge on the first Cursor request, including after a model switch.

##### **Fixed**
- Fixed DeepSeek DSML markup leaking into tool-call arguments and being executed or replayed.
- Fixed DeepSeek DSML markup being incorrectly included in conversation history on OpenRouter Responses requests.
- Fixed unmet soft tool requirements leaving tool calls unanswered when a run was continued or retried.

#### Module: `@oh-my-pi/ai`

##### **Breaking Changes**
- maxInFlightRequests limits are now scoped per process unless the host configures a ProviderSlotBroker; the previous cross-process lease-directory mechanism has been removed.

##### **Added**
- Added ProviderSlotBroker support through configureProviderSlotBroker(broker), allowing hosts such as coding-agent to coordinate maxInFlightRequests limits across processes.
- Added AssistantMessage.errorFromAgentLoop to distinguish errors caused by the agent loop from errors returned by the provider.
- OpenAI- and Anthropic-compatible requests to custom hosts now include an x-session-id header when the host does not provide its own session header, preserving conversation affinity through gateways and proxies. Official OpenAI, Anthropic, and Codex APIs are unchanged.
- Added an "Anthropic (Claude Pro/Max, 1-year token)" login that lasts a year instead of 30 days and never refreshes; image uploads to Anthropic's Files API stay with the regular login.
- Added regional and custom endpoint selection to /login otari, storing non-US endpoints with the account so EU and self-hosted deployments do not need OTARI_BASE_URL configured separately.

##### **Changed**
- Requests waiting for maxInFlightRequests capacity now begin immediately when capacity is released, rather than relying on periodic polling.
- omp auth-gateway now preserves Codex session and thread headers and uses Claude Code and OpenCode session identifiers for prompt-cache affinity, improving cache reuse through the gateway.
- Anthropic (Claude Pro/Max) logins now refresh the way Claude Code 2.1.332 does and are disabled only when Anthropic rejects the refresh token with `invalid_grant`; a failed background refresh no longer fails requests while the access token is still valid, and a 403 "OAuth token has been revoked" refreshes the same login before switching accounts.
- Reduced CPU spent scanning streamed DeepSeek prose and long inline code spans that quote template tokens.

##### **Fixed**
- Fixed generate_image edits through OpenAI-compatible gateways that rejected the documented JSON image-edit format.
- Anthropic OAuth accounts explicitly rejected by an organization are now excluded from account rotation for seven days, including across sessions and restarts.
- Fixed text-encoded tool calls from DeepSeek, Kimi K2, and Qwen models on OpenRouter Responses-compatible routes, allowing them to stream as normal tool calls instead of failing or triggering retries.
- Fixed GitHub Copilot Gemini requests failing when MCP tool schemas contain union types such as ["string", "null"].
- Reduced duplicate retries for openai-completions streams that receive an HTTP 500 response.
- Fixed omp usage for Synthetic weekly-only plans so it displays weekly credit usage and the next regeneration time.
- Fixed antigravity-cli quota exhaustion and unavailable-model handling so affected accounts are correctly rotated or blocked and reported reset times are honored.
- Fixed Gemini models on OpenRouter losing reasoning during long tool-call loops.
- Fixed prompt-cache misses for /btw and other side turns on OpenCode Go and Zen.
- Fixed antigravity-cli losing conversation context during OAuth refreshes and when restoring saved turns after generation metadata compaction.

#### Module: `@oh-my-pi/browser-relay`

##### **Fixed**
- Fixed relay sessions leaving an unwanted “omp” tab group in Chrome’s bookmarks bar after closing relay tabs.

#### Module: `@oh-my-pi/catalog`

##### **Added**
- Added Otari credential helpers and endpoint-aware model discovery, supporting stored `{ token, baseUrl }` credentials and US/EU endpoints.
- Added GLM-5.4 to the Zhipu Coding Plan with image input, a 1M-token context window, and low/high/max thinking levels; it is preferred for the `slow` role over GLM-5.3.
- Added OpenRouter chat-model discovery for tool-capable models through the OpenAI-compatible provider-models API.
- Added Gemini-compatible tool schema conversion for OpenAI-compatible providers; GitHub Copilot Gemini models now use the appropriate schema format.

##### **Changed**
- Updated the `judge` role for OpenCode Go and Zen to prefer OpenCode's free `jev-1.13-free` model, with Zen's `jev-1.14` as a fallback.
- Changed ai&'s default model to `moonshotai/kimi-k3`, replacing the unavailable `moonshotai/kimi-k2.7-code`.
- Classified OpenCode Zen's Jev 1.14, Gemini Decision 1, GPT-6 Luna Decision, and future decision models as judge models rather than chat models.
- Removed StepFun's `dr-search-api` web-search SKU from chat-model listings.
- Updated Devin and Cursor pricing and usage accounting for image tokens and long-context GPT-5.6 models to match their published rates and limits.
- Repeated provider resolution reuses bundled model fingerprints instead of serializing the same catalog rows again.

##### **Fixed**
- Improved QwenCloud Token Plan discovery errors by reporting the endpoint host and underlying failure reason when the models endpoint cannot be loaded.
- Fixed Bedrock Kimi K3.1 requests failing because of unsupported temperature settings, and fixed Kimi K3.1 Pro Highspeed requests failing due to invalid output-token and reasoning-effort settings.
- Fixed Claude models on Google Vertex failing after the active tool set changed during a session.
- Fixed Claude models on OpenRouter preserving thinking and reasoning context across follow-up requests and tool calls.
- Fixed Llama 3.x models served through vLLM-based hosts failing after multiple tool calls in one turn.
- Fixed Devin accounts belonging to separate organizations under the same email address being merged.
- Fixed GPT-6.1 Terra sending an unsupported reasoning level when thinking was disabled.
- Fixed GPT-6.2 and later OpenAI Responses models losing reasoning context after session pruning.
- Fixed GitHub Copilot model listings to respect the account's available and enabled model roster, including after restarts.
- Fixed Codex models discovered before their bundled definitions were available displaying slug-style names instead of their normal display names.

#### Module: `@oh-my-pi/coding-agent`

##### **Breaking Changes**
- Migrated extension, hook, and custom-tool UI rendering to the host's `@oh-my-pi/pi-tui` implementation. Renderers now return pi-tui nodes or row objects, UI factories receive a lightweight UI host, and renderers receive the host theme and text-style helpers. Extensions that import bundled or alternate pi-tui packages no longer load; see [Migrating from pi-tui](../../docs/extensions.md#migrating-from-pi-tui).
- Removed `ctx.ui.setEditorComponent` and `getEditorComponent`; use the `ctx.ui.composer` hooks instead. `registerComposerShape` now accepts a `ComposerShape`, and tools must return nodes from `renderCall` and `renderResult` instead of implementing `describeCall` and `describeResult`.
- Updated `ctx.ui.custom` options: pi-tui overlay options are no longer supported, `fullscreen` is a standalone option, and `onHandle` receives a `{ closed, close() }` handle.
- The package root no longer re-exports pi-tui components and helpers; use the supported theme service and `ansiSpans` exports instead.
- `--no-tools` now restricts the model and subagents to the built-in tools named by `--tools`. MCP, extension, custom, memory, and auto-learn tools are unavailable; memory is not read or saved; extensions and LSP do not load; goal and plan modes are unavailable; and `-e`/`--hook`/`--trusted-extension` cannot be combined with this option.

##### **Added**
- Added prewalk escalation controls: `prewalk.auto: escalate` can front-load a task on a stronger model and return to the starting model for the next task, while `prewalk.autoTarget: "@initial"` returns to the model and thinking level that began the task. Planner suggestions now report when escalation would occur.
- Added OpenRouter-backed model discovery with `discovery.type: openrouter`, including OpenRouter catalog discovery and request formatting for providers that expose their own endpoint and credentials.
- Added archive evaluation APIs for listing calls and results, searching transcripts and reasoning, computing usage statistics, and reading complete records; archive listings can be narrowed with `since` and `until` and can include subagent transcripts.
- Expanded Vim editing support across prompts and forms, including Normal-mode history navigation and search, clipboard paste/yank controls, slash-command entry, configurable start mode, command display, and Vim editing in dialog fields. Added `tui.vimYankToClipboard`, `tui.vimStartMode`, and `tui.vimShowCommand`.
- Expanded the shell built-ins with BSD-compatible `tail`, `stat`, and `time` behavior; additional `ast-grep`, `fd`, and macOS command compatibility; and support for more platform-compatible process, file, date, and text operations.
- Added clearer subagent waiting indicators and retry-fallback metadata, including the model-change reason and whether a turn stopped because of an unmet requirement.
- The bash tool now detects and removes a stray heredoc continuation character when it can safely parse the command, with a notice.

##### **Changed**
- `omp usage` times Anthropic re-login warnings by the expiry Anthropic reports at login, including 1-year logins, and falls back to the ~30-day estimate for older logins.
- Rebuilt the interactive UI on `@oh-my-pi/pi-tui` while preserving the existing appearance and layout, and restored configured key mappings throughout dialogs, pickers, forms, and settings.
- Eval-defined tools are now disabled by default; enable them with `eval.tools.enabled`. Cross-instance agent messaging is now enabled by default and can be disabled with `task.crossInstance`.
- Vim mode now starts each new prompt according to `tui.vimStartMode` (Insert by default), and plain `y` no longer copies to the system clipboard unless `tui.vimYankToClipboard` is enabled; use `"+y` or `"*y` for explicit clipboard yanks.
- `providers.maxInFlightRequests` is coordinated across omp processes through the daemon, so queued requests start promptly and capacity is returned immediately when a process exits.
- Config files are reloaded by polling every 500 ms, improving support for network drives and systems with exhausted file-watch limits. Repository status is refreshed at run boundaries and relevant commands instead of continuously polling.
- Subagents created with one step now receive that step without additional framing. Shell previews preserve actual `&&`/`||` operators and display directory changes as written.
- The agent performs narrower, final verification for requested work rather than repeatedly checking between edits, and reports the check and result in its response.
- Interrupting with queued input backgrounds a running bash command or eval cell instead of cancelling it; `interruptMode: wait` follows the same behavior. Quitting preserves visible output in terminal history, and pasting followed immediately by Enter submits the pasted text.
- The model picker uses the full terminal width, and the UI provides clearer live tool-call status, model/effort controls, and cross-instance session titles.
- `/wt` now identifies ovnfs checkouts explicitly, and `--offline` keeps routing, image descriptions, and related auxiliary operations on the active provider.
- Selective commits preserve the drafted contents and Git filtering for large, binary, and non-text files, while avoiding overwrites when the file changed concurrently.
- The daemon and package now use less idle memory by loading catalogs, browser relay support, and prompt perturbation data only when needed.
- The prompt bubble’s Edit & resend button now stops the current response, discards queued input, and rewinds the transcript to before the selected prompt.
- The eval `commit` draft exposes its record as the synchronous `details()` method instead of a `details` field.
- Rewinding (Esc Esc, `/branch`/`/rewind`, a turn's Edit and Retry) branches into a new session again instead of moving within the current one; the session you left stays unchanged and the toast's Undo resumes it.
- Model hub search prepares its index between input turns and shares fuzzy matches with the provider sidebar.
- ovnfs checkout guidance now has agents commit in the checkout and `land` the commits (`--rebase` when the branch moved, `--markers` on conflicts), keeping `apply` for when you want uncommitted edits.
- Streaming text and tool progress no longer repaint unchanged status-bar content.
- Reduced repeated model lookups during catalog discovery and model-role selection.
- Startup can resolve `--model @role` and `--model pi/role` without composing the full catalog when the role names an available provider/model.
- The terminal welcome animation now waits until the composer is ready for input.
- The working terminal title now updates four times per second by default; an explicit spinner interval still controls both the title and the TUI.
- Waiting on unchanged background jobs no longer polls for progress; the wait card's visible elapsed clocks continue to run.
- `/model` opens faster after the session's model picker has warmed up.
- Reduced CLI bootstrap work by loading session construction, the Cursor execution bridge, peer mesh, and persisted-agent support when needed.
- Opening a full model catalog on subsequent launches reuses unchanged catalog data instead of rebuilding it.
- The ask dialog submits with questions left unanswered instead of reopening them; an unchecked multi-select could previously trap Enter between questions, and collab guests now get Next on a multi-select before checking anything.
- `ask` forms no longer block Submit on `required`, `pattern`, `min`/`max` and similar rules: broken answers are flagged as you type and still sent, so you can reply to the question instead of satisfying it.
- `--continue` (and auto-resume) now resumes the newest session that no other running omp process has open, instead of starting a new session when the most recent one is open elsewhere.

##### **Fixed**
- Fixed image handling across model switches: vision models receive images, text-only models receive reusable descriptions, and compaction, branching, resumes, and advisor reviews preserve the appropriate representation.
- Fixed numerous Tern and terminal UI regressions, including missing attachment thumbnails and icons, media viewers, prompt-cache details, ask/approval controls, autocomplete placement, key hints, symbol presets, tight layout, subagent navigation, draft selection, clipboard input, and copy/expand behavior.
- Fixed submission and interaction failures so failed submissions restore the draft instead of exiting, queued input and attachments are not lost or misapplied, pending approvals can be edited safely, and keyboard and pointer actions work across forms and views.
- Fixed plan-mode cleanup, interruption notes, model/thinking restoration, automatic compaction fallbacks, and resume behavior so stale planning or reasoning instructions are not sent after the mode ends and oversized handoffs do not repeat indefinitely.
- Fixed model selection and routing across enabled-model scopes, presets, provider order, ACP sessions, session restore, upstream pins, and auto-thinking transitions. Model catalogs now retain extended context metadata and refresh appropriately in long-running sessions.
- Improved provider and authentication resilience: restricted subagents and `omp usage` identify OAuth accounts limited by usage or organization policy; MCP OAuth can request missing scopes and retry after approval; strict and newer MCP handshake variants connect successfully; and OpenRouter credit-limit responses retry after the provider's requested delay.
- Fixed `/usage` synchronization in npm installs and when the statistics database is temporarily locked, while retaining available history. Fixed `/fast` to report when the selected model does not support service tiers.
- Fixed extension, plugin, and SDK compatibility issues, including host-package resolution, Claude plugin variables and tool mappings, project-scoped discovery, `--no-extensions` isolation, and importing the published SDK from npm.
- Fixed language-server startup, timeout, duplicate-process, diagnostics, TypeScript resolution, and file-watch behavior, including safer handling of inotify limits and linked worktrees or submodules.
- Fixed shell compatibility and state isolation across macOS and other platforms, including `set -e`, working-directory changes, process IDs, ACLs, timestamps, `uptime`, `top`, `ps`, `find`, `sed`, `grep`, and removal of iCloud placeholder folders.
- Fixed tool and file-operation issues involving heredocs, `ask` prefilled HTML-like text, AST searches and edits across symlinks and multiple targets, Magic Edit retries and syntax checks, selective commits, binary content, and format-on-write.
- Fixed MCP and browser behavior, including streamable HTTP handshakes, 403 scope authorization, browser downloads on Windows, media reads, SDK session settings, and browser API validation.
- Fixed prompt, transcript, and context correctness issues, including context-token accounting, signed-thinking prompt caches, OpenAI Responses tool results, TTSR interruptions, collab titles, archive/session history, background-job outcomes, and advisor truncation.
- Fixed safety and control-flow issues: refused or pending tool calls are not replayed on retries, selective commits do not modify HEAD or staging when the index is locked, models no longer commit without being asked, and failed commands provide accurate state and error information.
- Improved diagnostics for provider failures, model discovery, truncated search results, language-server timeouts, and shell resets so errors identify the relevant command, provider, executable, request, or next action.
- Sloppy edits now recover common file-header typos and unambiguous update-only patch hunks instead of asking the model to resend an edit that already names its target.
- A broadcast from the main agent now interrupts its waiting subagents: it reaches them as a parent steer (or interrupt) instead of sitting queued until their current `wait` window elapses. Broadcasts between peers still queue without interrupting.
- Fixed the shared mnemopi embedding server and local tiny-model workers staying loaded for as long as any session that used them stays open; they now unload 15 minutes after their last request ([#20452](https://github.com/can1357/oh-my-pi/issues/20452))
- LSP `idleTimeoutMs` now shuts down idle language servers even while other processes keep changing files in the workspace; forwarded watched-file changes no longer count as activity ([#20451](https://github.com/can1357/oh-my-pi/issues/20451)).
- Opening `/model` reuses fresh provider catalogs instead of fetching them again. F5 still forces a provider refresh.
- Restored the composer's `->` / `=>` queue shorthand display: typing the prefix opens a dim `Queueing ➤` header line again, sequential list markers (`1.`, `2.`, …) are highlighted, and Tern keeps the dimmed prefix inline.

##### **Removed**
- Removed `fileToUri`, `uriToFile`, and `EquivalentUriMap` from `@oh-my-pi/pi-coding-agent/lsp/utils`; import them from `@oh-my-pi/pi-coding-agent/lsp/uri` instead.
- Hindsight forks now retain only turns added by the fork, rather than the inherited parent transcript.

#### Module: `@oh-my-pi/natives`

##### **Breaking Changes**
- Removed the `watch` and `HEAD_WATCH_INTERVAL_MS` exports from `@oh-my-pi/pi-natives/vcs`; reread repository state when needed instead.

##### **Added**
- Added `@oh-my-pi/pi-natives/file-poll` with `pollFile(file, onChange, intervalMs)` for detecting file metadata changes, including atomic saves and symlink retargets.
- Added `truncateToTokens(input, maxTokens)` for safely truncating text to a token budget without splitting UTF-16 surrogate pairs.
- Added `repairHeredocContinuations(script)` to repair supported shell here-document continuations.
- Added `commitReconciled()` for publishing private-index commits safely when the shared index is locked.
- Added transcript analysis APIs—`transcriptCalls()`, `transcriptGrep()`, `transcriptStats()`, and `transcriptMessages()`—for inspecting tool calls, reasoning, message content, matches, and call statistics across session transcripts.

##### **Changed**
- OAuth callback handling now polls for callbacks at regular intervals instead of relying on directory watching.
- Improved `tail -f` reliability for moved files, symlinks, network drives, and file-watcher failures by combining event-driven updates with polling fallback.
- Persistent shell sessions no longer carry `set -e` into subsequent commands; other shell options continue to persist.
- `ShellRunResult` now reports whether a command changed the working directory (`movedCwd`) or left errexit enabled (`errexit`).

##### **Fixed**
- Fixed PTY sessions and child-process cleanup consuming native blocking-pool threads, which could prevent new terminals and other blocking operations from starting after enough terminals were open.
- Fixed the Linux shell `open` command creating an excessive D-Bus thread pool on first use.
- Fixed Windows Chromium and Electron captures and accessibility trees incorrectly reporting fully covered windows as current when covered by popup, tool, or click-through windows.
- Fixed standalone binaries failing to start when the natives directory was read-only or owned by another user despite already containing the extracted addon.

#### Module: `@oh-my-pi/tui`

##### **Added**
- Added `@oh-my-pi/pi-tui`, a terminal UI with a unified Tern Surface Protocol node tree, native and terminal rendering, reactive signals, compiler-free JSX, role-based painters and widgets, terminal input and capability support, multiplexer and image handling, resize policies, notifications, Markdown and text utilities, themes, and terminal testing utilities.
- Added checkout event support to TSP connections and hosts.
- Added `label` to editor terminal decoration ranges: replacement text drawn in place of a range on rows where it fits and the caret is outside it.

##### **Changed**
- Hosts now report when the terminal displays the checkout itself through `checkoutShown`.
- Theme files are polled for changes, keeping live reload working when editors replace files during save.
- Terminal animations now skip unchanged frames and share redraws with streaming content; shimmer motion runs at 20 fps.

##### **Fixed**
- Fixed streaming Tern content being unnecessarily redrawn as newly inserted when content above it changes.
- Fixed keyboard events used to open a page from being delivered to the newly opened page as well.
- Fixed detection of LaTeX blocks beginning with `\begin`.
- Fixed Cmd+A selection in terminal-forwarded editors and inputs so typing, deletion, and paste replace the selected text.
- Fixed native overlays losing alignment with their anchored fields when the fields move or share local keys.
- Fixed native menu and tree interactions being delivered to the wrong control or branch, and prevented clicks behind modal sheets from moving focus outside the modal.
- Fixed terminal-row modal sheets allowing interaction with the content behind them, incorrect click and hover targets after scrolling, and mouse settings not being restored after closing fullscreen views.
- Fixed terminal replies leaking into the shell prompt after returning from a native session, including after fatal errors.
- Improved handling of large Tern transcript redraws when resuming sessions or returning from a subagent view.

#### Module: `@oh-my-pi/utils`

##### **Fixed**
- Fatal interactive errors now display a concise cause and the path to the full log after terminal cleanup, while piped stderr continues to include the stack trace.
- Fixed HTML parsing so <textarea> and <title> content is treated as text, preserving literal angle-bracket content while still decoding entities.
- Child processes created by ptree without an explicit environment now inherit the current Bun environment, including values loaded from .env files after startup, on all platforms.

##### **Removed**
- Removed the public getProviderInFlightRoot() API; provider in-flight limits no longer rely on a lease directory.

#### Module: `@oh-my-pi/wire`

##### **Added**
- Added a TSP checkout event to indicate when a pane displays its checkout view.
- Added a waiting state for agent tray cards when an agent is running but waiting on its own agents or jobs.
- Extended the TSP toggle event to support the open state used by menus and selectable controls, including the selected item ID when available.

---

### 🚀 Release `v19.2.1` (2026-11-25)

#### Module: `@oh-my-pi/agent`

##### **Added**
- Added `Agent.peekDeliveringMessages(queue?)` for queued input on its way into the next request that the transcript has not recorded yet; queue listeners hear when it lands.
- Added `Agent.continue(signal, { queuedOnly: true })` to start an idle turn using queued input without making a separate model call for the current context.

##### **Changed**
- Debug logs now time the wait between dequeuing input and the model request that carries it, by phase.

#### Module: `@oh-my-pi/ai`

##### **Added**
- Fast-tier requests now prefer eligible credentials, including Codex plans with Ultrafast, Claude accounts with fast mode, and stored or environment API keys. Eligible accounts continue serving on paid overage and within their reserve, while normal load balancing resumes when the requested tier is unavailable or refused.

##### **Changed**
- Embeddings, transcription, and video errors now present upstream error messages clearly when available instead of exposing raw JSON response bodies.

##### **Fixed**
- Fixed Codex requests incorrectly sending a service tier to accounts whose plans do not support it.
- Successful OAuth token refreshes now restore normal account selection after a temporary refresh outage.

#### Module: `@oh-my-pi/catalog`

##### **Fixed**
- Fixed Codex service tiers, such as Ultrafast, being hidden for accounts that support them when the first logged-in account has a plan that does not.

#### Module: `@oh-my-pi/coding-agent`

##### **Breaking Changes**
- Removed several internal utility exports from the coding-agent package. Import `errorMessage` from `@oh-my-pi/pi-utils/type-guards`, `flattenLine` from `@oh-my-pi/pi-tui/text/sanitize`, and `fuzzyHits` from `@oh-my-pi/pi-coding-agent/utils/fuzzy`; import `stripInlineMarkdown` from `plan-mode/plan-toc`.

##### **Added**
- Background processes started by the bash tool are now detected when the agent stops, allowing them to be registered as services or terminated; background jobs using `&` are cleaned up when the session ends. Configure this behavior with `bash.reapBackground` (RPC mode does not reap processes).
- Added the `o2ctl services` shell commands for adopting an existing process as a named service, listing services, and stopping services.
- Agents can change their own model or a live child agent's model through the `agent://<id>/model` interface, including permitted user-tagged models, and adjust reasoning effort through `agent://<id>/effort` or a model suffix.
- In Tern, pasted-image attachments can be opened in the image annotator; completing annotation replaces the attachment with the edited image.
- Added `archive.transcript(id, { detail, budget, turns })` for rendering compacted, budget-limited views of previous evaluation sessions, with controls for transcript detail and turn ranges.

##### **Changed**
- Session identifiers and session-file paths are now available to all commands run within a session, including evaluation shell commands, `!` commands, `/loop` conditions, and autoresearch runs.
- Isolated subagent and `/wt` ovnfs checkouts now record the session that created or moved into them, and `ovnfs ls` displays that session after the supporting daemon is restarted.
- `/fast` and `/fast ultra` automatically select an eligible account or stored API key, fall back to other accounts at standard speed when limits are reached, and resume using the fast account when it recovers. Refused fast-mode requests no longer disable `/fast` when another eligible credential remains available.
- `history://<id>` now uses the enhanced transcript view with numbered turns, grouped consecutive reads and searches, and `budget`, `detail`, and `turns` query parameters.
- Tern's agent tray now shows running and queued agents before completed agents, with each group ordered by spawn time.

##### **Fixed**
- A queued or steered message keeps its queue pill until it appears in the transcript, instead of vanishing while its request is still being prepared.
- Fixed LSP diagnostics failing to load when imported before the LSP tool.
- Model lookups now reflect catalog changes from an extension provider’s OAuth login, including in mirrored registries.
- Tern browser actions now report the last observed reason a target was not actionable and discard target coordinates received after the deadline.
- Fixed checkout and workspace detection for paths inside directories whose names begin with `..`, so scoped settings, plugin roots, and folder restrictions apply correctly.
- Fixed broadcasts arriving while a subagent is finishing so they no longer replace the subagent's final report.
- On Linux, bash `time -l` and `time -v` now report the measured program's peak memory usage rather than the agent process's usage.
- Fixed zsh scripts rendered in the pseudo shell so shell syntax is displayed correctly instead of replacement characters.
- Fixed ACP session loading and resuming for saved Copilot 1M models during background model-catalog refreshes.
- Fixed Tern browser actions that ran out of time mid-wait reporting a transport timeout instead of why the element was not actionable (disabled, covered, moving).
- Fixed extension OAuth catalog modifiers (`oauth.modifyModels`) not rerunning on a model-catalog refresh when `models.yml` is unchanged or missing, so a login no longer leaves other providers' models unmodified until restart.
- Fixed `tui.colorfulMarkdown: false` and `tui.renderMermaid: false` so they apply consistently to assistant replies, thinking, user prompts, extension messages, summaries, and tool output.
- Fixed rules supplied by extensions in configuration overlays from disappearing when the system prompt is rebuilt.
- Fixed idle follow-ups becoming stuck after extension messages or compaction summaries.
- Fixed resuming goals whose token budget is exhausted so they remain budget-limited, and prevented incomplete-goal reminders from asking the agent to continue while budget-limited.
- Assistant replies show SVG fences and HTML image and page embeds inline again on terminals that support graphics ([#20508](https://github.com/can1357/oh-my-pi/issues/20508)).

#### Module: `@oh-my-pi/natives`

##### **Added**
- Added `Shell.heldProcesses()` to inspect all live external processes held by a shell session, including background and `nohup` jobs, with their `nohup` status.
- Added process utilities for finding processes by inherited environment variables, inspecting process details and output files, and terminating process families while preserving `nohup` processes when requested.
- Added an in-process Perl 5.34 shell builtin with core language and regex support, common command-line options and modules, and shell-integrated file and command I/O, including support for `scheme://` paths and other shell builtins.

##### **Fixed**
- Fixed timed-out, cancelled, or terminated shell and PTY commands leaving descendant processes running, including descendants in separate process groups or sessions.
- Fixed cancelled filesystem searches continuing in the background and consuming CPU or blocking subsequent filesystem operations when multiple searches ran concurrently.

#### Module: `@oh-my-pi/tui`

##### **Breaking Changes**
- Removed the public `oneLine` export from `@oh-my-pi/pi-tui/term/painters/picker`; use `flattenLine` from `@oh-my-pi/pi-tui/text/sanitize` instead.

##### **Added**
- Added the `change` UI event for annotated images, delivered to the node’s `onChange` handler without an associated item.

##### **Fixed**
- Panes in a background Tern tab no longer log frame-acknowledgment stall warnings.

#### Module: `@oh-my-pi/utils`

##### **Added**
- Added path utilities for checking whether a path exists and whether it is lexically contained within another path without resolving symlinks.
- Added `errorMessage()` to `@oh-my-pi/pi-utils/type-guards` for retrieving message text from thrown values.
- Added `Laps` for timing the phases of a multi-step async path as one log record.

##### **Fixed**
- Fixed path containment checks for files and directories whose names begin with `..`.

#### Module: `@oh-my-pi/wire`

##### **Added**
- Added the TSP `annotate` image action, including its `change` event for delivering the annotated picture.
- Added shared collab link support for generating, formatting, parsing, and normalizing relay-based collaboration links.

---

### 🚀 Release `v19.3.0` (2026-11-29)

#### Module: `@oh-my-pi/agent`

##### **Added**
- Added `Agent.inheritToolDescriptions()` and `Agent.normalizedTools()` so forked agents can reuse their parent’s prompt cache when tool descriptions differ only in wording.
- Added `CompactionSettings.summaryMaxTokens` to control the output token budget for regular compaction summaries. Compaction preserves history that fits alongside the previous summary and the requested output budget ([#18688](https://github.com/can1357/oh-my-pi/issues/18688)).

##### **Changed**
- Capped the default reserve-based compaction threshold at 690,000 tokens for large context windows. Explicit percentage and fixed thresholds, as well as `baseWindowTokens` overrides, remain uncapped.

##### **Fixed**
- Turn-end hooks can now identify calls that did not name a tool through `AgentTurnEndContext.unresolvedToolCallIds` ([#10876](https://github.com/can1357/oh-my-pi/issues/10876)).
- `generateHandoffFromContext` now sets an output limit so handoffs cannot stream indefinitely on servers without their own limit. Handoffs that reach the limit without finishing report an incomplete-output error ([#18031](https://github.com/can1357/oh-my-pi/issues/18031)).
- Reduced authentication-gateway request sizes by excluding internal host state from tool definitions.
- OpenTelemetry chat spans now report the model that actually served the response.
- Fixed shake recovery increasing context size by replacing tool results that were smaller than the replacement text ([#7204](https://github.com/can1357/oh-my-pi/issues/7204)).
- Fixed context token counts used by the status line and compaction to include `$` Python output, `@file` mentions, and terminal images from `!` commands, while excluding `!!` output that is not sent to the model ([#20834](https://github.com/can1357/oh-my-pi/pull/20834) by [@sjawhar](https://github.com/sjawhar)).
- Fixed token counting failing on stored custom messages whose content is neither text nor content blocks ([#20834](https://github.com/can1357/oh-my-pi/pull/20834) by [@sjawhar](https://github.com/sjawhar)).
- Compaction now stops in-flight summary requests and avoids sending new ones after cancellation or failure, including during split-turn compaction ([#20713](https://github.com/can1357/oh-my-pi/pull/20713) by [@sjawhar](https://github.com/sjawhar), [#20887](https://github.com/can1357/oh-my-pi/pull/20887) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/ai`

##### **Breaking Changes**
- Removed `KnownProvider` and `OAuthProvider`. Use `Provider` and `OAuthProviderId`, respectively; provider IDs are plain strings.
- Rename OpenAI `promptCache.breakpoint` from `latest-stable-message` to `message-boundaries` in your configuration. Explicit caching now marks the leading instructions, each user message, and each consecutive group of tool outputs so later requests can reuse cached prefixes. Nested gateway cache markers are rejected ([#12880](https://github.com/can1357/oh-my-pi/pull/12880) by [@ZenAlexa](https://github.com/ZenAlexa)).
- Import the `SPEECH_FORMATS` value from `@oh-my-pi/pi-catalog/types`. The `SpeechFormat` type is still exported by this package ([#19183](https://github.com/can1357/oh-my-pi/pull/19183) by [@Xytronix](https://github.com/Xytronix)).

##### **Added**
- Added encryption at rest for SQLite credentials, backed by the OS credential vault. Set `encrypt: true` on `SqliteAuthCredentialStore.open()` or `.unlock()` to enable it, or `encrypt: false` to decrypt existing credentials and stop using the vault. The `"auto"` mode preserves an existing store’s mode and encrypts a new store only if the vault is available without prompting. Local `agent.db` uses `"auto"` unless overridden by `auth.encrypt` or `OMP_AUTH_ENCRYPT`. macOS builds without a Team ID signature do not access the vault.
- `omp usage` now reports Venice USD and DIEM balances, available bundled credits, and the DIEM epoch reset with a regular API key ([#20701](https://github.com/can1357/oh-my-pi/pull/20701) by [@dagurval](https://github.com/dagurval)).
- Added xAI speech-to-text transcription (`xai-stt`), including through the authentication gateway ([#19184](https://github.com/can1357/oh-my-pi/pull/19184) by [@Xytronix](https://github.com/Xytronix)).
- Mock provider responses can set `upstreamModel` to report a serving model different from the one requested ([#20466](https://github.com/can1357/oh-my-pi/pull/20466) by [@byhow](https://github.com/byhow)).
- Devin models now support the `priority` service tier for faster inference at the corresponding priority price.
- `synthesizeSpeech` uses the model’s configured voice when none is requested. Use `speechModelSupportsFormat` to check which audio formats a model supports via `Model.speechFormats` ([#19183](https://github.com/can1357/oh-my-pi/pull/19183) by [@Xytronix](https://github.com/Xytronix)).
- Added `kimi-code-global` support for streaming and quota reporting through Kimi Code’s global region ([#15889](https://github.com/can1357/oh-my-pi/pull/15889) by [@z80dev](https://github.com/z80dev), [#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care)).
- Added the `onDiscardedAttempt` stream callback to track attempts discarded during safe retries that may still incur charges. Attempts with neither token usage nor charges are omitted ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw)).
- Factory Droid now supports `xhigh` thinking on Gemini models that offer it, such as Gemini 4 Neon ([#19841](https://github.com/can1357/oh-my-pi/issues/19841)).
- Set `PI_ANTHROPIC_OAUTH_CALLBACK_PORT` to override the Anthropic OAuth callback port. The default is `54545`; use `0` to select a free port automatically ([#14135](https://github.com/can1357/oh-my-pi/issues/14135)).
- Added the `sign-out` provider hook and `OAuthApi.signOut`. Removing a login now runs the provider’s hook to clear secrets stored outside the credential store and revoke the OAuth grant.

##### **Changed**
- GitHub Copilot now distinguishes AI-credit billing from premium-request billing. Claude and GPT replies record server-reported AI-credit charges and their token-type breakdown in `usage.aiu`, or set `usage.aiuMissing` when no charge was reported. AI-credit accounts show “AI Credits” in quota reports and omit `usage.premiumRequests` estimates; request-billed accounts retain their existing reporting, and accounts with unknown billing still retain the estimate ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw), [#20807](https://github.com/can1357/oh-my-pi/pull/20807) by [@wapenshaw](https://github.com/wapenshaw)).
- GitHub Copilot’s `gpt-6.2-sol` now defaults to detailed reasoning summaries to avoid blank summaries. Explicit settings still take precedence ([#20804](https://github.com/can1357/oh-my-pi/pull/20804) by [@wapenshaw](https://github.com/wapenshaw)).
- xAI text-to-speech now supports configurable playback speed, PCM output, and inputs up to 60,000 characters.
- The tool-call loop guard now catches repeated calls that differ only in numeric arguments when the assistant repeats its text, without interrupting pagination or work across distinct file paths ([#13426](https://github.com/can1357/oh-my-pi/pull/13426) by [@nick-maderight](https://github.com/nick-maderight)).

##### **Fixed**
- Codex accounts with only a weekly quota are no longer deprioritized by the 85% short-window usage guard ([#20958](https://github.com/can1357/oh-my-pi/issues/20958)).
- Codex now fires `after_provider_response` for extensions, providing SSE response metadata and one upgrade notification per WebSocket connection ([#20952](https://github.com/can1357/oh-my-pi/issues/20952)).
- OpenAI Responses retries after an empty completion keep their original provider session without restoring it for subsequent turns after a model switch ([#20858](https://github.com/can1357/oh-my-pi/pull/20858) by [@JustasMasiulis](https://github.com/JustasMasiulis)).
- Fixed DeepSeek requests failing after a tool result quoted reserved chat-template tokens ([#20832](https://github.com/can1357/oh-my-pi/pull/20832) by [@dany-on-demand](https://github.com/dany-on-demand)).
- Usage checks no longer send private gateway credentials to a built-in provider’s public quota service.
- Authentication-gateway (`pi-native`) requests no longer send unsupported options, including `providerOptions`, `cwd`, and fallback-credit replay bodies.
- Speech synthesis now raises `ProviderHttpError` if a successful HTTP response contains JSON instead of audio, using the reported error status or `502` if none is provided ([#19183](https://github.com/can1357/oh-my-pi/pull/19183) by [@Xytronix](https://github.com/Xytronix)).
- `omp usage` now reports Kimi Code plan limits for API-key-only logins, including global-region keys ([#12405](https://github.com/can1357/oh-my-pi/pull/12405) by [@evanmaranzano](https://github.com/evanmaranzano), [#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care)).
- Signing back in to an MCP OAuth server now clears the disabled credential left by a failed refresh ([#20627](https://github.com/can1357/oh-my-pi/issues/20627)).
- Fixed GitHub Copilot Claude replies being replaced by a cached-data-not-found placeholder ([#20678](https://github.com/can1357/oh-my-pi/issues/20678)).
- `/session pin` now preserves the selected account even when automatic account selection is already in progress ([#20634](https://github.com/can1357/oh-my-pi/issues/20634), [#20638](https://github.com/can1357/oh-my-pi/pull/20638) by [@roboomp](https://github.com/roboomp)).
- OpenAI Responses and Codex now record provider-reported `input_transformations` on the message ([#19721](https://github.com/can1357/oh-my-pi/issues/19721)).
- Vertex AI API-key requests now honor `GOOGLE_CLOUD_PROJECT`, allowing access to models published only in the global location ([#18827](https://github.com/can1357/oh-my-pi/issues/18827)).
- Fixed OAuth login on Android and Termux when the app cannot enumerate network interfaces ([#16127](https://github.com/can1357/oh-my-pi/issues/16127)).
- Anthropic streaming rate limits now report HTTP `429` even after text has started streaming. Overload errors before output report `529` ([#20835](https://github.com/can1357/oh-my-pi/pull/20835) by [@sjawhar](https://github.com/sjawhar)).
- The tool-call loop guard now stops repeated turns that call only nonexistent tools, even when the tool names or arguments vary ([#10876](https://github.com/can1357/oh-my-pi/issues/10876)).
- OpenCode Zen free models now show an explanation and point to `/model` instead of rejecting and disabling stored keys. Those keys remain usable for paid models ([#12306](https://github.com/can1357/oh-my-pi/issues/12306)).
- Fixed Anthropic rejecting follow-up requests after an interrupted Claude turn replayed unsigned reasoning as plain text ([#19740](https://github.com/can1357/oh-my-pi/issues/19740)).
- Authentication-gateway requests now honor configured `Authorization` headers regardless of capitalization and fall back to the API key if the header is empty or absent ([#20472](https://github.com/can1357/oh-my-pi/pull/20472) by [@enieuwy](https://github.com/enieuwy)).
- Inference requests canceled while their bodies are being prepared are no longer sent.
- Reasoning-loop detection now handles Chinese, Japanese, Thai, and other unspaced writing systems without mistaking recurring English terms for loops ([#20096](https://github.com/can1357/oh-my-pi/issues/20096)).
- Claude usage reports now label premium Team seats “Team 5x” rather than “Max 5x.”
- OpenCode Go usage limits remain visible when using first-party models such as Gemini and Jev.
- Devin sessions now switch to another stored login when the active login has exhausted its weekly quota and has no on-demand balance, instead of continuing to fail requests ([#20524](https://github.com/can1357/oh-my-pi/pull/20524) by [@will-bogusz](https://github.com/will-bogusz)).

##### **Removed**
- Removed the paused Google Antigravity provider (`google-antigravity`) and the Gemini CLI Cloud Code Assist transport (`google-gemini-cli`). Gemini remains available through a Gemini API key or Vertex AI.

#### Module: `@oh-my-pi/catalog`

##### **Breaking Changes**
- Provider IDs are now plain strings. Removed `KnownProvider` and the generated `compat/auth-ids` and `compat/provider-ids` modules, including `AuthProviderId` and `LoginProviderId`.
- Moonshot Open Platform now accepts only `MOONSHOT_API_KEY`. Move Moonshot keys stored in `KIMI_API_KEY` to `MOONSHOT_API_KEY`; `KIMI_API_KEY` now resolves to Kimi Code for model discovery, requests, and usage checks ([#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care), [#12405](https://github.com/can1357/oh-my-pi/pull/12405) by [@evanmaranzano](https://github.com/evanmaranzano), [#960](https://github.com/can1357/oh-my-pi/pull/960) by [@tsubus](https://github.com/tsubus)).
- Import `SPEECH_FORMATS` and `SpeechFormat` from `@oh-my-pi/catalog` instead of `@oh-my-pi/pi-ai`. Speech models now expose their default voice through `Model.voice` and their output audio formats through `Model.speechFormats` ([#19183](https://github.com/can1357/oh-my-pi/pull/19183) by [@Xytronix](https://github.com/Xytronix)).
- Removed unused public compatibility, model-ID, host, and utility exports.

##### **Added**
- Added `neutralizeDeepseekSpecialTokens` (`neutralize-deepseek-special-tokens`) to neutralize DeepSeek special tokens, enabled by default for DeepSeek-class models on Chat Completions ([#20832](https://github.com/can1357/oh-my-pi/pull/20832) by [@dany-on-demand](https://github.com/dany-on-demand)).
- Added GitHub Copilot account discovery via `discoverGitHubCopilotAccount`, which returns the account endpoint and token-based billing mode. The `wire/github-copilot` API also exposes `readCopilotTokenBilling`, `rememberCopilotTokenBilling`, `resolveCopilotTokenBilling`, and `ParsedGitHubCopilotApiKey.tokenBasedBilling` ([#20807](https://github.com/can1357/oh-my-pi/pull/20807) by [@wapenshaw](https://github.com/wapenshaw)).
- Added ArkaneCloud with `/login arkanecloud`, `ARKANECLOUD_API_KEY` authentication, and live model and pricing discovery for each API key ([#20506](https://github.com/can1357/oh-my-pi/pull/20506) by [@Randyopo](https://github.com/Randyopo)).
- Added SuperGrok speech-to-text through `xai-oauth/grok-voice-transcribe-2.0` and the new `xai-stt` runner API ([#19184](https://github.com/can1357/oh-my-pi/pull/19184) by [@Xytronix](https://github.com/Xytronix)).
- Added Refuseless with `/login refuseless`, `REFUSELESS_API_KEY` authentication, and live discovery of abliterated and standard open-weight models.
- Added `reasoningSummaryDefault` (`reasoning-summary-default`) to set the reasoning summary level for Responses requests when callers omit it. GitHub Copilot defaults to `detailed` for `gpt-6.2-sol` ([#20804](https://github.com/can1357/oh-my-pi/pull/20804) by [@wapenshaw](https://github.com/wapenshaw)).
- Added OpenAI’s `gpt-transcribe` speech-to-text model. It replaces `whisper-1`, `gpt-4o-transcribe`, and `gpt-4o-mini-transcribe`, which OpenAI will shut down on February 26, 2027.
- Added eight OpenRouter speech-to-text models: `openai/gpt-transcribe`, `openai/whisper-large-v3-turbo`, `nvidia/nemotron-3.5-transcribe`, `elevenlabs/scribe-v2`, `assemblyai/universal-3-6-pro`, `deepgram/nova-3`, `qwen/qwen3-asr-1.7b`, and `x-ai/grok-stt-2.0`.
- Added DeepInfra text-to-speech models `Qwen/Qwen3-TTS` and `sesame/csm-1b`.
- Added provider auth settings `connected-name` for the signed-in provider label and `active-notice` for the transcript message shown when a session starts using one of its models.
- Added `window-ms` to hook-based login refresh configuration so access tokens can renew earlier than the default 60 seconds.
- Added `device-bound` to keep logins that require a local key out of the auth broker, and `sign-out hook` to revoke credentials with the provider when a login is removed.
- Added `kimi-code-global` for the global Kimi Code deployment, with OAuth and `KIMI_CODE_GLOBAL_API_KEY` authentication. Global OAuth host overrides use `KIMI_GLOBAL_OAUTH_HOST` or `KIMI_GLOBAL_AUTH_HOST`, falling back to `KIMI_CODE_OAUTH_HOST` and `KIMI_OAUTH_HOST`. The existing `kimi-code` provider is now labeled Kimi Code (China) ([#15889](https://github.com/can1357/oh-my-pi/pull/15889) by [@z80dev](https://github.com/z80dev), [#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care)).
- Added `/login google` to save a Google AI Studio Gemini API key for the `google` provider without setting `GEMINI_API_KEY` ([#3784](https://github.com/can1357/oh-my-pi/issues/3784)).
- Added the `reports-aiu` catalog setting for providers that report AI-credit charges. For GitHub Copilot Messages and Responses, replies without a reported charge now count as unknown spend rather than zero ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw)).
- Added Factory Droid’s Gemini 4 Neon (`gemini-4-neon`, 1,048,576-token context, 1.2× input credit rate) and Gemini 4 Hydrogen (`gemini-4-hydrogen`, 1,000,000-token context, 0.6× input credit rate) when the corresponding account feature flags are enabled. Both use Google’s list pricing and support `low`, `medium`, `high`, and `xhigh` thinking, defaulting to `high` ([#19841](https://github.com/can1357/oh-my-pi/issues/19841), [#19173](https://github.com/can1357/oh-my-pi/issues/19173)).

##### **Changed**
- Large provider catalogs load faster and use less disk space after their next refresh. Existing offline snapshots remain usable.
- Seeded models remain available even when provider model exclusions would otherwise hide them.
- Dictation now defaults to `fluid-speech-pro` instead of the local `parakeet-tdt-0.6b-v3` model. Added `parakeet-tdt-0.6b-v2` as an English dictation option.
- Devin now lists lead models directly instead of Fusion lead/sidekick pairings. Use `/fast` to access the fast lane instead of selecting a separate `-fast` model.

##### **Fixed**
- Fixed QwenCloud Token Plan (`alibaba-token-plan`) models `deepseek-v4.1-flash` and `deepseek-v4.1-flash-1017` dropping attached images. Both now accept image input ([#20773](https://github.com/can1357/oh-my-pi/issues/20773)).
- Fixed understated GitHub Copilot `-1m` cost estimates: missing cache-read prices now use the base model’s rate, with the applicable 2× input multiplier for GPT long-context tiers ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20803](https://github.com/can1357/oh-my-pi/pull/20803) by [@wapenshaw](https://github.com/wapenshaw)).
- Antigravity models are now shown as included with the Google AI plan, can be selected as the cheapest configured vision fallback, and report zero cost in OTLP telemetry.
- Fixed first-attempt request failures for Claude Fable 5.1 and later on `google-vertex` ([#20765](https://github.com/can1357/oh-my-pi/issues/20765)).
- Fixed ClinePass `deepseek-v4.1-flash-1017` to offer `low`, `high`, and `max` thinking levels and honor the selected level ([#16414](https://github.com/can1357/oh-my-pi/issues/16414), [#16417](https://github.com/can1357/oh-my-pi/pull/16417) by [@jhste102lab](https://github.com/jhste102lab)).
- Fixed a startup failure for custom providers that load the OpenRouter model roster on the `openrouter` chat API. `typesafe/jev-router` is no longer misclassified as a judge model ([#15244](https://github.com/can1357/oh-my-pi/issues/15244)).

#### Module: `@oh-my-pi/coding-agent`

##### **Breaking Changes**
- `/fast`, `/ultrafast`, and `/computer` now toggle with no arguments and accept `on` or `off`. Check their state with `/session info`. `/fast ultra` still enables Ultrafast.
- Snapcompact uses one installed font for the whole transcript. If it cannot cover the content, automatic compaction and manual compaction without a specified method try the next configured method; inline content stays text. The `silver16-bw` layout is now `cjk16-bw`.
- The `bash` tool and eval `sh` helper no longer accept `cwd`. Commands start in the session directory; use `cd <path> && …` to run them elsewhere.
- Use `providers.fetch: local` in place of `native`, `trafilatura`, or `lynx`.
- RPC and SDK `logout` no longer accept `disconnect`. Logout revokes the credential when the provider supports revocation.
- omp no longer imports other agents’ user configuration automatically. The first launch offers to migrate previously inherited settings to `~/.omp/agent`. Project discovery is limited to supported MCP servers, skills, commands, and `.claude/CLAUDE.md`; Gemini CLI, Copilot, Cursor, Windsurf, VS Code, and Cline configuration discovery was removed.
- Use `MOONSHOT_API_KEY` for Moonshot. `KIMI_API_KEY` is for mainland Kimi Code; use `KIMI_CODE_GLOBAL_API_KEY` for global Kimi Code ([#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care), [#15889](https://github.com/can1357/oh-my-pi/pull/15889) by [@z80dev](https://github.com/z80dev), [#960](https://github.com/can1357/oh-my-pi/pull/960) by [@tsubus](https://github.com/tsubus), [#12405](https://github.com/can1357/oh-my-pi/pull/12405) by [@evanmaranzano](https://github.com/evanmaranzano)).
- Replace `display.hideToolActivity` with `display.toolActivity`, which supports `detailed`, `concise`, and `hidden` ([#2785](https://github.com/can1357/oh-my-pi/issues/2785)).

##### **Added**
- **Startup and recovery:** Start with a saved model preset for one run using `--preset <name>`. Control early composer rendering with `--prepaint=on|off|force`. Compatible terminals can restore open sessions through OSC 7577 ([#20306](https://github.com/can1357/oh-my-pi/pull/20306) by [@nick-maderight](https://github.com/nick-maderight)).
- **Terminal:** Opt in to fullscreen with `tui.screen: fullscreen` for scrollback search, prompt navigation, and text selection. Press Esc to hide streaming command output without interrupting the turn, or choose “Insert as editable text” when pasting a large block ([#17954](https://github.com/can1357/oh-my-pi/issues/17954), [#2040](https://github.com/can1357/oh-my-pi/issues/2040), [#2103](https://github.com/can1357/oh-my-pi/pull/2103) by [@shoucandanghehe](https://github.com/shoucandanghehe), [#20766](https://github.com/can1357/oh-my-pi/pull/20766) by [@camjac251](https://github.com/camjac251), [#17037](https://github.com/can1357/oh-my-pi/issues/17037)).
- **Display:** `tui.showLinkUrl` can hide the printed URL after a named terminal hyperlink. `statusLine.segmentOptions.model` controls the provider label, model name or ID, and maximum label length. `completion.notify` alerts the terminal when a plan is ready for approval ([#13162](https://github.com/can1357/oh-my-pi/pull/13162) by [@pavel-kalmykov](https://github.com/pavel-kalmykov), [#20559](https://github.com/can1357/oh-my-pi/pull/20559) by [@Xytronix](https://github.com/Xytronix), [#7724](https://github.com/can1357/oh-my-pi/issues/7724)).
- **Credentials:** Encrypt stored credentials with `auth.encrypt` or `OMP_AUTH_ENCRYPT`, using the OS credential vault where available. Manage the master key with `omp auth key`.
- **Providers:** Added `kimi-code-global` for accounts outside mainland China, with regional login, API keys, quota reporting, and web search. Copilot AI credits now appear in session status, usage views, RPC statistics, and related scan and retry usage ([#15889](https://github.com/can1357/oh-my-pi/pull/15889) by [@z80dev](https://github.com/z80dev), [#960](https://github.com/can1357/oh-my-pi/pull/960) by [@tsubus](https://github.com/tsubus), [#12405](https://github.com/can1357/oh-my-pi/pull/12405) by [@evanmaranzano](https://github.com/evanmaranzano), [#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care), [#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw)).
- **Voice:** Added xAI transcription, including `xai-oauth/grok-voice-transcribe-2.0`; local English dictation with `local/parakeet-tdt-0.6b-v2`; and 17 Codex live voices. Configure speech output formats with `models.yml` `voice` and `speechFormats`, and cloud playback with `speech.cloud` ([#19184](https://github.com/can1357/oh-my-pi/pull/19184) by [@Xytronix](https://github.com/Xytronix), [#19183](https://github.com/can1357/oh-my-pi/pull/19183) by [@Xytronix](https://github.com/Xytronix)).
- **GitLab:** The opt-in `gitlab` tool covers projects, files, issues, merge requests, discussions, search, worktrees, and CI. `mr://` resources now expose listings, cached overviews, and diff slices ([#20396](https://github.com/can1357/oh-my-pi/pull/20396) by [@asuffield](https://github.com/asuffield)).
- **Annotations and skills:** `/annotate` highlights source, selections, and diffs in ANSI terminals and Tern. Use `/skills learned` to inspect where learned skills came from and `/skills forget <name>` to remove one ([#20776](https://github.com/can1357/oh-my-pi/pull/20776) by [@anatoli-tsinovoy](https://github.com/anatoli-tsinovoy), [#2189](https://github.com/can1357/oh-my-pi/issues/2189)).
- **Routing and budgets:** Keep image questions on the active model with `images.questionRouting: active`. Set the compaction summary budget with `compaction.summaryMaxTokens`, the `find` deadline with `find.timeoutMs`, and the `wait` deadline with `wait.idleTimeout`, including unlimited waits. `codexResets.expirySalvage` controls early redemption of expiring Codex resets ([#18485](https://github.com/can1357/oh-my-pi/issues/18485), [#20029](https://github.com/can1357/oh-my-pi/issues/20029), [#18688](https://github.com/can1357/oh-my-pi/issues/18688), [#18335](https://github.com/can1357/oh-my-pi/issues/18335), [#18308](https://github.com/can1357/oh-my-pi/issues/18308)).
- **Model configuration:** Set `compat.neutralizeDeepseekSpecialTokens` per model in `models.yml`. `omp models --json` reports compatibility overrides under `compat`, with sensitive `extraBody` values redacted ([#20832](https://github.com/can1357/oh-my-pi/pull/20832) by [@dany-on-demand](https://github.com/dany-on-demand), [#17092](https://github.com/can1357/oh-my-pi/issues/17092)).
- **Extensions and RPC:** Cancel a session job with `ctx.cancelAsyncJob(id)`, validate todo updates with the backend’s `apply` hook, and track active agents and subagent models through events and task metadata. `clear_context` and `RpcClient.clearContext()` reset context without changing the transcript or session ID ([#20355](https://github.com/can1357/oh-my-pi/pull/20355) by [@Dangerboi](https://github.com/Dangerboi), [#19807](https://github.com/can1357/oh-my-pi/issues/19807), [#18033](https://github.com/can1357/oh-my-pi/issues/18033), [#16686](https://github.com/can1357/oh-my-pi/issues/16686), [#16546](https://github.com/can1357/oh-my-pi/issues/16546), [#16017](https://github.com/can1357/oh-my-pi/issues/16017)).
- **Repository discovery:** Disable automatic adoption of a lone child checkout with `git.childRepoDiscovery`.
- **Uninstall:** Use `--uninstall` (`-Uninstall` on PowerShell); add `--purge` (`-Purge`) to remove `~/.omp` too ([#3351](https://github.com/can1357/oh-my-pi/issues/3351)).

##### **Changed**
- Interactive startup reaches the composer sooner. The model picker puts primary roles first and sorts background-role models by recent use. Tool-mount and model-scope notices are off by default; restore them with `tools.commandNotices` and `startup.modelScopeNotice` ([#20643](https://github.com/can1357/oh-my-pi/pull/20643) by [@Petyok](https://github.com/Petyok)).
- Find and message peer agents across projects. Mentions show folder context and separate models, agents, sessions, Git, pull requests, issues, MCP resources, and SSH hosts.
- `/tan` uses the parent conversation as reference, stops when the tangent is done, and reports back on the next message. Subagents can run scoped checks on their own changes; the parent handles full builds and suites.
- Million-token models compact at 690,000 tokens by default. Override the threshold with `compaction.thresholdPercent`, `compaction.thresholdTokens`, or a per-model limit. Idle waits now follow the prompt-cache lifetime up to 30 minutes, instead of using a fixed four-minute window.
- Shell and search tools block accidental filesystem-root searches. Explicit shallow searches and `--allow-root`/`-allow-root` still work. `bash.gitGuard` covers more history-changing operations in shared checkouts, and Bash can load approved `.envrc` and opt-in `.env` files without `direnv`.
- URL reads keep cookies across redirects, follow meta refreshes, and use browser fallback or site-specific readers where supported. Raw reads bypass rendering.
- Local dictation defaults to Fluid Speech Pro; existing Parakeet v3 roles and fallbacks migrate automatically. Live voice uses Codex’s `gpt-live-1.1-codex`.
- Language servers shut down after 15 minutes of inactivity by default. Set `idleTimeoutMs: 0` to keep them running. Configured MCP OAuth scopes take precedence during sign-in and reauthorization ([#17477](https://github.com/can1357/oh-my-pi/issues/17477), [#7841](https://github.com/can1357/oh-my-pi/issues/7841)).
- Recovery messages show what failed and which retry or fallback worked. Account usage-limit errors are clearer ([#20770](https://github.com/can1357/oh-my-pi/pull/20770) by [@dagurval](https://github.com/dagurval), [#10733](https://github.com/can1357/oh-my-pi/issues/10733)).
- Clarified in `/settings` and the settings reference that `statusLine.separator` applies to built-in `box` and `band` composer layouts (and `top-border`/`top-band` attachments) and is ignored by other layouts ([#20890](https://github.com/can1357/oh-my-pi/pull/20890) by [@5UM-4N](https://github.com/5UM-4N)).
- Print mode (`-p`, `--mode json`) now waits for the run's background jobs and continues the session with their results before exiting, instead of cancelling them; set `async.printWake: false` to restore single-shot runs, which also keep slow `bash`/`eval` calls in the foreground ([#20971](https://github.com/can1357/oh-my-pi/issues/20971))
- MCP/extension tool mount notices (`Tool commands: added …`) are now off by default; set `tools.commandNotices: true` to show them ([#20643](https://github.com/can1357/oh-my-pi/pull/20643) by [@Petyok](https://github.com/Petyok))
- The startup `Model scope: … (Ctrl+P to cycle)` notice is now off by default; set `startup.modelScopeNotice: true` to show it
- The model picker pins only the `default`, `smol`, `slow` and `plan` role models to the top; models holding background roles (`tiny`, `memory`, `commit`, `vision`, …) sort by recent use
- Launches with `--config` draw the composer before startup finishes unless an overlay sets a setting that frame shows (`tui.screen`, theme, symbols, composer shape, vim mode, quiet startup); `PI_CONFIG_FILES` overlays that set one now skip it too
- OTLP export runs on OpenTelemetry JS SDK 3; `OTEL_TRACES_SAMPLER`, `OTEL_TRACES_SAMPLER_ARG`, `OTEL_BSP_*` and the span limit variables are no longer read (the documented `OTEL_*` variables work as before)
- On public sites, browser `tab.console()` and `tab.errors()` record from the first call on a tab (the result's `captureStartedAt` marks when), so pages cannot detect the capture; local and dev pages still record from load
- Interactive startup loads fewer modules, and reading settings or caches no longer unlocks stored credentials.
- Startup no longer blocks the event loop while scanning session folders, relay endpoints, or old logs.
- Startup loads the selected or saved model’s provider first when possible and reuses matching local catalog entries between launch and session setup.
- Interactive startup resolves more configured default models without waiting for the full catalog and discovers task agents earlier.
- The composer accepts commands sooner at startup, including in projects with large session histories.
- Fresh interactive sessions can finish loading model caches after first paint when no native judge is available and startup only needs the selected model.
- Cross-instance agent messaging now spans projects: `agent://peers` still lists this folder's instances, `agent://peers?all` lists every project's, and `agent://<pid>` reads or messages an instance in any folder; `@chat:` includes peers from every project and labels them with their folder when different
- The `@` mention palette and mention chips draw their icons from the symbol preset: Nerd Font glyphs under `nerd`, plain ASCII under `ascii`, and a single-width unicode set otherwise (themes can override the `mention.*` symbols)
- The `@` mention palette is colored: icons take their category's color, or the status of the row (running/idle/aborted agent, dirty file, open/merged/closed PR), and status badges take their tone
- Use `@chat:` to mention live peers from any project or past conversations from this project. Live peers rank first; the Chat scope replaces the separate Peers and Sessions scopes.
- A bare `@` predicts files, and typing searches every category. Before you type, Tab and Shift+Tab walk the categories as scopes (Files, Models, Chat, Git, MCP, SSH) in a scope bar over the list, and Backspace leaves the scope; once you type, Tab completes the highlighted row. In Tern what you type after the `@` goes into the scope bar's search field instead of showing in the message, the list stays open while nothing matches, and a click on a scope enters or leaves it
- Mixed mention results head each category with its icon and match count
- Role mentions now insert only the model without an explicit thinking level
- Models with 1M-class context windows (Claude extended context, GPT-6.2 Astra and Sol at 922K) auto-compact at 690K tokens by default instead of 85% of the window, cutting cache-read cost on long sessions; set `compaction.thresholdPercent`, `compaction.thresholdTokens`, or a `/models` compaction limit to compact later
- Back-to-back idle `wait` calls on jobs and services stretch their top window to the session's prompt-cache lifetime less 1m (up to 30m) instead of a fixed 4m, as reply waits already did
- Models configuration accepts `supportsPromptCacheBreakpoints` for custom OpenAI-compatible gateways ([#12880](https://github.com/can1357/oh-my-pi/pull/12880) by [@ZenAlexa](https://github.com/ZenAlexa)).
- Updated task prompt to forbid full builds or test suites mid‑flight and allow quick scoped checks
- The shell's `find`, `grep -r`, `rg`, `fd` and `ast-grep` refuse to search a filesystem root such as `/` and explain why; `find`, `rg` and `fd` still allow a shallow look (max depth 2), and `-allow-root` (`find`) or `--allow-root` searches the whole disk on purpose
- The `grep`, `glob`, `ast_grep` and `ast_edit` tools refuse a search scope that resolves to a filesystem root (`/usr/..`, `../../..`, `C:\`) and explain why; a bare `/` still means the workspace
- `/tan` agents now treat the conversation they fork from as reference only and stop after finishing your request, instead of picking up or deferring to the main agent's in-progress work
- The main agent no longer sees `/tan` dispatch notices or gets woken when a tangent finishes; with your next message it gets a short record linking the tangent's output
- Subagents may now run quick checks on their own files; only full builds and whole test suites wait for the parent agent.
- Recovered retry notices preview the saved error and show the successful fallback route ([#20770](https://github.com/can1357/oh-my-pi/pull/20770) by [@dagurval](https://github.com/dagurval)).
- Redesigned the `/live` call panel in Tern: your voice as a moving wave in the call's color, the transcript as a caption, and the call's status beside Mute and End call.
- Redesigned the composer's dictation control in Tern: while recording it shows a live wave of your voice and the time recorded beside a stop button.
- In Tern, only a click on a `/btw` note's question line points the composer at the note; clicking its answer to read or select it no longer does.
- Bash can now load approved `.envrc` files and opt-in `.env` files without requiring `direnv`, using the exact approved file contents.
- URL reading now preserves cookies across redirects, follows meta refreshes, falls back to the headless browser when plain fetching is blocked, and uses the native reader for X, YouTube, docs.rs, Discourse, and Mastodon while raw reads bypass site-specific rendering.
- Expanded `bash.gitGuard` protection in shared checkouts to cover more history-changing Git operations, including rebase, merge, pull, cherry-pick, revert, amend, and non-dry-run clean operations.
- Improved bash approval guidance by explaining which shell syntax prevents a `bash.patterns` rule from bypassing approval prompts.
- Exiting or restarting no longer flashes a "Closing session…" toast; a status appears only when closing takes longer than 3 seconds.
- Local dictation now defaults to Fluid Speech Pro (`local/fluid-speech-pro`), a further-trained Parakeet TDT 0.6B v3 that stays accurate with noise or music in the room. `local/parakeet-tdt-0.6b-v3` roles and fallback chains migrate to it automatically.
- Live voice mode now uses Codex's `gpt-live-1.1-codex` realtime model.
- Updated the local speech runtimes to sherpa-onnx 2.0.3 and Transformers.js 4.3.2; they reinstall on first use.
- Shortened and bracketed bash's notices, e.g. `[next call: cwd → …, set -e off]`, `[timeout clamped: 7200s → 3600s]`, `[backgrounded as bg_3, killed at 300s total; …]`, `[took 1.23s]`, `[exit code 3]`, `[timed out after 30s]`, `[cancelled]`; eval's notices follow suit, e.g. `[Python kernel restarted; earlier state gone]`, `[timed out after 30s; kernel interrupted, state kept]`.
- `cfg://` writes to map settings such as `modelRoles` now change only the entries they name (`null` removes one), so approval prompts and transcripts show just those entries instead of the whole map, and saving one entry keeps the others in your config.
- During `/live`, the coding agent is told that requests arrive by voice and its final message is read aloud, so it answers in speakable prose instead of tables; it is also told when the live session ends ([#20700](https://github.com/can1357/oh-my-pi/pull/20700) by [@materemias](https://github.com/materemias))
- The task tool's agent list now shows each restricted agent's tools (e.g. `scout` has no shell), and `scout` reports a requested method it cannot perform instead of silently substituting a weaker one ([#7020](https://github.com/can1357/oh-my-pi/issues/7020))
- The tool-call loop guard now also flags consecutive tool calls whose arguments drift only in numbers when the assistant's text repeats, and the loop-guard setting's description covers the wider detection. Progress-bearing arguments such as `grep`'s `skip` and file names inside shell commands stay distinct. Valid pagination and file sweeps are not interrupted ([#13426](https://github.com/can1357/oh-my-pi/pull/13426) by [@nick-maderight](https://github.com/nick-maderight))
- Moonshot no longer accepts `KIMI_API_KEY` as a fallback alias for `MOONSHOT_API_KEY`: the alias silently authenticated Moonshot and exposed Moonshot models whenever a Kimi Code key was set. `KIMI_API_KEY` now belongs to the `kimi-code` / `kimi-code-global` providers; set `MOONSHOT_API_KEY` for Moonshot ([#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care)).
- Moonshot no longer accepts `KIMI_API_KEY` as a fallback alias for `MOONSHOT_API_KEY`: the alias silently authenticated Moonshot and exposed Moonshot models whenever a Kimi Code key was set. `KIMI_API_KEY` now belongs to the `kimi-code` / `kimi-code-global` providers; set `MOONSHOT_API_KEY` for Moonshot ([#20509](https://github.com/can1357/oh-my-pi/pull/20509) by [@digi4care](https://github.com/digi4care)).
- The eval `commit` draft summary now ends Review with a scoped recovery hint (`show(path)`, then `take(path, units)` for the units your edits or commands such as a formatter produced), and Unrecorded points to `take(path, units)` for part of a file ([#20556](https://github.com/can1357/oh-my-pi/issues/20556))
- LSP servers now shut down after 15 minutes idle by default instead of staying alive for the whole session; set `idleTimeoutMs: 0` in `lsp.json` to keep them running ([#17477](https://github.com/can1357/oh-my-pi/issues/17477))
- `omp plugin disable` and the Settings → Plugins enable toggle now note that running sessions keep the plugin until they restart ([#9722](https://github.com/can1357/oh-my-pi/issues/9722))
- Status line keeps the auto indicator on an auto-resolved thinking effort (e.g. `⟳ high`) so it is distinguishable from a pinned level ([#5951](https://github.com/can1357/oh-my-pi/issues/5951))
- A configured MCP `oauth.scope` now overrides scopes advertised by the server on initial authorization and `/mcp reauth`, so you can request a narrower (or different) scope set than discovery reports ([#7841](https://github.com/can1357/oh-my-pi/issues/7841))

##### **Fixed**
- **Sessions:** Fixed stale output after restart or resume, unexpected jumps in rewind and copy, and todo updates hiding subsequent tool output. Fixed lost background-job status, subagent cleanup, and model restoration on resume ([#20964](https://github.com/can1357/oh-my-pi/issues/20964), [#20811](https://github.com/can1357/oh-my-pi/pull/20811) by [@satansdeer](https://github.com/satansdeer), [#20705](https://github.com/can1357/oh-my-pi/pull/20705) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20724](https://github.com/can1357/oh-my-pi/pull/20724) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20656](https://github.com/can1357/oh-my-pi/pull/20656) by [@loishi](https://github.com/loishi), [#20603](https://github.com/can1357/oh-my-pi/pull/20603) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20610](https://github.com/can1357/oh-my-pi/pull/20610) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20597](https://github.com/can1357/oh-my-pi/pull/20597) by [@daandden](https://github.com/daandden), [#20533](https://github.com/can1357/oh-my-pi/pull/20533) by [@g0spel](https://github.com/g0spel), [#17611](https://github.com/can1357/oh-my-pi/issues/17611), [#16448](https://github.com/can1357/oh-my-pi/issues/16448)).
- **Terminal and Tern:** Fixed focus, selection, shortcuts, and rendering across forms, pickers, overlays, plan review, and fullscreen. Images size and place correctly more often, including WebP and GIF embeds and annotated pastes. Collab hosts now show when the relay reconnects ([#20969](https://github.com/can1357/oh-my-pi/issues/20969), [#20945](https://github.com/can1357/oh-my-pi/issues/20945), [#20912](https://github.com/can1357/oh-my-pi/pull/20912) by [@thebtf](https://github.com/thebtf), [#20873](https://github.com/can1357/oh-my-pi/issues/20873), [#20791](https://github.com/can1357/oh-my-pi/pull/20791) by [@anatoli-tsinovoy](https://github.com/anatoli-tsinovoy), [#20843](https://github.com/can1357/oh-my-pi/issues/20843), [#20845](https://github.com/can1357/oh-my-pi/issues/20845), [#20842](https://github.com/can1357/oh-my-pi/issues/20842), [#20844](https://github.com/can1357/oh-my-pi/issues/20844), [#20819](https://github.com/can1357/oh-my-pi/issues/20819), [#20793](https://github.com/can1357/oh-my-pi/issues/20793), [#20123](https://github.com/can1357/oh-my-pi/issues/20123), [#17369](https://github.com/can1357/oh-my-pi/issues/17369), [#20771](https://github.com/can1357/oh-my-pi/issues/20771), [#20774](https://github.com/can1357/oh-my-pi/pull/20774) by [@C-W-Z](https://github.com/C-W-Z), [#20746](https://github.com/can1357/oh-my-pi/issues/20746), [#20731](https://github.com/can1357/oh-my-pi/issues/20731), [#20753](https://github.com/can1357/oh-my-pi/pull/20753) by [@yyydddkkk](https://github.com/yyydddkkk), [#20694](https://github.com/can1357/oh-my-pi/issues/20694), [#20681](https://github.com/can1357/oh-my-pi/issues/20681), [#20675](https://github.com/can1357/oh-my-pi/pull/20675) by [@H4vC](https://github.com/H4vC), [#20715](https://github.com/can1357/oh-my-pi/pull/20715) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20658](https://github.com/can1357/oh-my-pi/pull/20658) by [@H4vC](https://github.com/H4vC), [#20651](https://github.com/can1357/oh-my-pi/issues/20651), [#20620](https://github.com/can1357/oh-my-pi/pull/20620) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20628](https://github.com/can1357/oh-my-pi/issues/20628), [#20569](https://github.com/can1357/oh-my-pi/issues/20569), [#20576](https://github.com/can1357/oh-my-pi/pull/20576) by [@FYWinds](https://github.com/FYWinds), [#20539](https://github.com/can1357/oh-my-pi/issues/20539), [#20537](https://github.com/can1357/oh-my-pi/issues/20537), [#20552](https://github.com/can1357/oh-my-pi/issues/20552), [#20521](https://github.com/can1357/oh-my-pi/pull/20521) by [@shgew](https://github.com/shgew), [#20512](https://github.com/can1357/oh-my-pi/issues/20512), [#20503](https://github.com/can1357/oh-my-pi/pull/20503) by [@SenCha930511](https://github.com/SenCha930511), [#20642](https://github.com/can1357/oh-my-pi/pull/20642) by [@Petyok](https://github.com/Petyok), [#20548](https://github.com/can1357/oh-my-pi/issues/20548), [#20532](https://github.com/can1357/oh-my-pi/issues/20532), [#20636](https://github.com/can1357/oh-my-pi/issues/20636), [#20691](https://github.com/can1357/oh-my-pi/pull/20691) by [@Quik95](https://github.com/Quik95), [#18605](https://github.com/can1357/oh-my-pi/issues/18605), [#17411](https://github.com/can1357/oh-my-pi/issues/17411), [#16923](https://github.com/can1357/oh-my-pi/issues/16923), [#10664](https://github.com/can1357/oh-my-pi/issues/10664), [#20880](https://github.com/can1357/oh-my-pi/pull/20880) by [@brianzilla](https://github.com/brianzilla)).
- **Compaction and recovery:** Automatic compaction no longer gets in the way of plan review; failed or incomplete responses recover more reliably, and calls to nonexistent tools no longer loop ([#18031](https://github.com/can1357/oh-my-pi/issues/18031), [#10876](https://github.com/can1357/oh-my-pi/issues/10876), [#20754](https://github.com/can1357/oh-my-pi/pull/20754) by [@Waldenz](https://github.com/Waldenz), [#20662](https://github.com/can1357/oh-my-pi/issues/20662), [#15101](https://github.com/can1357/oh-my-pi/issues/15101), [#7932](https://github.com/can1357/oh-my-pi/issues/7932)).
- **Providers:** Fixed Copilot web search, OpenAI-compatible pricing and reasoning metadata, Bedrock model references, OpenRouter prompts, and model switching during streaming. Usage views now handle quota windows, authorization failures, and retry accounting more reliably ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw), [#20858](https://github.com/can1357/oh-my-pi/pull/20858) by [@JustasMasiulis](https://github.com/JustasMasiulis), [#20678](https://github.com/can1357/oh-my-pi/issues/20678), [#20701](https://github.com/can1357/oh-my-pi/pull/20701) by [@dagurval](https://github.com/dagurval), [#20581](https://github.com/can1357/oh-my-pi/issues/20581), [#18756](https://github.com/can1357/oh-my-pi/issues/18756), [#16568](https://github.com/can1357/oh-my-pi/issues/16568), [#16487](https://github.com/can1357/oh-my-pi/issues/16487), [#16081](https://github.com/can1357/oh-my-pi/issues/16081), [#15655](https://github.com/can1357/oh-my-pi/issues/15655), [#15551](https://github.com/can1357/oh-my-pi/issues/15551), [#20879](https://github.com/can1357/oh-my-pi/pull/20879) by [@Xytronix](https://github.com/Xytronix)).
- **Shell and file tools:** Improved GNU compatibility for Bash built-ins, including `grep`, `sed`, and `awk`. Fixed false approval prompts, nested-shell cleanup, and wildcard-rule freezes. File edits no longer treat truncated reads as complete; SSH fixes cover concurrent changes, symlinks, and remote notebooks ([#16631](https://github.com/can1357/oh-my-pi/pull/16631) by [@lHyperionl](https://github.com/lHyperionl), [#20591](https://github.com/can1357/oh-my-pi/issues/20591), [#20686](https://github.com/can1357/oh-my-pi/pull/20686) by [@asuffield](https://github.com/asuffield), [#20241](https://github.com/can1357/oh-my-pi/issues/20241), [#20244](https://github.com/can1357/oh-my-pi/pull/20244) by [@roboomp](https://github.com/roboomp), [#20317](https://github.com/can1357/oh-my-pi/issues/20317), [#20047](https://github.com/can1357/oh-my-pi/issues/20047), [#18855](https://github.com/can1357/oh-my-pi/issues/18855)).
- **Browser:** Fixed relay discovery, concurrent tab use, viewport emulation, and selector and storage validation, along with browser reuse and hidden windows on Windows ([#20809](https://github.com/can1357/oh-my-pi/pull/20809) by [@taibenvenuti](https://github.com/taibenvenuti), [#5397](https://github.com/can1357/oh-my-pi/issues/5397), [#5524](https://github.com/can1357/oh-my-pi/pull/5524) by [@dragonbaba](https://github.com/dragonbaba), [#18858](https://github.com/can1357/oh-my-pi/issues/18858), [#16100](https://github.com/can1357/oh-my-pi/issues/16100), [#16618](https://github.com/can1357/oh-my-pi/issues/16618)).
- **MCP and sign-in:** Fixed discovery on HTTP 415 responses, proxy TLS, OAuth reauthentication, and project-server precedence. Canceled sign-ins and revoked credentials now give clearer errors ([#20588](https://github.com/can1357/oh-my-pi/issues/20588), [#20499](https://github.com/can1357/oh-my-pi/pull/20499) by [@eggpeat](https://github.com/eggpeat), [#20627](https://github.com/can1357/oh-my-pi/issues/20627), [#18609](https://github.com/can1357/oh-my-pi/issues/18609)).
- **Extension and editor tooling:** Fixed JSX/TSX extension loading, custom editor behavior, widget restoration, and stale configuration overlays. Fixed LSP watcher crashes, diagnostics timeouts, and memory use in large trees ([#20853](https://github.com/can1357/oh-my-pi/issues/20853), [#20840](https://github.com/can1357/oh-my-pi/issues/20840), [#20725](https://github.com/can1357/oh-my-pi/issues/20725), [#20546](https://github.com/can1357/oh-my-pi/pull/20546) by [@rierek](https://github.com/rierek), [#20532](https://github.com/can1357/oh-my-pi/issues/20532), [#20517](https://github.com/can1357/oh-my-pi/issues/20517), [#20372](https://github.com/can1357/oh-my-pi/issues/20372), [#17092](https://github.com/can1357/oh-my-pi/issues/17092), [#10701](https://github.com/can1357/oh-my-pi/issues/10701)).
- **Git and worktrees:** Fixed selective commit and cross-worktree edit reporting, including handling of stale or conflicting remote changes ([#20801](https://github.com/can1357/oh-my-pi/pull/20801) by [@Quantum-Quasar](https://github.com/Quantum-Quasar), [#20823](https://github.com/can1357/oh-my-pi/pull/20823) by [@Quantum-Quasar](https://github.com/Quantum-Quasar), [#17446](https://github.com/can1357/oh-my-pi/issues/17446), [#20252](https://github.com/can1357/oh-my-pi/issues/20252)).
- **Dictation:** Fixed live transcription, GPU fallback messages, and completion notifications ([#11040](https://github.com/can1357/oh-my-pi/issues/11040), [#16121](https://github.com/can1357/oh-my-pi/issues/16121)).
- **Settings reference:** Documented 14 `tui.*` settings, including boxed-prompt IME layout, Kitty text sizing, inline image budget placeholders, and Mermaid diagrams ([#20863](https://github.com/can1357/oh-my-pi/issues/20863), [#20956](https://github.com/can1357/oh-my-pi/pull/20956) by [@koeria](https://github.com/koeria)).

##### **Removed**
- Removed speculative reads and shadow eval execution, along with `tools.speculativeExecution.enabled` and `tools.speculativeExecution.maxInFlight`. `task.speculativeLaunch` is unchanged.
- Removed unused public CLI parser exports for configuration, grep, plugins, setup, shell, web search, and updates ([#20526](https://github.com/can1357/oh-my-pi/pull/20526)).

#### Module: `@oh-my-pi/collab-web`

##### **Added**
- Shared sessions and HTML exports now display GitLab tool activity.
- Edit cards in shared sessions and HTML exports now indicate when an edit modifies a sibling Git worktree ([#20823](https://github.com/can1357/oh-my-pi/pull/20823) by [@Quantum-Quasar](https://github.com/Quantum-Quasar)).

#### Module: `@oh-my-pi/mnemopi`

##### **Breaking Changes**
- Removed unused public exports from `@oh-my-pi/pi-mnemopi/config`.

##### **Fixed**
- Fixed repeated timeouts when rebuilding local embeddings for large memory backlogs ([#18559](https://github.com/can1357/oh-my-pi/issues/18559)).
- Fixed an issue where some recovered memory databases could exceed the configured working memory limit and retain expired memories ([#20808](https://github.com/can1357/oh-my-pi/pull/20808) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/natives`

##### **Breaking Changes**
- The embedded `cp`, `mv`, and `rm` no longer accept `-g` or `--progress`.
- Snapcompact now uses one installed font per transcript and no longer bundles the bitmap or Silver fonts.
- Removed `htmlToMarkdown`, `htmlToText`, and `LynxSession`. Use `renderHtml` for offline HTML conversion or `Reader` for URLs. Interactive terminal browsing is no longer available.
- Outside `--posix`, the built-in `sed` now follows GNU sed replacement rules: `\u` and `\U` change case instead of introducing Unicode escapes. For example, `s/a/\u0041x/` now produces `0041x` rather than `Ax`. Other replacement escapes also follow GNU sed behavior ([#20932](https://github.com/can1357/oh-my-pi/pull/20932) by [@sjawhar](https://github.com/sjawhar)).

##### **Added**
- Added `renderHtml` for offline HTML conversion to Markdown or plain text, and `Reader` for step-by-step URL reading using HTTP and browser access supplied by the host. Both select the main content by default, offer `mode: "full"` to retain all visible content, and let callers control how hidden content is handled. Reader mode preserves useful content such as tables, code indentation, and sign-in instructions while filtering unrelated page elements.
- Added `analyzeBashApproval(command, dialect?)` to synchronously analyze Bash 5.3 or Zsh 5.9 syntax for command approval.
- Added `spawnBreakaway(options)` to launch a detached Windows process outside the caller’s job objects when those jobs permit breakaway ([#20722](https://github.com/can1357/oh-my-pi/issues/20722)).
- Native crash reports now include module base addresses and module-relative frame offsets (`raw_frames`) so stack traces can be resolved even for builds that ship without symbols ([#20948](https://github.com/can1357/oh-my-pi/pull/20948) by [@pedropaulovc](https://github.com/pedropaulovc)).

##### **Changed**
- Standalone releases no longer extract a native addon into the user’s cache.
- The embedded `ls` now uses spaces between columns regardless of `--tabsize`. When `LS_COLORS` is unset, it colors entries by file type rather than filename extension.
- Cherry-picks, stash applies, and three-way patch applies now report conflicts when both sides edit adjacent lines, matching `git merge-file`.
- Snapcompact produces smaller PNG frames without sacrificing smooth text rendering.

##### **Fixed**
- `Process.terminate()` now reliably stops descendants that start their own sessions, and `Shell.abort()` now cancels runs queued behind another command on the same shell ([#17105](https://github.com/can1357/oh-my-pi/issues/17105)).
- The Linux GNU native addon no longer requires `libm.so.6` to provide Perl’s `POSIX` `acosh` and `asinh` builtins.
- Fixed Wayland capture crashes on unreadable portal frames while retaining support for readable shared-memory frames on older PipeWire versions ([#19647](https://github.com/can1357/oh-my-pi/issues/19647)).
- Fixed the built-in `rsync --timeout` ending healthy transfers prematurely while waiting for a quiet peer on a busy system ([#20763](https://github.com/can1357/oh-my-pi/pull/20763) by [@sjawhar](https://github.com/sjawhar)).
- Fixed Mermaid flowchart edges entering top-rank nodes so they route around other nodes and display arrowheads ([#20781](https://github.com/can1357/oh-my-pi/pull/20781) by [@loishi](https://github.com/loishi)).
- The built-in `grep` now matches GNU grep when `-s` suppresses directory errors and when `-m 0` skips matching, including with `-L` ([#20901](https://github.com/can1357/oh-my-pi/pull/20901) by [@sjawhar](https://github.com/sjawhar), [#20960](https://github.com/can1357/oh-my-pi/pull/20960) by [@sjawhar](https://github.com/sjawhar)).
- Fixed native memory growth when repeatedly running shell commands, searches, or other native operations with new `AbortSignal` objects ([#20895](https://github.com/can1357/oh-my-pi/pull/20895) by [@sjawhar](https://github.com/sjawhar)).
- The built-in `sed` now matches GNU sed more closely when listing escaped bytes and newlines with `l`, disabling wrapping with `l 0`, continuing after `n`, editing files separately with `-i`, and applying `c` to negated or stepped addresses ([#20894](https://github.com/can1357/oh-my-pi/pull/20894) by [@sjawhar](https://github.com/sjawhar), [#20929](https://github.com/can1357/oh-my-pi/pull/20929) by [@sjawhar](https://github.com/sjawhar)).
- Improved GNU sed compatibility for labels, script whitespace, missing final newlines, and output from `e` and `s///e`. Separate `R` commands now share a read position only when their filenames are spelled identically ([#20933](https://github.com/can1357/oh-my-pi/pull/20933) by [@sjawhar](https://github.com/sjawhar), [#20936](https://github.com/can1357/oh-my-pi/pull/20936) by [@sjawhar](https://github.com/sjawhar), [#20940](https://github.com/can1357/oh-my-pi/pull/20940) by [@sjawhar](https://github.com/sjawhar)).
- Fixed the built-in `sed` crashing on very large or deeply nested scripts.
- The built-in `grep` now searches non-UTF-8 input byte by byte in the C locale. Locale-aware builtins recognize codeset-only locale names such as `LC_CTYPE=UTF-8` where supported, and case-insensitive `grep` and `sed` better match GNU behavior for bracket ranges and dotless `ı` ([#20935](https://github.com/can1357/oh-my-pi/pull/20935) by [@sjawhar](https://github.com/sjawhar), [#20959](https://github.com/can1357/oh-my-pi/pull/20959) by [@sjawhar](https://github.com/sjawhar)).
- Fixed a crash on macOS 14 when the `computer` tool brought a background app to the foreground ([#20951](https://github.com/can1357/oh-my-pi/issues/20951)).
- Fixed the Bash tool crashing on Windows when low system memory prevented a large executable from starting ([#20947](https://github.com/can1357/oh-my-pi/pull/20947) by [@pedropaulovc](https://github.com/pedropaulovc)).
- The built-in `bash` and `sh` now keep an inherited `$PWD` only if it points to their actual working directory ([#20931](https://github.com/can1357/oh-my-pi/pull/20931) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/snapcompact`

##### **Breaking Changes**
- Snapcompact now renders the entire transcript with a single installed font. If no installed font covers all characters, it returns plain text instead of an image. The `silver16-bw` shape has been renamed to `cjk16-bw`.

##### **Changed**
- Increased row spacing in CJK frames so vision models can better distinguish adjacent lines.
- Claude Opus 5.5 and GPT-6.1 Terra now use the denser `8on16-bw` layout for English text.

#### Module: `@oh-my-pi/stats`

##### **Added**
- The stats database now lets you query tool approval requests and their outcomes across sessions.
- `omp stats` now shows server-reported GitHub Copilot AI credits in the overview, model and provider views, request details, and `--summary` output. Date ranges with no reported credits show a dash instead of zero ([#20667](https://github.com/can1357/oh-my-pi/issues/20667), [#20806](https://github.com/can1357/oh-my-pi/pull/20806) by [@wapenshaw](https://github.com/wapenshaw)).

##### **Fixed**
- Fixed live updates and synchronization in the `omp stats` dashboard when session directories are inaccessible or agents are continuously writing.
- `omp stats` now attributes copied activity and costs to the original session even when a `/tan` clone syncs first. The next sync corrects existing misattributions ([#20805](https://github.com/can1357/oh-my-pi/pull/20805) by [@wapenshaw](https://github.com/wapenshaw)).
- Usage history now skips unreadable session files instead of failing entirely, and forked requests remain in stats when their transcripts are temporarily unreadable ([#18566](https://github.com/can1357/oh-my-pi/issues/18566)).

#### Module: `@oh-my-pi/tui`

##### **Breaking Changes**
- `MarkdownLook.linkUrls` is now required. Include it when calling `setMarkdownLook`.
- Replace `TermBackendOptions.tickInterval` and `TermBackend.setReduceMotion()` with the `spinnerInterval` and `reduceMotion` options on `TermBackendOptions` or `HostOptions`. Import `DEFAULT_SPINNER_INTERVAL_MS` instead of `SPINNER_INTERVAL_MS` from `term/paint`. Custom painters can use `spinnerIndex` with `PaintContext.spinnerInterval`; a value of `0` keeps spinners still ([#20844](https://github.com/can1357/oh-my-pi/issues/20844)).

##### **Added**
- Terminal canvas views can handle mouse clicks, movement, and scroll wheel events with `onMouse` ([#20819](https://github.com/can1357/oh-my-pi/issues/20819)).
- Native picker hosts now receive the caret `anchor` alongside the `query` range.
- Use `MarkdownOptions.linkUrls` or `MarkdownLook.linkUrls` to control whether the URL appears after the label of a named OSC 8 hyperlink ([#13162](https://github.com/can1357/oh-my-pi/pull/13162) by [@pavel-kalmykov](https://github.com/pavel-kalmykov)).
- Set `HostOptions.clear` to clear the terminal display when the renderer draws its first frame.
- Change how scrollback is handled on resize without restarting the driver using `ProcessTerminalDriver.setResizeScrollback()` or `FrameWriter.setResizeScrollback()` ([#20845](https://github.com/can1357/oh-my-pi/issues/20845)).
- Added opt-in fullscreen terminal rendering with a scrollable transcript, a pinned dock, a draggable scrollbar, character, word, and line selection, and incremental search. On exit, choose whether to append the transcript or restore the original screen unchanged ([#2040](https://github.com/can1357/oh-my-pi/issues/2040), [#2103](https://github.com/can1357/oh-my-pi/pull/2103) by [@shoucandanghehe](https://github.com/shoucandanghehe), [#20766](https://github.com/can1357/oh-my-pi/pull/20766) by [@camjac251](https://github.com/camjac251)).
- `TextEdit.paste` identifies edits produced by a bracketed paste ([#20681](https://github.com/can1357/oh-my-pi/issues/20681)).
- Use `Host.requestFrame()` to schedule a terminal frame even when the display hasn't changed ([#20704](https://github.com/can1357/oh-my-pi/pull/20704) by [@JustasMasiulis](https://github.com/JustasMasiulis)).
- Use `Host.contentInHistory(node)` to check whether the terminal has acknowledged any of a main node’s own content in scrollback, rather than just the separator above it ([#20724](https://github.com/can1357/oh-my-pi/pull/20724) by [@JustasMasiulis](https://github.com/JustasMasiulis)).
- Added the `tool.gl` symbol for GitLab to the Unicode, Nerd Font, and ASCII presets ([#20396](https://github.com/can1357/oh-my-pi/pull/20396) by [@asuffield](https://github.com/asuffield)).
- Terminal painters can attach marks that are emitted once when a row enters scrollback, without repeating on redraw.

##### **Changed**
- Updated the dark and light theme palettes for better readability and consistency.

##### **Fixed**
- Bottom-aligned inline docks stay on the last row during transcript updates and resizes, while prompts in short sessions no longer jump to the bottom during a resize. An explicit display reset still starts a fresh viewport ([#20912](https://github.com/can1357/oh-my-pi/pull/20912) by [@thebtf](https://github.com/thebtf)).
- Navigating question options with the arrow keys in Tern no longer scrolls the chat back to the question on every keypress.
- Editing large documents and updating or closing views with many reactive values is faster.
- Resizing panes in Herdr no longer triggers repeated redraws.
- SIXEL and iTerm2 images no longer overflow their rows, scroll the terminal unexpectedly, lose their bottom row in terminals such as xterm.js, or overlap the transcript and dock as they scroll offscreen ([#20752](https://github.com/can1357/oh-my-pi/issues/20752), [#20915](https://github.com/can1357/oh-my-pi/pull/20915) by [@eggpeat](https://github.com/eggpeat)).
- Fast Vietnamese Telex typing on Windows no longer drops or duplicates characters.
- Streaming code blocks enter terminal scrollback as their lines move offscreen, without waiting for the block to finish.
- Reduced idle CPU usage on Windows after `/restart`.
- Tern recovers more reliably when a surface is lost or a TSP response is malformed.
- Tern keeps typing responsive while the agent streams and dismisses submitted forms immediately, even when the terminal is slow to acknowledge frames.
- Inverse video styling no longer spills into padding or borders at the end of wrapped lines.
- Fixed Windows input handling so raw key records no longer appear as composer text and Windows Terminal pastes preserve the original text, including CJK characters and line breaks ([#20718](https://github.com/can1357/oh-my-pi/issues/20718)).
- With `codeIndent: 0`, code fences align with the code at column zero, so copying the full block preserves its Markdown ([#20752](https://github.com/can1357/oh-my-pi/issues/20752)).
- Avoided redraw flashes during streaming by ignoring inherited synchronized-update hints inside tmux and screen panes ([#20091](https://github.com/can1357/oh-my-pi/issues/20091)).
- Rex now uses Kitty Unicode placeholders for inline images by default. In tmux, terminals without placeholder support use SIXEL when available or skip the image instead of drawing it at the cursor ([#19830](https://github.com/can1357/oh-my-pi/issues/19830), [#19396](https://github.com/can1357/oh-my-pi/issues/19396)).
- Catppuccin, Rosé Pine, GitHub Dark, and Celestial now use their own palette text color for the composer and messages ([#16374](https://github.com/can1357/oh-my-pi/issues/16374)).

#### Module: `@oh-my-pi/utils`

##### **Breaking Changes**
- Removed the `getToolsDir()` export. Custom tool discovery is unchanged.
- `@oh-my-pi/pi-utils/chalk` now detects color support on first use rather than at import time. Replace `supportsColor` and `supportsColorStderr` with `detectColorLevel(process.env, Boolean(stream.isTTY))`, using the corresponding output stream.

##### **Added**
- Added `getBunStubDir()` to locate the cache directory for the `bun` executable stub used by compiled applications.

##### **Fixed**
- Startup diagnostics now report elapsed wall time, distinguish overlapping and unfinished phases, and separate optional module read and evaluation times without counting loader gaps. `PI_TIMING=full` includes sub-millisecond phases and reports custom tool preparation, import, and factory times by file.
- HTTP 429 retry guidance now honors the quota reset timestamp in `rests until <ISO-8601>` responses.
- Fixed `parseImageMetadata` not reporting dimensions for lossless WebP images with short VP8L headers.
- `NODE_EXTRA_CA_CERTS` now extends the runtime’s default trust store without dropping system certificates enabled by `NODE_USE_SYSTEM_CA=1`, including for remote MCP requests over HTTP or SSE ([#18556](https://github.com/can1357/oh-my-pi/issues/18556)).

#### Module: `@oh-my-pi/wire`

##### **Added**
- Added the TSP `meter` style `wave`, which uses animated bars to show live voice or audio levels.
- Added the TSP picker’s `bar` search mode, which shows a search field beside the list and renders `scopes` as buttons that emit a `scope` action with the selected value. The picker’s caret `anchor` now accepts a `query` range (`[from, to]`) so users can see and edit the anchored query in the search bar instead of the editor.

---

### 🚀 Release `v19.4.0` (2026-11-30)

#### Module: `@oh-my-pi/agent`

##### **Changed**
- Improved context size estimates by using model-specific tokenizers instead of the OpenAI fallback for supported Gemini models, Gemini 4 Argon, Hydrogen, Carbon and Neon (with conservative hard budget checks), Xiaomi MiMo, MiniMax, Meta Muse and Llama 4.

##### **Fixed**
- Fixed token counters for sessions and subagents staying in memory after the session ended ([#21089](https://github.com/can1357/oh-my-pi/pull/21089) by [@sjawhar](https://github.com/sjawhar)).
- Fixed OpenAI remote compaction failing when reused conversation history contained images or results from an earlier compaction, including on Azure ([#20903](https://github.com/can1357/oh-my-pi/issues/20903), [#20906](https://github.com/can1357/oh-my-pi/pull/20906) by [@koeria](https://github.com/koeria), [#20617](https://github.com/can1357/oh-my-pi/pull/20617) by [@sjawhar](https://github.com/sjawhar)).
- Fixed Cursor counting tool results twice when sizing requests, which could shrink the model's output budget to its minimum ([#20510](https://github.com/can1357/oh-my-pi/issues/20510)).
- Fixed compaction dropping turns the model could still see when an earlier compaction had kept turns from before `/clear` ([#20993](https://github.com/can1357/oh-my-pi/pull/20993) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/ai`

##### **Added**
- Added `POST /v1/spotlight` to `omp auth-gateway`, forwarding Stencil Spotlight ranking to Stencil Cloud under the gateway's stencil.so credential so credential-free omp can rank through it. Scoped clients need `stencil/*` in `models` to call it.

##### **Fixed**
- Compaction and other one-shot requests now retry transient network failures such as `ETIMEDOUT` instead of stopping ([#21111](https://github.com/can1357/oh-my-pi/pull/21111) by [@Maziar123](https://github.com/Maziar123)).
- A Devin per-model rate limit now blocks only that model until its stated reset, instead of marking every Devin model as out of usage while the account still has quota ([#21057](https://github.com/can1357/oh-my-pi/pull/21057) by [@Xytronix](https://github.com/Xytronix)).
- Devin sessions now switch to another stored login when the current one has used up its weekly quota and has no on-demand balance ([#20524](https://github.com/can1357/oh-my-pi/pull/20524) by [@will-bogusz](https://github.com/will-bogusz)).
- Fixed Devin Gemini models (e.g. `devin/gemini-4-neon`) losing their thought signatures during tool loops, which often caused empty stops ([#19840](https://github.com/can1357/oh-my-pi/issues/19840)).
- OAuth credentials formatted by other tools no longer cause refresh timeouts or lost tokens. Failed saves no longer retry for 60 seconds when no other process is refreshing ([#20601](https://github.com/can1357/oh-my-pi/issues/20601), [#20602](https://github.com/can1357/oh-my-pi/pull/20602) by [@noahgaertner](https://github.com/noahgaertner)).
- Sessions now recover on their own when the auth broker URL returns an error, such as a proxy's 403 during a DNS outage, instead of failing until restart ([#19236](https://github.com/can1357/oh-my-pi/issues/19236)).
- Opening the credential store at startup no longer fails with `database is locked` while another process is writing to the agent database ([#17968](https://github.com/can1357/oh-my-pi/pull/17968) by [@sjawhar](https://github.com/sjawhar)).
- `<think>` or `</think>` inside inline code or code blocks is no longer mistaken for the start or end of a thinking block.
- Thinking-loop detection now catches real loops in languages written without spaces between words, such as Chinese, Japanese, and Thai. It no longer interrupts valid reasoning that repeats English tool or metric names ([#20096](https://github.com/can1357/oh-my-pi/issues/20096)).
- Anthropic requests now use `HTTPS_PROXY`, `https_proxy`, and `ALL_PROXY` without requiring `PI_PROXY` ([#21006](https://github.com/can1357/oh-my-pi/issues/21006)).
- Anthropic sessions no longer rebuild the whole prompt cache when a tool-heavy turn follows a pause of more than about 4.5 minutes ([#20606](https://github.com/can1357/oh-my-pi/pull/20606) by [@Phantasma98](https://github.com/Phantasma98)).
- Requests now switch to another account or a fallback model when a provider rejects them for insufficient credit ([#20403](https://github.com/can1357/oh-my-pi/pull/20403) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Context-window overflow errors now trigger compaction and a retry whenever the provider's error code identifies the overflow, even if the error message wording is unfamiliar ([#20401](https://github.com/can1357/oh-my-pi/pull/20401) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Image references that can't be resolved are now replaced with text placeholders instead of causing invalid image requests in OpenAI Responses, Chat Completions, and Cursor ([#20903](https://github.com/can1357/oh-my-pi/issues/20903), [#20906](https://github.com/can1357/oh-my-pi/pull/20906) by [@koeria](https://github.com/koeria)).
- OpenAI Chat Completions now keeps declared tool calls and their results when replaying history, including tools with dotted names such as `power.state` ([#20633](https://github.com/can1357/oh-my-pi/pull/20633) by [@joshuaswarren](https://github.com/joshuaswarren)).
- Replaying stored OpenAI Responses output no longer fails with an unknown-parameter error for `created_by` on OpenAI, Azure, Codex, or WebSocket routes ([#20617](https://github.com/can1357/oh-my-pi/pull/20617) by [@sjawhar](https://github.com/sjawhar)).
- Claude usage reports now label premium Team seats as "Team 5x" instead of "Max 5x" ([#20677](https://github.com/can1357/oh-my-pi/pull/20677) by [@ndecool](https://github.com/ndecool)).
- Z.AI account ranking now handles usage reports that have multiple quota meters or no absolute credit values ([#9979](https://github.com/can1357/oh-my-pi/pull/9979) by [@aleister1102](https://github.com/aleister1102)).
- Pi-native streaming now honors a configured `Authorization` header regardless of capitalization and falls back to the API key when the header is missing or empty ([#20472](https://github.com/can1357/oh-my-pi/pull/20472) by [@enieuwy](https://github.com/enieuwy)).
- Requests canceled while they are being prepared are no longer sent, even when a custom `fetch` ignores abort signals ([#20673](https://github.com/can1357/oh-my-pi/pull/20673) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/browser-relay`

##### **Added**
- Added a session switcher to the side panel that lists your previous chats so you can pick one and continue it.

##### **Fixed**
- Fixed starting a new chat showing "omp is working in another tab" for the chat you just left. The new chat now takes over the tab, and a tab already in use by another chat offers both "New chat here" and "Open chat".
- Fixed the side panel repeating a running step's label in the working row below it.

#### Module: `@oh-my-pi/catalog`

##### **Added**
- Added the Verda Inference provider with Kimi K3.1 Pro and DeepSeek V4.1 Flash 1017. Sign in with `/login verda` or set `VERDA_INFERENCE_API_KEY` ([#19496](https://github.com/can1357/oh-my-pi/pull/19496) by [@EzgiTastan](https://github.com/EzgiTastan)).
- Local token counts now use each model's own published tokenizer instead of the OpenAI fallback. This covers Gemini 2.0–3.5, Gemma 3 (270M/1B/4B/12B/27B), Gemma 4 E4B, Xiaomi MiMo V2.x, MiniMax M1–M3.x, Meta Muse Spark, Wonder, Ember, Glimmer and Llama 4. Gemini 4 Argon, Hydrogen, Carbon and Neon, including their effort variants, now use a local `gemini4` tokenizer. The `-fast` variants still use the fallback.

##### **Fixed**
- Fixed LiteLLM models that are missing from LiteLLM's cost map losing native tool calling. With `tools.format: auto`, these models now keep receiving native `tools` ([#21061](https://github.com/can1357/oh-my-pi/issues/21061)).
- Fixed LiteLLM models offering a generic set of reasoning effort levels. Models now offer only the levels declared in `model_info.reasoning_effort_levels`, and declaring `none` turns thinking off ([#11353](https://github.com/can1357/oh-my-pi/issues/11353)).
- Fixed outdated intelligence scores and missing output speeds in the bundled catalog, such as Claude Fable 5.1 on OpenRouter and Vercel AI Gateway.
- Fixed catalog refreshes that briefly hid available models and caused "Unknown model" errors. Codex models now stay available when ChatGPT's model list is slow or fails. Cursor variants, including long-context models, stay available when Cursor returns only its basic model list ([#20720](https://github.com/can1357/oh-my-pi/pull/20720) by [@lij113](https://github.com/lij113), [#16554](https://github.com/can1357/oh-my-pi/pull/16554) by [@gchai](https://github.com/gchai)).

#### Module: `@oh-my-pi/coding-agent`

##### **Breaking Changes**
- System prompt overrides and command templates now use Jinja-style syntax. Plain `{{ variable }}` placeholders and `$1` arguments still work. To migrate Handlebars blocks and helpers, see the system prompt customization guide.
- Subagents no longer start their own subagents by default because `task.maxRecursionDepth` now defaults to `1`. To allow nesting again, set it to `2` or higher, or to `-1` for no limit.

##### **Added**
- Spotlight can rank through an auth gateway: set `spotlight.url` to `<gateway>/v1/spotlight` and `STENCIL_API_KEY` to the gateway token. `omp auth-gateway stdio` serves the route on the CLI's own Stencil login.
- Added `o2ctl mcp` shell commands so agents can mount, inspect, reconnect, and unmount MCP servers at runtime; a server that needs OAuth opens its login page in Tern or your browser
- Added `/schedule <when> <prompt>` to send a prompt later: after a duration (`2h30m`), at a clock time (`14:05`), or when your provider's usage limit resets (`reset`). `/schedule` lists scheduled prompts, `/schedule cancel <id>|all` cancels them, and the status line counts down to the next one. Scheduled prompts are kept when you quit and resume.
- Added `omp mv <source> <destination>` to move a folder on the same filesystem along with its sessions, saved prompts and recaps. Close sessions in the folder before moving it.
- `omp toks` now counts tokens for Gemma 3, Gemma 4 E4B, Qwen 2 / Xiaomi MiMo, MiniMax and Llama 4 / Meta Muse, and adds an offline Gemini 4 count.
- Added `omp debug profile|report|memory <pid>` to debug a running session from another terminal. `profile` captures the main thread and all subagent workers over the same window (`--seconds`, default 10). Results are saved to `~/.omp/reports`. Setting `OMP_JITDUMP=1` makes the dev launcher write a JavaScriptCore jitdump so native profilers can name JIT frames.
- `o2ctl services` now shows service status and recent logs, restarts services with their saved launch commands, and can unregister adopted services without stopping their processes.
- Python `eval` kernels now reclaim memory after five unused turns when usage is above 2 GB, and prompt the agent to reset the kernel at 4 GB. On macOS, freed memory is returned to the system by default.
- Tern agent and job management: tray cards are sorted by urgency, show failure reasons and offer Retry/Re-run actions. Live details can be expanded in the conversation. Finished background agents leave a receipt showing time, cost and lines changed. The card menu adds Steer…, Stop turn and Kill. A new Tape view (`/hub`) shows a timeline of all agents and jobs.
- A draft that starts with an `@agent` chip is sent to that agent without switching views. In Tern, the composer shows the addressed agent and its state, and Esc clears the address.
- Added `tab.act(intent)`/`tab.expect(condition)` for browser tabs and `win.act`/`win.expect` for computer-use windows, so the judge model can run multi-step navigation in one loop. These are controlled by `act.enabled` (default `auto`). Eval `judge()` also supports `box` questions that locate a target in an image.
- `ask` can show quick yes/no questions as a swipeable deck of cards (`<booldeck>`) with images, SVG or Mermaid diagrams, plus skip and undo. `ask` forms also render Mermaid diagrams, and the terminal now displays `<img>` pictures.
- Added the `tui.codeFrame` setting (off by default), which draws terminal code blocks between dashed lines labeled with the language ([#20913](https://github.com/can1357/oh-my-pi/pull/20913) by [@wapenshaw](https://github.com/wapenshaw)).
- In Tern, the `/model` hub can assign an icon to a provider that has no logo. The icon is saved under `providerIcons` in `models.yml`. The model switcher also shows a Frontier chart that plots models by price against intelligence.

##### **Changed**
- `/restart` now cuts off running work the way a crash does, so the relaunch picks up the interrupted turn and every running subagent, foreground or background, exactly like `omp --restore`.
- MCP servers that connect, reconnect with new instructions, or disconnect mid-conversation no longer rewrite the system prompt; the agent learns of the change from a hidden notice before its next request, even mid-turn, so the prompt cache survives.
- When a retry fallback can't read the primary model's server compaction, compaction uses the next configured method instead, so switching back no longer re-reads the full history ([#21114](https://github.com/can1357/oh-my-pi/pull/21114) by [@Mannan-Goyal](https://github.com/Mannan-Goyal)).
- After a fork or branch, the status line's cost starts from zero and shows the session's earlier spend in brackets, such as `$0.42 [$3.10]`.
- The agent no longer refuses related work as out of scope, removes old aliases only when replacing code, and tests every edge case the request names before finishing.
- `/resume` shows compact results with highlighted matches, opens large histories faster, ranks matches better, and can group sessions by folder.
- Improved `@` completion: Tab picks the highlighted row, folder completion lists every entry, and the list no longer flickers while you type.
- `timeout` in the bash tool now also kills processes left running by its command, except `nohup` programs, self-detaching daemons and `timeout --foreground`.

##### **Fixed**
- An HTTP MCP server that answers `resources/templates/list` (or another resource/prompt listing) with 401/403 no longer puts omp into an endless OAuth refresh and re-attach loop; after one refresh the listing is logged and skipped, and the server stays connected ([#21130](https://github.com/can1357/oh-my-pi/issues/21130)).
- `/copy` no longer lists empty assistant turns, such as a cancelled reply, that had nothing to copy ([#20869](https://github.com/can1357/oh-my-pi/issues/20869))
- Fixed mouse input in `/settings` and other fullscreen screens when `tui.mouse` is off.
- Fixed session persistence: large sessions no longer make unnecessary temporary transcript copies, SQL- and Redis-backed sessions stay writable during rewrites, and starting several `omp` processes on one database no longer fails ([#21102](https://github.com/can1357/oh-my-pi/pull/21102) by [@joshuaswarren](https://github.com/joshuaswarren), [#20740](https://github.com/can1357/oh-my-pi/pull/20740) by [@sjawhar](https://github.com/sjawhar), [#20743](https://github.com/can1357/oh-my-pi/pull/20743) by [@sjawhar](https://github.com/sjawhar), [#17968](https://github.com/can1357/oh-my-pi/pull/17968) by [@sjawhar](https://github.com/sjawhar)).
- Saving settings no longer strips comments and formatting from a hand-edited `config.yml` ([#11477](https://github.com/can1357/oh-my-pi/issues/11477), [#21119](https://github.com/can1357/oh-my-pi/pull/21119) by [@XYZ1024-alt](https://github.com/XYZ1024-alt)).
- Fixed model and provider issues: Claude `reasoning_extraction` refusals are no longer repeated after a resume, switching away from OpenAI after a remote compaction no longer fails, Anthropic `compaction_content_mismatch` errors no longer trigger useless retries, and Cursor sessions no longer compact too early ([#21113](https://github.com/can1357/oh-my-pi/pull/21113) by [@Mannan-Goyal](https://github.com/Mannan-Goyal), [#20099](https://github.com/can1357/oh-my-pi/issues/20099), [#20342](https://github.com/can1357/oh-my-pi/pull/20342) by [@lemonleks](https://github.com/lemonleks), [#15377](https://github.com/can1357/oh-my-pi/issues/15377), [#20510](https://github.com/can1357/oh-my-pi/issues/20510), [#20356](https://github.com/can1357/oh-my-pi/pull/20356) by [@morali](https://github.com/morali)).
- Ctrl+R no longer closes dialogs that are shown in place of the composer ([#21072](https://github.com/can1357/oh-my-pi/pull/21072) by [@Dangerboi](https://github.com/Dangerboi)).
- The eval `commit` helper now runs hooks the same way `git commit -m` does ([#21065](https://github.com/can1357/oh-my-pi/pull/21065) by [@Dangerboi](https://github.com/Dangerboi)).
- Commands no longer inherit the terminal's `OSC7577_TOKEN` ([#21056](https://github.com/can1357/oh-my-pi/issues/21056)).
- `--offline` now keeps reads of X URLs on the active model's provider ([#21058](https://github.com/can1357/oh-my-pi/pull/21058) by [@Dangerboi](https://github.com/Dangerboi)).
- Fixed MCP issues: connections to legacy Streamable HTTP servers and servers with empty GET listeners now work, and tool results keep images inline and save other binary content to files ([#21053](https://github.com/can1357/oh-my-pi/pull/21053) by [@ThaddeusJiang](https://github.com/ThaddeusJiang), [#21079](https://github.com/can1357/oh-my-pi/issues/21079), [#14598](https://github.com/can1357/oh-my-pi/issues/14598)).
- Fixed ask forms and dialogs: they now fit the terminal and scroll, and rows they push off screen go to scrollback ([#20920](https://github.com/can1357/oh-my-pi/pull/20920) by [@loishi](https://github.com/loishi), [#20788](https://github.com/can1357/oh-my-pi/pull/20788) by [@jaredlyon](https://github.com/jaredlyon), [#20816](https://github.com/can1357/oh-my-pi/issues/20816)).
- `/rewind` now opens on the cancelled prompt instead of an empty interrupted turn ([#20867](https://github.com/can1357/oh-my-pi/issues/20867)).
- LSP now reports server exits instead of timing out, handles checkouts reached through symlinks, and `lsp reload` restarts TypeScript analysis ([#19238](https://github.com/can1357/oh-my-pi/issues/19238), [#20459](https://github.com/can1357/oh-my-pi/pull/20459) by [@J4ck1e2000](https://github.com/J4ck1e2000), [#20402](https://github.com/can1357/oh-my-pi/pull/20402) by [@alphastorm](https://github.com/alphastorm)).
- Fixed browser tool issues: query strings are hidden from relay status, sensitive headers are redacted in `request(id)`, pages from multiple Chrome profiles are listed, named tabs attach correctly over `app.cdp_url`, `ariaSnapshot({ diff: true })` returns diffs, and `tab.requests` accepts `*` globs ([#20447](https://github.com/can1357/oh-my-pi/issues/20447), [#19582](https://github.com/can1357/oh-my-pi/issues/19582), [#20427](https://github.com/can1357/oh-my-pi/pull/20427) by [@JamieJ5926](https://github.com/JamieJ5926), [#20293](https://github.com/can1357/oh-my-pi/pull/20293) by [@xiaolikt](https://github.com/xiaolikt), [#16621](https://github.com/can1357/oh-my-pi/issues/16621), [#16622](https://github.com/can1357/oh-my-pi/issues/16622), [#21007](https://github.com/can1357/oh-my-pi/pull/21007) by [@H4vC](https://github.com/H4vC)).
- Fixed isolated task merge-back failing on a root runtime lock ([#12328](https://github.com/can1357/oh-my-pi/issues/12328), [#20414](https://github.com/can1357/oh-my-pi/pull/20414) by [@JamieJ5926](https://github.com/JamieJ5926)).
- RPC stdin now rejects oversized or invalid UTF-8 commands as parse errors ([#20410](https://github.com/can1357/oh-my-pi/pull/20410) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Fixed grep output highlighting ([#21090](https://github.com/can1357/oh-my-pi/pull/21090) by [@JustasMasiulis](https://github.com/JustasMasiulis)).
- Fixed Tern on phones, where All agents didn't open the agent hub, and copying a sent prompt in Tern now includes its images.
- Fixed prompt-cache reuse after rewinds, branches, forks, clones and resumes ([#21110](https://github.com/can1357/oh-my-pi/issues/21110), [#16855](https://github.com/can1357/oh-my-pi/issues/16855), [#18836](https://github.com/can1357/oh-my-pi/issues/18836), [#20391](https://github.com/can1357/oh-my-pi/pull/20391) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Fixed slow selection movement on the `/extensions` ALL tab ([#21101](https://github.com/can1357/oh-my-pi/issues/21101)).
- `web_search` on Parallel now respects `site:` paths and reports engines whose results were all out of scope ([#21082](https://github.com/can1357/oh-my-pi/issues/21082)).
- Fixed memory retention from finished subagents, debug capture, stale file snapshots and `fd` on large trees. `bash` also limits traces of large scripts ([#21030](https://github.com/can1357/oh-my-pi/pull/21030) by [@sjawhar](https://github.com/sjawhar), [#21050](https://github.com/can1357/oh-my-pi/issues/21050), [#20982](https://github.com/can1357/oh-my-pi/pull/20982) by [@sjawhar](https://github.com/sjawhar), [#20983](https://github.com/can1357/oh-my-pi/pull/20983) by [@sjawhar](https://github.com/sjawhar), [#20981](https://github.com/can1357/oh-my-pi/pull/20981) by [@sjawhar](https://github.com/sjawhar), [#20882](https://github.com/can1357/oh-my-pi/issues/20882)).
- Fixed status line segments under built-in presets ([#20911](https://github.com/can1357/oh-my-pi/issues/20911), [#21014](https://github.com/can1357/oh-my-pi/pull/21014) by [@hyeonggyu](https://github.com/hyeonggyu)).
- Fixed shell tool issues: long in-process utilities no longer stall other tools, `fd … | head` exits early, large outputs no longer stall, and `!` commands that probe the terminal no longer hang for about 5 seconds ([#21050](https://github.com/can1357/oh-my-pi/issues/21050), [#10214](https://github.com/can1357/oh-my-pi/issues/10214), [#19946](https://github.com/can1357/oh-my-pi/pull/19946) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Tool commands run inside `bash` now accept multiple values for array flags, validate paths after a `cd`, show array item fields in `--help`, and report `parentToolCallId` ([#21045](https://github.com/can1357/oh-my-pi/issues/21045), [#20271](https://github.com/can1357/oh-my-pi/issues/20271), [#20288](https://github.com/can1357/oh-my-pi/pull/20288) by [@koeria](https://github.com/koeria)).
- A CLI prompt that starts with `/skill:<name>` now runs the skill ([#16506](https://github.com/can1357/oh-my-pi/issues/16506), [#16502](https://github.com/can1357/oh-my-pi/issues/16502)).
- `/review` and diff views now work with reftable repositories, and `/annotate`/`/review` check for newer PR revisions before reusing a cached diff ([#16591](https://github.com/can1357/oh-my-pi/issues/16591), [#20905](https://github.com/can1357/oh-my-pi/pull/20905) by [@anatoli-tsinovoy](https://github.com/anatoli-tsinovoy)).
- Fixed restore: `omp --restore` restarts only subagents that were active in the last run, and interrupted ACP turns can be resumed ([#16868](https://github.com/can1357/oh-my-pi/issues/16868), [#20446](https://github.com/can1357/oh-my-pi/pull/20446) by [@nick-maderight](https://github.com/nick-maderight), [#20400](https://github.com/can1357/oh-my-pi/pull/20400) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Fixed model discovery: Ollama models without tool support now use text tool calls, llama.cpp exposes decision models to the `judge` role, LiteLLM shows the correct reasoning levels, and a timed-out discovery no longer overwrites the cached model list ([#21041](https://github.com/can1357/oh-my-pi/issues/21041), [#20997](https://github.com/can1357/oh-my-pi/issues/20997), [#11353](https://github.com/can1357/oh-my-pi/issues/11353), [#20720](https://github.com/can1357/oh-my-pi/pull/20720) by [@lij113](https://github.com/lij113)).
- Fixed models hub issues: thinking-level chips follow the symbol preset, and fallback chains list only chat-eligible models ([#21016](https://github.com/can1357/oh-my-pi/issues/21016), [#20897](https://github.com/can1357/oh-my-pi/issues/20897), [#20907](https://github.com/can1357/oh-my-pi/pull/20907) by [@koeria](https://github.com/koeria)).
- Extensions loaded by the compiled binary can now import `autolearn/settings` ([#16454](https://github.com/can1357/oh-my-pi/issues/16454)).
- The todo reminder no longer automatically continues a turn that ends with a recommendation ([#17253](https://github.com/can1357/oh-my-pi/issues/17253)).
- Fixed eval issues: on Windows, subagent calls that previously deadlocked now fail with an explanation, and eval starts even if the working directory was deleted ([#18644](https://github.com/can1357/oh-my-pi/issues/18644), [#16376](https://github.com/can1357/oh-my-pi/issues/16376)).
- Hindsight auto-recall now respects the server's 500-token query limit ([#17787](https://github.com/can1357/oh-my-pi/issues/17787)).
- Fixed table charts with day-first dates and non-ASCII units ([#16331](https://github.com/can1357/oh-my-pi/issues/16331)).
- The bash visualization now shows script shims as the command that ran ([#19627](https://github.com/can1357/oh-my-pi/issues/19627)).
- Composer predictions now work on more reasoning models and reappear after a resume ([#20992](https://github.com/can1357/oh-my-pi/pull/20992) by [@shryu1994](https://github.com/shryu1994)).
- Wrapped diff rows in the git app now break at word boundaries ([#21020](https://github.com/can1357/oh-my-pi/pull/21020) by [@aleister1102](https://github.com/aleister1102)).
- Fixed subagent cost totals, workspace reuse, MCP tool views, and state display in the Agent Hub, HUD and tray ([#21029](https://github.com/can1357/oh-my-pi/pull/21029) by [@sjawhar](https://github.com/sjawhar), [#21033](https://github.com/can1357/oh-my-pi/pull/21033) by [@sjawhar](https://github.com/sjawhar), [#21031](https://github.com/can1357/oh-my-pi/pull/21031) by [@sjawhar](https://github.com/sjawhar), [#21032](https://github.com/can1357/oh-my-pi/pull/21032) by [@sjawhar](https://github.com/sjawhar), [#20989](https://github.com/can1357/oh-my-pi/pull/20989) by [@sjawhar](https://github.com/sjawhar), [#20922](https://github.com/can1357/oh-my-pi/pull/20922) by [@Xytronix](https://github.com/Xytronix)).
- Fixed service logs: progress-bar redraws are collapsed into one line, memory use is bounded, and logs are cleared at 25 MiB. CPU profiles also cover the whole capture.
- Fixed `edit` patch handling and error messages.
- Fixed background process handling: daemons are no longer killed by mistake, and `cmd &` servers keep running after omp exits in non-interactive modes ([#20572](https://github.com/can1357/oh-my-pi/issues/20572), [#20828](https://github.com/can1357/oh-my-pi/pull/20828) by [@koeria](https://github.com/koeria)).
- A `bash` call that ends through `exit` or `set -e` now reports how it ended, and commands killed by a signal report the correct exit code ([#18879](https://github.com/can1357/oh-my-pi/issues/18879), [#21002](https://github.com/can1357/oh-my-pi/pull/21002) by [@Bensonluo](https://github.com/Bensonluo)).
- Sessions with missing images now show placeholders instead of failing ([#20903](https://github.com/can1357/oh-my-pi/issues/20903), [#20906](https://github.com/can1357/oh-my-pi/pull/20906) by [@koeria](https://github.com/koeria)).
- The checkpoint tool description now explains that it creates conversation checkpoints, not Git checkpoints ([#20230](https://github.com/can1357/oh-my-pi/issues/20230), [#20404](https://github.com/can1357/oh-my-pi/pull/20404) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Collaboration guests keep earlier history, and joining a large session no longer closes the room ([#20990](https://github.com/can1357/oh-my-pi/pull/20990) by [@sjawhar](https://github.com/sjawhar), [#17286](https://github.com/can1357/oh-my-pi/issues/17286)).
- Fixed selective commit summaries, hook variables, `take(path)` safety, and files that were moved and then edited ([#20397](https://github.com/can1357/oh-my-pi/pull/20397) by [@alphastorm](https://github.com/alphastorm), [#20364](https://github.com/can1357/oh-my-pi/issues/20364), [#20367](https://github.com/can1357/oh-my-pi/pull/20367) by [@Eridanus117](https://github.com/Eridanus117), [#20036](https://github.com/can1357/oh-my-pi/issues/20036), [#20221](https://github.com/can1357/oh-my-pi/pull/20221) by [@JamieJ5926](https://github.com/JamieJ5926), [#20298](https://github.com/can1357/oh-my-pi/issues/20298), [#20308](https://github.com/can1357/oh-my-pi/pull/20308) by [@koeria](https://github.com/koeria)).
- Paged reads of large SQLite tables no longer stall ([#17554](https://github.com/can1357/oh-my-pi/pull/17554) by [@Bensonluo](https://github.com/Bensonluo)).
- Sessions saved with a web-search model selected now restore the default chat model ([#17314](https://github.com/can1357/oh-my-pi/issues/17314), [#20383](https://github.com/can1357/oh-my-pi/pull/20383) by [@JamieJ5926](https://github.com/JamieJ5926)).
- A notice is now shown when auto-learn creates a skill ([#20440](https://github.com/can1357/oh-my-pi/pull/20440) by [@BadAd84](https://github.com/BadAd84)).
- `omp --help` now works without the native addon ([#20733](https://github.com/can1357/oh-my-pi/pull/20733) by [@Quantum-Quasar](https://github.com/Quantum-Quasar)).
- `/usage` now shows percentage-only Z.AI quotas as percentages ([#9979](https://github.com/can1357/oh-my-pi/pull/9979) by [@aleister1102](https://github.com/aleister1102)).
- The TUI no longer freezes on unresponsive filesystems or while streaming large edits with TTSR rules.
- Tall SVG figures now fit on short SIXEL and iTerm2 terminals ([#20977](https://github.com/can1357/oh-my-pi/issues/20977)).
- Lookups by session id now find Chrome side panel sessions ([#20865](https://github.com/can1357/oh-my-pi/issues/20865)).
- Running tool cards keep updating across new turns ([#11136](https://github.com/can1357/oh-my-pi/issues/11136), [#20313](https://github.com/can1357/oh-my-pi/issues/20313)).
- On Linux, prompts no longer hang when `systemd-logind` doesn't respond ([#20307](https://github.com/can1357/oh-my-pi/issues/20307)).
- Extension presenters now receive TTSR notices and todo reminders, and invalid `context` hook output is dropped and reported ([#20994](https://github.com/can1357/oh-my-pi/issues/20994), [#20910](https://github.com/can1357/oh-my-pi/issues/20910)).
- Codex auto-reset no longer uses another Team member's reset ([#20619](https://github.com/can1357/oh-my-pi/issues/20619)).

#### Module: `@oh-my-pi/metaharness`

##### **Fixed**
- Fixed GitHub Copilot authentication when running with `--no-gateway`. The active credential is now passed as `COPILOT_GITHUB_TOKEN` instead of `GITHUB_TOKEN`, and tokens set explicitly with `--env` are no longer overridden ([#20624](https://github.com/can1357/oh-my-pi/pull/20624) by [@eggpeat](https://github.com/eggpeat)).

#### Module: `@oh-my-pi/mnemopi`

##### **Fixed**
- Fixed hosted embedding rebuilds looping forever when the server rejects an input as too long. The input is now clipped again and the rest of the batch still gets embedded. Over-limit errors are no longer retried, and large batches get a longer timeout ([#20450](https://github.com/can1357/oh-my-pi/issues/20450)).
- Fixed memory stores failing to open, and embedding rebuilds stopping after a model change, when a memory has non-text content or no text ID. These memories are now skipped with a warning ([#20613](https://github.com/can1357/oh-my-pi/pull/20613) by [@sjawhar](https://github.com/sjawhar)).
- Fixed interrupted embedding rebuilds failing to resume when a stored embedding is missing its memory ID ([#20613](https://github.com/can1357/oh-my-pi/pull/20613) by [@sjawhar](https://github.com/sjawhar)).
- Fixed "database is locked" errors when opening a memory bank while another process is writing to it ([#17968](https://github.com/can1357/oh-my-pi/pull/17968) by [@sjawhar](https://github.com/sjawhar)).

#### Module: `@oh-my-pi/natives`

##### **Added**
- Added `MessageCounter`, which counts an agent message's tokens directly from its JavaScript object, counting tool-call arguments as their `JSON.stringify` text.
- `countTokens` and `MessageCounter` can count tokens offline for more models: Gemma 3 and Gemma 4 E4B, Qwen 2–3.0 / Xiaomi MiMo (`Encoding.Qwen2`), MiniMax Text-01 through M3.x (`Encoding.MiniMax`), and Llama 4 / Meta Muse (`Encoding.Llama4`). `Encoding.Gemini4` gives approximate, count-only results for Gemini 4 Argon, Hydrogen, Carbon and Neon.
- Added `EditStore.close()`, which clears the store and ignores any writes made after it ([#20981](https://github.com/can1357/oh-my-pi/pull/20981) by [@sjawhar](https://github.com/sjawhar)).
- Commit creation now accepts a `hookSession` option, which passes the three OMP session variables to Git hooks without allowing arbitrary environment overrides ([#20364](https://github.com/can1357/oh-my-pi/issues/20364), [#20367](https://github.com/can1357/oh-my-pi/pull/20367) by [@Eridanus117](https://github.com/Eridanus117)).
- `ShellRunResult` now has an `exited` field that reports whether `exit` or `set -e` ended the command ([#18879](https://github.com/can1357/oh-my-pi/issues/18879), [#21002](https://github.com/can1357/oh-my-pi/pull/21002) by [@Bensonluo](https://github.com/Bensonluo)).

##### **Changed**
- Mermaid flowcharts and state diagrams with repeated edges render several times faster. Other flowcharts and state diagrams get smaller gains or no measurable change ([#21097](https://github.com/can1357/oh-my-pi/pull/21097) by [@loishi](https://github.com/loishi)).

##### **Fixed**
- Fixed Mermaid flowchart and state diagram edge and label placement. Repeated edges between two nodes no longer move their stems onto a box corner. Long labels entering a box from the left no longer cover the box border or arrowhead. Labels now move to the nearest clear spot along their edge when their default position would overlap other content ([#21092](https://github.com/can1357/oh-my-pi/pull/21092) by [@loishi](https://github.com/loishi), [#20924](https://github.com/can1357/oh-my-pi/pull/20924) by [@loishi](https://github.com/loishi)).
- Fixed standalone binaries failing to load `pi_natives` when another build of the same version starts at the same time and deletes its extracted addon ([#20438](https://github.com/can1357/oh-my-pi/issues/20438)).
- SQLite lock protection now works under PRoot instead of warning that it is unavailable ([#18421](https://github.com/can1357/oh-my-pi/issues/18421)).
- Word diffs in one-line edit previews now highlight whole words in Cyrillic, Greek, Arabic, Devanagari and other space-separated scripts, instead of single letters ([#21036](https://github.com/can1357/oh-my-pi/issues/21036)).
- On Linux, `PowerAssertion.start()` and desktop application listing and launching no longer leave one idle thread per CPU behind the first time they are used ([#20385](https://github.com/can1357/oh-my-pi/pull/20385) by [@iliaal](https://github.com/iliaal)).
- On Android/Termux, cleaning up leftover processes no longer fails after every turn ([#20984](https://github.com/can1357/oh-my-pi/issues/20984), [#20991](https://github.com/can1357/oh-my-pi/pull/20991) by [@koeria](https://github.com/koeria)).
- On Linux, a PTY command waiting at a prompt is now detected when the shell polls the terminal before reading, as bash's timed `read` and BusyBox `sh` do ([#20219](https://github.com/can1357/oh-my-pi/issues/20219)).
- The built-in `grep` now matches GNU grep more closely. Context separators appear between match groups across inputs, even with zero lines of context. With `-z`, counts, filenames and separators end with a NUL byte. In `-P` mode, `\d` matches only ASCII digits. In UTF-8 locales, POSIX classes recognize Unicode letters. If any locale named in the environment cannot be loaded, `grep` stays in the C locale. Locale-aware built-ins no longer crash on very long locale values that contain `;` ([#20986](https://github.com/can1357/oh-my-pi/pull/20986) by [@sjawhar](https://github.com/sjawhar), [#20574](https://github.com/can1357/oh-my-pi/pull/20574) by [@sjawhar](https://github.com/sjawhar), [#20927](https://github.com/can1357/oh-my-pi/pull/20927) by [@sjawhar](https://github.com/sjawhar), [#20900](https://github.com/can1357/oh-my-pi/pull/20900) by [@sjawhar](https://github.com/sjawhar), [#21027](https://github.com/can1357/oh-my-pi/pull/21027) by [@sjawhar](https://github.com/sjawhar)).
- The built-in `rg --null-data` now uses NUL terminators consistently and finds matches anchored at the end of a record. `--replace` and `--vimgrep` no longer report a spurious empty match after each line ([#20574](https://github.com/can1357/oh-my-pi/pull/20574) by [@sjawhar](https://github.com/sjawhar)).
- The built-in `sed` now matches GNU sed when several `w` commands write to the same file. It still writes to every `w` destination if a close fails or processing stops on an error ([#20957](https://github.com/can1357/oh-my-pi/pull/20957) by [@sjawhar](https://github.com/sjawhar)).
- The built-in `env`, `xargs` and `find -exec` now resolve commands the way Linux does. Directories are reported as non-executable rather than missing, and an empty command name as not found. They refuse scripts whose `#!` interpreter is missing or not executable, and refuse a shell builtin name that `PATH` has only as a directory or non-executable file. A `PATH` entry they cannot search counts as permission denied. A relative `#!` interpreter is looked up from the working directory ([#20930](https://github.com/can1357/oh-my-pi/pull/20930) by [@sjawhar](https://github.com/sjawhar), [#21025](https://github.com/can1357/oh-my-pi/pull/21025) by [@sjawhar](https://github.com/sjawhar)).
- Shell `read -t` now honors its timeout even when input never blocks, and cancelling the command stops the read ([#20795](https://github.com/can1357/oh-my-pi/pull/20795) by [@itskaism](https://github.com/itskaism)).
- On macOS, completions, spelling suggestions and autocorrection now respect the language of multilingual input. Autocorrection no longer changes words the spell checker accepts ([#12475](https://github.com/can1357/oh-my-pi/pull/12475) by [@aleister1102](https://github.com/aleister1102)).

#### Module: `@oh-my-pi/snapcompact`

##### **Fixed**
- Fixed Nerd Font icons in terminal output and session titles forcing snapcompact to fall back to text compaction ([#20999](https://github.com/can1357/oh-my-pi/issues/20999)).
- Fixed snapcompact rejecting an entire transcript when no single installed font covers every character, such as a mostly CJK transcript that also has a few Arabic, Hebrew, icon or symbol glyphs. Characters missing from the chosen font now show as `?`, starting with the rarest, if they make up no more than 5% of the visible characters ([#21004](https://github.com/can1357/oh-my-pi/pull/21004) by [@Shizuku-Yume](https://github.com/Shizuku-Yume)).

#### Module: `@oh-my-pi/tui`

##### **Added**
- Added an opt-in `codeFrame` option (`MarkdownOptions.codeFrame` / `MarkdownLook.codeFrame`) that draws code blocks with dashed hairlines instead of ``` fence rows and shows the language on the top line. The native view ignores this option ([#20913](https://github.com/can1357/oh-my-pi/pull/20913) by [@wapenshaw](https://github.com/wapenshaw)).
- The native renderer now shows blobs referenced by picker item and scope marks (`mark.blob`).

##### **Fixed**
- Resizing or scrolling a long session with many edit diffs or grep results no longer re-highlights them in bursts, because the syntax highlight cache is now limited by size rather than by entry count.
- Figures and images no longer render at half resolution on Retina iTerm2 before the window is first resized ([#20979](https://github.com/can1357/oh-my-pi/issues/20979)).
- In rxvt, Shift+Insert/Delete/Home/End now register immediately and no longer swallow the next key typed ([#21121](https://github.com/can1357/oh-my-pi/issues/21121)).
- A UI computation that throws an error now keeps reporting that error on later reads instead of returning an empty value, and one failing UI update no longer stops other pending updates ([#20625](https://github.com/can1357/oh-my-pi/issues/20625)).
- On Ghostty, images in a resumed session's scrollback now appear instead of showing as blank rows ([#20523](https://github.com/can1357/oh-my-pi/issues/20523)).
- Theme names that contain path separators are now treated as unknown themes and fall back to the default, so they can no longer load files from outside the themes directory ([#20407](https://github.com/can1357/oh-my-pi/pull/20407) by [@JamieJ5926](https://github.com/JamieJ5926)).
- Fullscreen mode now keeps your reading position when a terminal resize rewraps transcript text ([#20976](https://github.com/can1357/oh-my-pi/pull/20976) by [@camjac251](https://github.com/camjac251)).
- Docked reports and prompts now shrink to fit when the dock is taller than the terminal, so their top edges stay visible ([#20788](https://github.com/can1357/oh-my-pi/pull/20788) by [@jaredlyon](https://github.com/jaredlyon)).

#### Module: `@oh-my-pi/utils`

##### **Breaking Changes**
- Replaced the Handlebars-style prompt template engine with a strict Jinja2-subset engine that supports `{% if %}`, `{% for %}` and `{{ value | filter }}`. `prompt.registerHelper`, partials and `{{{ }}}` have been removed. Rendering an `undefined` value now throws unless the render is lenient. Interpolated values are no longer reformatted.

##### **Added**
- Added prompt composition tools: `prompt.fragment`, `prompt.doc`, named `{% block %}` anchors, empty `{% slot name %}` anchors and `prompt.filter` for custom template filters. Templates also support `sep` for separators between loop items and `??` for missing-value fallbacks. The `??` fallback treats `0`, `false` and `""` as real values.
- Added an xterm-style `convertEol` option to the `vterm` terminal. With it on, each `\n` also returns the cursor to column 0. Also added `discardScrollback()` for readers that copy rows out as they scroll off the screen.
- Added `initializeSqliteSchema(db, apply)` for SQLite schema initialization that is safe to run repeatedly. It takes a write lock only when the schema needs to change ([#17968](https://github.com/can1357/oh-my-pi/pull/17968) by [@sjawhar](https://github.com/sjawhar)).

##### **Fixed**
- Fixed recovery from a damaged store so that readable input history, session titles and recaps are kept, including records between two damaged regions ([#16144](https://github.com/can1357/oh-my-pi/pull/16144) by [@jchanghong023](https://github.com/jchanghong023)).

#### Module: `@oh-my-pi/wire`

##### **Added**
- Added the TSP `actions.swipe` prop. Dragging a node past the threshold toward a side that has an action throws the node off in that direction and sends that action.
- Added `TspPickerMark.blob`, a square picture that a picker mark shows in place of its icon and initials.
- Added the TSP picker option `flow: "up"` for `bar` searches, which lists entries upward from the bar with the first item in the bottom row. Also added the `completion` option: the text appended to the query when the selected item is accepted, shown dimmed after the query in the bar.
- Added `open` and `reveal` on agent rows to unfold a row inline as a thread, and `status` on `md` marks for fleet mention chips.
- Added the Tape timeline. An `omp.tape` column (`start`, `now`, `follow`) holds `omp.tape.lane` columns (`ref`, `name`, `kind`, `status`, `meta`), and each lane holds `omp.tape.span` rows (`t0`, `t1`, `state` of `run`/`ok`/`err`, `label`, `target`).
- Added `hub` on `omp.tray`. For hosts that don't show a tray, an `agents.open` action on the tray opens the agent hub.

---
