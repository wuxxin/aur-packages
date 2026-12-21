# Signal (`signal-cli` & `libsignal-client`) — system-facing status summary & upgrade log

What each **`signal-cli`** and **`libsignal-client`** (`signalapp/libsignal`) upgrade brings to **our system**
(the mypai Signal I/O plane: `mypai-signal-cli` JSON-RPC HTTP/SSE daemon on `:20888` confined by `signal.yml`,
`mypai-principal-gateway` Signal channel adapter for informs, approvals, polls, asks, reactions, voice notes,
attachments, quotes/replies, typing indicators, and `signal-ctl`). Privacy-neutral by design: no hostnames,
users, phone numbers, or home paths. Entries are append-only at the top, one per upgrade wave.

Raw installed-vs-AUR/upstream status, `signal-service` pin checks, extracted `signal-cli` `CHANGELOG.md` notes,
and filtered commit logs are auto-generated in [`signal-status.md`](./signal-status.md).

---

## Maintenance: tracking & upgrading `signal-cli` + `libsignal-client`

Run from `submodules/aur-packages/`:

1. **Refresh upstream & AUR status, regenerate raw delta dump:**
   ```bash
   python scripts/update-signal-status.py --days 30 --write
   ```
   This checks installed versions (`pacman -Q signal-cli` and `pacman -Q libsignal-client`), queries AUR RPC v5 for
   latest AUR releases, checks `signal-cli`'s `gradle/libs.versions.toml` `signal-service` pin, updates lightweight
   blobless caches under top-level `scratch/{signal-cli,libsignal}.git`, and writes `research/signal-status.md`.
2. **Draft / finalize the top entry in this file (`research/signal-status-summary.md`):**
   - Review `research/signal-status.md` (especially **Installed vs. AUR & Upstream Status**, **JNI Compatibility
     Check**, `signal-cli` `CHANGELOG.md` entries, and `libsignal` `rust/bridge/jni` + `rust/protocol` + `rust/net`
     changes).
   - Maintain an **Upcoming (preview)** entry before upgrading; once upgraded and verified with `signal-ctl test`,
     convert it into a dated finalized entry.
3. **AUR upgrade order (CRITICAL — JNI ABI coupling):**
   - AUR `signal-cli` compiles against the installed system JAR (`/usr/share/java/libsignal-client/libsignal-client.jar`).
   - Always upgrade **`libsignal-client` first**, then build/upgrade **`signal-cli`** against it so the Java/JNI
     native bridge matches cleanly (never leave an older `signal-cli` running against a bumped `libsignal-client`
     major/minor JNI signature change).
   - After installing, restart `mypai-signal-cli.service` (and `mypai-gateway.service` if SSE reconnects need a clean
     handshake) via Principal Gateway and verify with `signal-ctl test`.

---

## 2026-12-21 — `signal-cli 0.14.10 → 0.14.11` & `libsignal-client 0.106.1 → 0.108.8`

Upgraded and live-verified post-reboot: **`signal-cli` `0.14.10-1 → 0.14.11-1`** (`v0.14.10..v0.14.11`, +23 commits,
2026-12-07; +7 unreleased commits on `master`) and **`libsignal-client` `0.106.1-1 → 0.108.8-1`** (upstream already
at `v0.110.0`, +135 commits total ahead of `v0.106.1`). Curated for this system; raw changelogs and JNI pin checks
live in [`signal-status.md`](./signal-status.md).

### Breaking / compatibility — audited & hardened (Phase 11 Track 1)

- **Upgraded `libsignal-client` (`0.108.8-1`) together with `signal-cli` (`0.14.11-1`):** `signal-cli` `v0.14.11`
  updates `signal-service` (`2.15.3_unofficial_157` → `2.15.3_unofficial_158`) and AUR builds `signal-cli` against
  `/usr/share/java/libsignal-client/libsignal-client.jar`. Both upgraded cleanly and verified healthy (`mypai-signal-cli`).
- **Stricter outbound validation in `signal-cli 0.14.11` (audited & hardened in `src/mypai/gateway/channels/signal.py`):**
  - **Mentions & text styles (`#2167`, `#2170`):** Audited `parse_markdown_to_signal_styles()` UTF-16 code-unit offsets,
    added defensive `validate_signal_text_styles()` bounds guard before `send`, and added multibyte/ZWJ/flag/keycap/
    `sanitize_signal_text` regression tests in `tests/unit/test_gateway_signal.py`.
  - **Poll validation (`#2174`):** Added `prepare_signal_poll()` in `SignalChannel.send_poll()` enforcing UTF-16 code-unit
    limits (`<=200` question, `<=100` per option, `2..10` non-empty options, surrogate-safe truncation) with unit tests.
