# oh-my-pi-git

AUR-style private build of [can1357/oh-my-pi](https://github.com/can1357/oh-my-pi) (`omp`), tracking upstream `main`.

Upgrade history, upcoming changes, and maintenance/patch-regeneration workflow live in
[`../research/oh-my-pi-status-summary.md`](../research/oh-my-pi-status-summary.md) (paired with auto-generated
upstream details in [`../research/oh-my-pi-status.md`](../research/oh-my-pi-status.md)).

## Local modifications to upstream omp

| Patch | What it does | Upstream touchpoint |
|---|---|---|
| `use-system-opus-pcre2.patch` | Links the system shared `libopus` and `libpcre2-8` instead of building vendored copies: adds `LIBOPUS_DYNAMIC=1` + `opusic-sys-dynamic.patch` crate annotation in `MODULE.bazel`, sets `PCRE2_SYS_STATIC=0`, and extends the addon verifier's `GLIBC_ADDON_NEEDED` allow-list with `libm.so.6` (part of `glibc`), `libopus.so.0`, and `libpcre2-8.so.0`. | `MODULE.bazel`, `bazel/patches/opusic-sys-dynamic.patch` (new file), `scripts/bazel-natives.ts` |
| `tree-sitter-no-strict-aliasing.patch` | Adds `-fno-strict-aliasing` for the tree-sitter 0.25 runtime and statically linked grammar crates to avoid miscompilation of `array.h` type-punning under `-O2 -fstrict-aliasing` (fixed upstream only in tree-sitter 0.26.x). | `MODULE.bazel` crate annotations |
| `skip-native-embed-for-aur.patch` | Honors `PI_SKIP_NATIVE_EMBED=1` in `compile-binary.ts` so native addons ship as loose `.node` files next to the binary instead of being embedded. | `packages/coding-agent/scripts/compile-binary.ts` |
| `external-relay-extension-for-aur.patch` | Honors `PI_EXTERNAL_RELAY_ZST` / `PI_EXTERNAL_RELAY_ZST_OUT` in `embed-relay-extension.ts` so the zstd-compressed Chrome browser-relay bundle ships as `/usr/share/oh-my-pi/browser-relay-extension.json.zst` instead of inside the `omp` binary. | `packages/coding-agent/scripts/embed-relay-extension.ts` |
| `relative-json-asset-paths.patch` | Makes compiled-binary asset IDs relative to the build root (`omp-json-asset:` plugin + legacy virtual module), so the installed binary embeds no absolute checkout path. | `packages/coding-agent/scripts/json-parse-plugin.ts`, `legacy-pi-virtual-module.ts` |
| `transcription-forward-model-headers.patch` | Forwards `model.headers` on OpenAI-compatible `/audio/transcriptions` requests so local router endpoints receive custom attribution headers (e.g. `x-client-id`). | `packages/ai/src/transcription/openai-transcriptions.ts` |

**PKGBUILD specifics (not patches):** tag-based `pkgver()` via `git describe --long --tags`; JDK-21 pin for
Bazel 9; `USE_BAZEL_VERSION=latest` + `CARGO_BAZEL_REPIN=1 bazel fetch @crates//...` in `prepare()`;
`PI_SKIP_NATIVE_EMBED=1 RELEASE_TARGETS=linux-x64` release build; shell completion generation from the built
binary; Python wheel (`omp-rpc`) installed into system site-packages (with source + wheel copied to
`/usr/share/oh-my-pi/python/omp-rpc/`).
