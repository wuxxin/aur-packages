# oh-my-pi-git

AUR-style private build of [can1357/oh-my-pi](https://github.com/can1357/oh-my-pi) (omp), of latest upstream git HEAD.

This package **is** the harness running in the mypai omp sandbox; its source checkout under `src/oh-my-pi/` is the ground truth for every harness-behavior claim made elsewhere in the workspace.

Local changes vs. upstream live here as patches. Ecosystem deltas relevant to this system's services (features to adopt, breaking changes) per upgrade is recorded in [CHANGELOG.md](CHANGELOG.md) (privacy-neutral, consumable by other mypai infrastructure).

## Local modifications to upstream omp

| Patch | What it does | Upstream touchpoint |
|---|---|---|
| `use-system-opus-pcre2.patch` | Links the system shared `libopus` and `libpcre2-8` instead of building vendored copies: adds a `LIBOPUS_DYNAMIC=1` env + `opusic-sys-dynamic.patch` crate annotation in `MODULE.bazel`, flips `PCRE2_SYS_STATIC` to `0`, and extends the addon verifier's allow-list (`GLIBC_ADDON_NEEDED`) with `libopus.so.0`/`libpcre2-8.so.0` — upstream added a check that rejects any DT_NEEDED outside glibc, assuming static vendored libs; our shared-lib links are intentional. | `MODULE.bazel`, `bazel/patches/opusic-sys-dynamic.patch` (new file — the one prepare() re-creates; see maintenance note), `scripts/bazel-natives.ts` |
| `tree-sitter-no-strict-aliasing.patch` | `-fno-strict-aliasing` for the tree-sitter 0.25 runtime and every statically linked grammar crate: tree-sitter's `array.h` type-puns `Array(T)*` through `Array(void)*`, which miscompiles under `-O2 -fstrict-aliasing` (e.g. tree-sitter-haskell scanner segfault). Fixed upstream only in tree-sitter 0.26.x; the runtime pinned here is 0.25.10. | `MODULE.bazel` crate annotations |
| `skip-native-embed-for-aur.patch` | Honors `PI_SKIP_NATIVE_EMBED=1` in `compile-binary.ts` so native addons ship as loose `.node` files next to the binary (loader falls back to the executable dir) — required for packageable, inspectable installs. | `packages/coding-agent/scripts/compile-binary.ts` |
| `external-relay-extension-for-aur.patch` | Honors `PI_EXTERNAL_RELAY_ZST` / `PI_EXTERNAL_RELAY_ZST_OUT` in `embed-relay-extension.ts` so the zstd-compressed Chrome browser-relay bundle ships as `/usr/share/oh-my-pi/browser-relay-extension.json.zst` instead of being embedded inside the `omp` binary, keeping `omp browser-relay install` and in-place sync identical to upstream. | `packages/coding-agent/scripts/embed-relay-extension.ts` |
| `relative-json-asset-paths.patch` | Makes compiled-binary asset ids relative to the build root (`omp-json-asset:` plugin + legacy virtual module), so the installed binary embeds no absolute checkout path. | `packages/coding-agent/scripts/json-parse-plugin.ts`, `legacy-pi-virtual-module.ts` |
| `builtins-perl-charnames-compile-data.patch` | Adds `"src/perl/*.zst"` to the builtins crate's Bazel `compile_data`: upstream `03afeb2960c` embedded Perl's UCD names table via `include_bytes!("charnames.zst")` without exposing it to Bazel, so `//crates/builtins:builtins` fails under any bazel build. **Drop when fixed upstream** (their CI evidently doesn't exercise this target). | `crates/builtins/BUILD.bazel` |

PKGBUILD specifics (not patches): tag-based `pkgver()` via `git describe --long --tags`; JDK-21 pin for Bazel 9;
`USE_BAZEL_VERSION=latest` + `CARGO_BAZEL_REPIN=1 bazel fetch @crates//...` in `prepare()` (crate annotations change
the crate graph); `PI_SKIP_NATIVE_EMBED=1 RELEASE_TARGETS=linux-x64` release build; completion generation from the
built binary; Python wheels (`omp-rpc`, `robomp`) installed into system site-packages.

## Maintenance: updating to a new upstream HEAD

Run from this directory. The full procedure, so it can be repeated mechanically each iteration:

1. **Checksums / fetch:** `updpkgsums` (fetches the git source; patch sums are the only real content). The bare
   mirror `./oh-my-pi/` is makepkg's fetch target — update it first: `git -C oh-my-pi fetch --tags origin main`.
2. **Diff window for the changelog:** read the installed version's commit from its pkgver (`…g<sha>` suffix). From
   the mirror, take `git -C oh-my-pi log --oneline <last-sha>..main`; inspect HEAD content with a scratch worktree
   (`git -C oh-my-pi worktree add scratch/omp-head-wt main`). Curate user-facing content from
   `packages/coding-agent/CHANGELOG.md` at HEAD: the `[Unreleased]` section plus every release newer than the
   installed tag — that file is the authoritative, already-curated upstream changelog.
3. **Patch regeneration:** do not hand-fix offsets. On a clean checkout of HEAD (worktree), create a snapshot chain
   on a temp branch: for each patch in PKGBUILD `prepare()` order → `patch -p1`, `git add -A`, `git commit`; the
   regenerated patch is `git diff <prev-sha> <new-sha>` — capture each snapshot's SHA with `git rev-parse HEAD`
   immediately after committing; a literal `HEAD` variable self-compares and yields empty diffs (which then look like
   "patch merged upstream" — verify against clean HEAD via `git show <head>:<file>` before concluding any patch is
   no longer needed). Check each patch's output for "Reversed (or previously applied)"; a silent clean apply on the
   first pass followed by empty diffs means the comparison was broken, not that upstream absorbed it. Verify applying
   all regenerated patches onto clean HEAD yields a tree identical to the chain tip (`git write-tree` == chain-tip
   tree). Replace the old files, `updpkgsums`, `makepkg --printsrcinfo > .SRCINFO`.
4. **Build hygiene:** a full build needs a pristine checkout: `rm -rf src/oh-my-pi pkg`. makepkg reuses a VCS working
   copy and its reset does not remove untracked files; worse, when the computed pkgver is unchanged it skips the
   update entirely — then `prepare()` re-applies onto an already-patched tree ("Assume -R? / already exists"). A
   probe build (`makepkg --nobuild`) leaves exactly this residue. To keep Bazel's incremental caches (full rebuild
   ~40 min; warm resume minutes), reset the reused checkout surgically instead: `git -C src/oh-my-pi checkout --
   <each patched file>` and delete files the patches create (`bazel/patches/opusic-sys-dynamic.patch`); never
   `git clean -fd` there — it holds Bazel output dirs.
5. **Changelog:** append a new dated entry at the top of `CHANGELOG.md` — version range, commit range, curated
   system-relevant changes (breaking first). Keep it privacy-neutral: no hostnames/users; refer to "the mypai
   sandbox", "the LifeOS hooks bridge". Other infrastructure consumes that file.