- **Kyber pre-key & SVR2 hardening (`v0.14.11`, `libsignal 0.108.0`):** Rejects reused base keys for last-resort
  Kyber pre-keys (`#2176`, `a1e65d04`) and removes old staging SVR2 enclaves (`6826c8d8`, `41b549ee`).

### Direct `mypai` Signal feature & Stage 6 adoption notes (`signal-cli 0.14.11`)

- **Zero missed SSE events on gateway startup/reconnect (`#2166`, `#2171`):** Buffers SSE events received before the
  first client connects (`c38fd445`) and normalizes the `account` query parameter on the SSE endpoint (`6c69d3d2`).
  Verified compatible with `SignalChannel._sse_loop()` (`Last-Event-ID` + Postgres `record_inbound_dedup`) with a
  reconnect-replay regression test.
- **JSON-RPC ergonomics & metadata (`#2169`, `#2172`, `#2168`):** Accepts a single-element list for single-value
  JSON-RPC params (`b1389cca`), exposes `isUnidentifiedSender` in receive JSON (`e75ed24b` — propagated to
  `InboundEvent.is_unidentified_sender` in `channels/{base,signal}.py`), and accepts recipient ACIs without dashes
  (`67449bba`).
- **Private replies in groups (`3831de1d`, `--quote-group-id`):** Evaluated and **skipped** — `parse_signal_envelope()`
  enforces a strict 1:1 owner-DM boundary and drops all group messages (`groupInfo` / `groupV2`).
- **Retired legacy `signal-cli-rest-api-git/`:** Deleted unused `submodules/aur-packages/signal-cli-rest-api-git/`
  packaging and cleaned up `README.md` and `scripts/update-activity.py`.
- **Storage & typing fixes (`bf6958f0`, `d66170c1`, `#2173`, `c6a76c1d`):** Fixes SQLite storage transaction issues,
  stops sending typing indicators when disabled in config, fixes self-recipient username updates, and adds a default
  uncaught exception handler (`fdc61f09`).
- **Unreleased on `signal-cli master` (`v0.14.11..c4f560c97`, +7 commits):** Restores DBus group-update signals
  (`#2189`) and sets `LC_CTYPE=C.UTF-8` in native builds (`#2190`).

### `libsignal-client` protocol & capability horizon (`v0.106.2` – `v0.110.0`)

- **In AUR `0.108.8-1` (`v0.106.2..v0.108.8`):**
  - **Post-quantum & protocol:** Updates SPQR to `v1.7.0` (`8be00c28`), BoringSSL to `v5.4.0` (`bd0b803e`), validates
    KEM public keys before encapsulating (`8dc62b02`), rejects prekey messages to own base key (`a1e65d04`), adds
    negative test for tampered `SenderKeyMessage` signatures (`809eecd2`), and adds `privateReplyGroupRecipientId`
    validation (`b2f93b8a`).
  - **Profiles, pre-keys & backups:** Profiles v2 encryption & validation updates (`68ba4f58`, `06bc5961`, `6e01c6a2`),
    auth/unauth `getProfile()`/`setProfile()`, avatar upload/delete/TTL typed APIs, `UnauthProfilesService.getCapabilities()`
    (`4bbedf68`), `AuthKeysService.getPreKeys` (`10c482a2`), `UnauthKeysService.GetPreKeys` over gRPC (`57764c72`),
    and backup schema additions (`deletedTombstone`, `hiddenAtTimestamp`, group member delete data).
- **Upstream ahead of AUR (`v0.109.0..v0.110.0`):**
  - **PQ device provisioning** (`8e12b152`, `v0.110.0`), JNI runtime method-signature optimization (`25d6921e`),
    new server roots (`86b765e0`, `v0.109.2`), `AuthCredentialService.getSenderCertificates` (`8110e25c`),
    `UnauthKeysService.checkIdentityKeys` (`637a5a64`), `AuthDevicesService.changeDevicePassword` (`264d4d68`),
    `profiles v2` etag computation (`6fe7890f`), and `Accept-Language` formatting fix in Java (`4d51274b`).

---

## 2026-12-21 — Baseline established (`signal-cli 0.14.10-1`, `libsignal-client 0.106.1-1`)

- Established automated upstream tracking for `AsamK/signal-cli` and `signalapp/libsignal` via
  `scripts/update-signal-status.py`.
- Current live host stack runs pure `signal-cli 0.14.10-1` JSON-RPC daemon (`:20888`, `mypai-signal-cli.service`,
  retiring legacy `signal-cli-rest-api` `:20889` in Phase 8) linked against `libsignal-client 0.106.1-1`.
