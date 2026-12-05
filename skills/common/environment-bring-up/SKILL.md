---
name: environment-bring-up
description: Deterministically bring up and verify the WT Media local runtime environment (Cloud, Local Agent, BitBrowser, packaged Desktop DMG) from latest source before any M2-B acceptance or manual verification session. Use whenever a session needs a known-good, current environment and must not trust leftover or stale processes.
---

# WT Media Environment Bring-Up

Use this skill at the start of any acceptance, manual verification, or manual-fix session that needs the local WT Media runtime. The environment must be **deterministic**: latest source, forced restarts, one fixed database, and every gate green before a human touches the packaged Desktop app.

## Why deterministic

Leftover processes and stale builds cause non-reproducible failures ("works in API, fails in the packaged app", "different error every login"). The two concrete hazards this skill eliminates:

- `scripts/dev/local_env.py` historically returned early when a service was already healthy, so **an old Cloud/Agent process kept running after new commits**.
- Multiple historical databases and ad-hoc DSNs make runs non-identical.

## Preconditions

- All four repos present: `wt-media-cloud`, `wt-media-agent`, `wt-media-desktop`, `wt-media-workspace`.
- Check the local MySQL target in Cloud `config/database/primary.toml`. Verify the database used by the migration and Cloud startup before acceptance.
- Check the BitBrowser target in Agent `config/agent.toml` (`bitbrowser.api_url`) and any effective override. Confirm BitBrowser's local API setting, listening interface and Agent connectivity separately.
- Toolchains: Go, Python venv (`wt-media-agent/.venv`), Cargo/Tauri.
- One fixed DSN: `wt_media_cloud`. Do not switch to `wt-media-cloud`, `wt_media_acceptance`, or any other schema.

## Procedure

From the Workspace root run `bin/control.sh start`. Use `bin/control.sh status` and the startup output to identify each instance, PID and probe address. Match the PID to its listening interfaces (macOS `lsof -nP -a -p <PID> -iTCP -sTCP:LISTEN`, Linux `ss -ltnp`). Check both IPv4 and IPv6.

Before relying on any process, enforce freshness:

1. **Force-stop stale processes.** Kill any running Cloud or Local Agent belonging to this acceptance environment and remove its stale PID files. Identify a Desktop-managed Agent by its parent and readiness report. A "healthy" process is NOT fresh just because it answers health checks.
2. **Rebuild from latest source.** In order:
   - Cloud migrations (`wt-media-cloud/scripts/migrate.sh`);
   - Cloud server (`go run ./cmd/server`);
   - Compose Worker 与 Compose Scheduler（由统一入口管理 PID、构建和停止；仅健康 API 无法执行任务）；
   - Local Agent（正式 `wt_media_agent.local_main`，统一入口设置 `WT_MEDIA_AGENT_RUN_RUNNER=true`；`local_api.server` 仅健康服务不能代替传输循环）；
   - Front-end dev servers: from Cloud `web/`, Cloud Web (`npm run dev`) and Desktop (`npm run dev:desktop`). Check their reported loopback listeners and `/api` proxy targets against `vite.config.js` and `vite.config.desktop.js`;
   - Desktop frontend via `wt-media-workspace/scripts/build-desktop-frontend.sh` and DMG via `cargo tauri build --bundles dmg --no-sign`;
   - Regenerate Cloud desktop artifacts (`npm run build:desktop`).
