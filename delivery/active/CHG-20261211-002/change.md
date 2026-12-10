---
id: CHG-20261211-002
parent: delivery/milestones/M-platform-runtime.md#阶段二真实平台探针与评论互动-api-双模落地
status: VERIFYING
depends_on: ["CHG-20261211-001"]
affected_repos: ["wt-media-agent", "wt-media-workspace"]
risk: H
---

# CHG-20261211-002：B 站与百家号评论同步/互动双模 API 化与无头执行升级

## Change

在 `CHG-20261211-001` 底座之上（同一分支 `feat/platform-runtime-unification`），完成 [M-platform-runtime](../../milestones/M-platform-runtime.md) 阶段二核心工程改造：为 B 站与百家号补齐基于公共 `BasePlatformApiClient`（`DirectHttpTransport` / `BrowserPageTransport`）的评论同步与互动原子 API（含 B 站 WBI 动态签名与 CSRF 校验），并将 `InteractionLoop` 升级为 **无窗 `DIRECT_API` 优先 → 无头 `BROWSER_API` 降级自愈** 双模架构，彻底告别对脆弱假 ARIA DOM 的强依赖并落实后台自动执行恒无头铁律。

### 范围与红线

- **明确不改**：
  - 不修改 `wt-media-cloud` 数据库表结构、OpenAPI 契约与 `wt-media-desktop` 代码；
  - 严格保留现有 `InteractionStore` SQLite 日志幂等、Cloud 分步授权/回执、以及写操作结果不明时的 `result_uncertain` 保护；
  - 保留 `dom/interaction_page.py` 作为 `BROWSER_UI` 回退实现与隔离浏览器测试兼容。
- **核心约束**：
  1. 后台 `COMMENT_SYNC` 与 `INTERACTION` 自动执行优先走无窗 `DIRECT_API`（复用 `AccountSessionStore` + Profile 代理/指纹），失效或触发风控时自动降级**无头 `BROWSER_API`** 并回刷加密缓存，严禁后台自动弹出有头窗口；
  2. 所有写操作（评论/回复/置顶/取消置顶/删评/点赞）写前强制核验当前实时 UID 与 CSRF 凭证，遇 `-101`/`-111`/`-412`/`-352` 等登录或风控错误安全止损上报 `awaiting_human`，提交后响应异常一律落 `result_uncertain` 禁止盲目重试；
  3. 仅对真实平台做**只读探针**验证 WBI 评论读取接口，严禁对真实线上作品发送写操作污染数据。

### 按序执行任务

- [x] **Task 1 (`wt-media-agent`)：升级双模传输栈 `post_form` / `post_json` 与 B 站 WBI 签名** — 完善 `platforms/core/api_client.py` 的表单/JSON POST 与 `cookie_value()` 能力（`DirectHttpTransport` 与 `BrowserPageTransport` 行为对称）；新增 `platforms/bilibili/wbi.py`（WBI `mixin_key` 与 `w_rid` 签名及内存 TTL 缓存），并通过实机只读探针验证 `/x/v2/reply/wbi/main`。
- [x] **Task 2 (`wt-media-agent`)：实现 B 站与百家号评论/互动原子 API** — 在 `platforms/bilibili/api.py` 实现 `read_comments`、`post_comment`、`pin_comment`、`delete_comment`、`like_work`、`favorite_work`；在 `platforms/baidu/api.py` 实现 `read_comments`（基于实测 `/pcui/comment/list?page=&size=`）及 `reply_comment`、`pin_comment`、`delete_comment`；严格做错误码归一化与 `result_uncertain` 保护。
- [x] **Task 3 (`wt-media-agent`)：落地双模互动执行器并接入 `InteractionLoop` 与 `bootstrap`** — 在 `platforms/{bilibili,baidu}/interaction.py` 提供 `DIRECT_API` / `BROWSER_API` 双模执行驱动；升级 `runner/interaction.py` 与 `bootstrap/app.py` 接入 `session_cache` 与 API 优先调度（缓存命中零开窗，失效降级无头浏览器并回刷缓存），保持现有全部运行时/浏览器测试 100% 兼容。
- [x] **Task 4 (`wt-media-agent` & `wt-media-workspace`)：补齐单测、配置一致性守卫与全量门禁验证** — 新增 `tests/test_interaction_api.py`（覆盖 WBI 签名、B 站/百度评论解析、写动作幂等与风控/uncertain、双模降级与缓存回刷、以及 `account_cookie.DOMAINS == COOKIE_DOMAINS` 一致性断言）；全量通过 `bash scripts/test.sh`、`tests/browser/` 与 Workspace 治理门禁。

## Done When

- [x] `platforms/bilibili/wbi.py` 实现标准 WBI 签名并实测只读拉取 `/x/v2/reply/wbi/main` 返回 `code=0`。
- [x] `platforms/bilibili/api.py` 与 `platforms/baidu/api.py` 完整提供评论同步与互动原子 API，并在 `DirectHttpTransport` 与 `BrowserPageTransport` 双模下对称运行。
- [x] `InteractionLoop` 在 `AccountSessionStore` 命中时可零开窗完成评论同步与互动执行；失效/风控时自动降级无头 `BROWSER_API` 并回刷缓存，不弹有头窗口。
- [x] `wt-media-agent` 全量 `bash scripts/test.sh`、`tests/browser/`、`tests/test_dependency_boundaries.py`（R1–R14）及 Workspace 治理门禁全部退出 0。

## 执行期补充与验收记录

- **代码提交**：`wt-media-agent` 分支 `feat/platform-runtime-unification` 提交 `618c8a5`（19 files changed，含 `CHG-20261211-001` 实机只读探针修正与 `CHG-20261211-002` 全量实现）。
- **实机只读探针实测记录（2026-12-11，零写入操作）**：
  - B 站 Profile `2164abe178114ee8ade80f97ee70d02f`（`B站_2级号`，`socks5` 代理，**零开窗 `DIRECT_API`**）：`BilibiliApi.read_comments("170001", "284121789", max_pages=1, max_sub_pages=1)` 经 WBI 签名拉取 `/x/v2/reply/wbi/main` 返回 420 条评论，全部通过 `runner.interaction_steps.comment_snapshot` 契约校验。
  - 百家号 Profile `2010824dc9b64b8389b248e35cd4c342`（`百家号_百变小灵`，无头开窗且验证 `closed=True`）：`GET /pcui/comment/list?page=1&size=5` 返回 `status=200, errno=0, data.reply_list`。
- **实测验证结果**：
  - `cd ../wt-media-agent && PYTHONPATH=src .venv/bin/python -m unittest tests/test_interaction_api.py tests/test_interaction_runtime.py tests/test_interaction_human.py tests/test_dependency_boundaries.py`：79/79 通过（exit 0，含 R1–R14 AST 守卫）。
  - `cd ../wt-media-agent && bash scripts/test.sh`：1,134/1,134 通过（exit 0，54.873s）。
  - `cd ../wt-media-agent && PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser`：130/130 通过（exit 0，225.701s）。
  - Workspace 治理门禁（`docs/check.py`、`verify_delivery_governance.py`、`verify_ai_workspace.py`、`verify_skills.py`、`verify_m0_config.py`）：全部退出 0。