3. **Freshness gate.** Confirm each running artifact was built after the latest source commit it contains (compare process start time and build artifact mtime against `git log -1 --format=%ci` in the owning repo). If any artifact is older than its source, restart/re-build it. Do not proceed with a stale Cloud or Agent.
4. **Mount and launch** the freshly built DMG. The harness does this itself: it attaches the DMG at a private mountpoint under its runtime dir (`<runtime-dir>/desktop-review-mount`), verifies that this path is actually mounted and its version record matches the finalized bundle, then opens the product-named app bundle (currently `起飞.app`). A busy prior mount stops launch; it is never overlaid with another image. The legacy `dmg-mount` is left untouched when macOS retains a ghost mount there.
5. **Verification gates** — all must pass, no partial-pass shortcut:
   - Cloud `GET /api/v1/health` → `{"errcode":0}`;
   - Agent `GET /healthz` and `GET /api/v1/status` → `bitbrowser_status == "normal"`;
   - Both dev servers answer at their own reported address with the matching entry (`/src/apps/cloud/main.ts` for Web, `/src/apps/desktop/main.ts` for Desktop) plus Vite's `@vite/client` marker;
   - Desktop assets present, and **no** loopback Cloud API base baked into the built chunks — the packaged app resolves its origin at run time from `Contents/Resources/resources/desktop.production.toml` (`cloud.base_url`, injected via `get_public_config`). Measured 2026-10-10 on a clean-tree build: 0 hits across all 34 `assets/*.js`;
   - DMG exists, non-empty, freshly built, and mounted;
   - Send a CORS preflight to the resolved Cloud target with the actual WebView request Origin. Verify `Access-Control-Allow-Origin` matches it and `Access-Control-Allow-Credentials` is `true`. Check the effective Desktop CSP permits that target and verify the protected operation with the intended identity;
   - **Login smoke** `POST /api/v1/auth/login` with a known-good account and `replace_existing: true` → `errcode 0`. Known convention: `admin/admin123`; acceptance operator is `operator01` with password reset to `operator01`. If the credential is unknown, reset it via the admin `POST /api/v1/users/:user_id/reset-password` flow before continuing.

## Known packaged Desktop login failure patterns

Reuse these prior conclusions instead of re-debugging them:

- UI shows `服务器返回格式错误` / `服务器响应格式错误`: the packaged Desktop resolved a relative `/api/v1` against the Tauri asset protocol instead of Cloud. The base is **not** baked into the chunk — it arrives at run time through `get_public_config`. Check the shell injected it before the WebView mounted: a missing `cloud.base_url` in the bundle's `desktop.production.toml`, or a `setDesktopCloudOrigin` that never ran, makes `defaultApiBase()` throw rather than fall back to a local default.
- Wrong password / account disabled returns `errcode 11001` with message `请先登录或凭证已过期` — this is the generic auth-failed message, NOT a session message. If the operator cannot log in, the credential is wrong or disabled; reset via admin `POST /api/v1/users/:user_id/reset-password` (convention: reset password equals the username, e.g. `operator01`/`operator01`).
- Valid credentials with an existing session return `errcode 20010 当前账号已在其他位置登录`; the client must resend with `replace_existing: true`. The Desktop `LoginPage` already handles this — verify the flow, do not treat 20010 as a hard failure.
- Login "works from curl but fails in the packaged app": compare the app's resolved Cloud origin with `csp_connect_src` in the effective Desktop config, check the preflight for this WebView's Origin, and verify the running Cloud build (a stale `go run` process serves old routes).
- Before reopening a rebuilt DMG: stop old `wt-media-desktop-shell` processes and detach the task's `<runtime-dir>/desktop-review-mount`. Do not unmount unrelated user images. A legacy busy/ghost `dmg-mount` must not be reused as proof that the fresh image is mounted.
- Environment non-determinism from multiple historical databases: always use the single fixed DSN `wt_media_cloud` and never switch to `wt-media-cloud`, `wt_media_acceptance`, or other schemas.

## Failure handling

If any gate fails: **stop**, collect the exact error (Cloud/Agent log under the harness runtime dir, page console, HTTP response), fix the root cause, then re-run the full `all` flow from the top. Never declare the environment ready when a gate is skipped or faked; never reuse a process that was only partially re-verified.

## Evidence

Record the bring-up run (commands, expected vs actual per gate, PASS/FAIL, related commit/diff) under `wt-media-workspace/delivery/active/<CHG>/evidence/` as acceptance evidence, matching the CHG evidence format.

## Boundaries

- This skill prepares and verifies the environment; it does not perform product acceptance or runtime implementation.
- It is tooling-only and never changes runtime code beyond what the owned harness scripts do.
