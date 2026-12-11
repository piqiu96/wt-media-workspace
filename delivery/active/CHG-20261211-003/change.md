---
id: CHG-20261211-003
parent: delivery/milestones/M-platform-runtime.md#阶段三按需演进扩展与旧代码退场
status: VERIFYING
depends_on: ["CHG-20261211-002"]
affected_repos: ["wt-media-agent", "wt-media-cloud", "wt-media-workspace"]
risk: H
---

# CHG-20261211-003：阶段三扩展（LocalBrowserDriver / 匿名代理池 / B 站 UPOS 直传 / 小红书适配）与旧代码退场

## Change

在 `CHG-20261211-001` 与 `CHG-20261211-002` 基础上（同分支 `feat/platform-runtime-unification`），完成 [M-platform-runtime](../../milestones/M-platform-runtime.md) 阶段三全部扩展能力，并同步清理重构后历史遗留与重复实现：

1. **旧代码同步退场 (`wt-media-agent`)**：将 `ProfileHttpError` / `profile_proxy` 收敛至 `platforms/core/` 并彻底删除冗余的 `services/browser/http.py`；修复 `scripts/verify/smoke_frozen_browser.py` 的旧导入路径（`drivers.browser.session`）；清理 `tests/test_dependency_boundaries.py` 过期注释（`local_api/server.py` 的 `urlrequest` 经 `test_patch_targets.py` 核实为 `proxy_extract_response` 冻结外网提取接缝，予以保留）。
2. **`LocalBrowserDriver` 完整落地 (`wt-media-agent`)**：在 `drivers/browser/local_chromium.py` 完整实现 `BrowserRuntimeDriver`（独立 Profile 目录、代理/UA 隔离、无头/有头本地 Chromium 进程与 DevTools 端口生命周期管理），并在 `runtime/config.py` / `bootstrap/app.py` 支持 `browser_driver = "bitbrowser" | "local_chromium"` 切换（默认 `bitbrowser`），附真机无头 Chromium 集成测试。
3. **Cloud `usage_type = anonymous_pool` 代理池与 Agent `ProxyResolver` 接线 (`wt-media-cloud` + `wt-media-agent`)**：
   - `wt-media-cloud` 新增前向迁移 `20261211_140_proxy_usage_type.sql`（`proxies.usage_type`，默认 `profile_bound`，支持 `anonymous_pool`），禁止匿名池代理被绑定到运营账号 Profile，暴露 `GET /api/v1/cloud-agent/anonymous-proxies`，并在 `web/src/modules/proxy/pages/ProxyPage.vue` 展示与配置代理用途；
   - `wt-media-agent` 新增 `AnonymousPoolProxyResolver`（`ACCOUNT_READ`/`ACCOUNT_WRITE` 仍严格同源绑定所属 Profile 代理，仅 `ANONYMOUS` 在 Profile 直连时轮询降级至 Cloud `anonymous_pool`）并接入 `BilibiliMetricsCollector`。
4. **B 站 UPOS `DIRECT_API` 可选高速投稿与创作者列表批量指标 (`wt-media-agent`)**：
   - 基于实机只读探针（`GET member.bilibili.com/x/web/archives?status=pubed` 返回 `code=0` 及全量 6 项指标）新增 `BilibiliApi.read_creator_archives()`；
   - 新增 `platforms/bilibili/direct_publisher.py`（UPOS 分片直传 + 封面上传 + `/x/vu/web/add/v3` 提交，具备 `bili_jct` 校验、预约 `dtime` 与 `result_uncertain` 保护），挂接至 `BilibiliPublisher.publish(..., method=PublishMethod.API)`（默认仍保持 `PublishMethod.BROWSER`）。
5. **小红书自治平台包 `platforms/xhs/` 开放 (`wt-media-agent`)**：
   - 对称落地 `platforms/xhs/{manifest,rules,api,identity,metrics,publisher,publication_check,interaction,adapter}.py` 与 `platforms/xhs/dom/{selectors,publish_page,interaction_page}.py`，注册至 `PlatformRegistry`、`account_cookie.DOMAINS` 与 `local_api` 账号检查；当前作为独立平台包骨架交付（Cloud 侧发布/指标/互动协议待业务正式启用小红书时按需接入），证实扩展新平台**零改动 `runner/`**。

### 按序执行任务

- [x] **Task 1 (`wt-media-agent`)：旧代码退场清理** — 迁移 `ProfileHttpError` / `profile_proxy` 至 `platforms/core/`，删除 `services/browser/http.py`，修复 `scripts/verify/smoke_frozen_browser.py` 与过期测试引用（`local_api/server.py` `urlrequest` 为冻结代理提取接缝保留）。
- [x] **Task 2 (`wt-media-agent`)：`LocalBrowserDriver` 完整实现与真机 Chromium 测试** — 完成 `drivers/browser/local_chromium.py`、`runtime/config.py` 与 `bootstrap/app.py` 驱动切换配置，补齐真机无头 Chromium 启停单测。
- [x] **Task 3 (`wt-media-cloud` + `wt-media-agent`)：匿名代理池 `usage_type` 与 `AnonymousPoolProxyResolver`** — Cloud 新增迁移 `20261211_140_proxy_usage_type.sql`、后端隔离校验与 `/api/v1/cloud-agent/anonymous-proxies` 接口、前端 `ProxyPage.vue` 用途配置；Agent 接入 `AnonymousPoolProxyResolver` 与 `BilibiliMetricsCollector`。
- [x] **Task 4 (`wt-media-agent`)：B 站 UPOS `DIRECT_API` 投稿与创作者批量指标** — 实现 `platforms/bilibili/direct_publisher.py`、`BilibiliApi.read_creator_archives()` 与 `PublishMethod.API` 接线，补齐 `tests/test_bilibili_direct_publisher.py`。
- [x] **Task 5 (`wt-media-agent`)：小红书 `platforms/xhs/` 自治平台包** — 对称实现并注册 `XHS_ENTRY`，补齐 `tests/test_xhs_platform.py`，证实零改动 `runner/`。
- [x] **Task 6 (三仓联检)** — 全量通过 `wt-media-agent`（`bash scripts/test.sh` + `tests/browser/`）、`wt-media-cloud`（Go 单测 + 前端 `npm test`）与 `wt-media-workspace` 全部 5 项治理门禁。

## Done When

- [x] `services/browser/http.py` 已退场删除，全仓无残余旧路径导入。
- [x] `LocalBrowserDriver` 通过真实本地无头 Chromium 启停与 `BrowserRuntimeDriver` 协议测试。
- [x] `wt-media-cloud` 支持 `proxies.usage_type`（`profile_bound` / `anonymous_pool`）且严格隔离；`wt-media-agent` `AnonymousPoolProxyResolver` 按鉴权级别分治路由并通过单测。
- [x] B 站 `PublishMethod.API` UPOS 直传投稿与创作者批量指标、`platforms/xhs/` 小红书完整自治包均通过单测与 AST 边界测试（R1–R14）。
- [x] `wt-media-agent`、`wt-media-cloud`（Go + Web）与 `wt-media-workspace` 全部验证脚本退出 0。

## 执行期补充与验收记录

- **执行期补充与 PR 评审返工**：
  - `local_api/server.py` 顶部 `urlrequest` 经 `tests/test_patch_targets.py` 与 `tests/test_proxy_extract.py` 核实为 `proxy_extract_response` 冻结外网提取接缝（并非废弃导入），保留原状。
  - **PR 评审返工（`cloud #67` / `agent #25` / `workspace #94`）**：
    - `wt-media-cloud`：修复已绑定代理切换 `anonymous_pool` 的状态机漏洞（409 `23010`）、将匿名池健康与有效期过滤下推至 SQL `WHERE`（在 `LIMIT` 之前）、补齐 OpenAPI 契约（`proxies.openapi.yaml`、`anonymous-proxies.openapi.yaml`、`compatibility.openapi.yaml`）并将契约修订号统一推进至 `2026.12.11.1`。
    - `wt-media-agent`：
      - 跨平台与 `LocalBrowserDriver`：Linux 默认附加 `--no-sandbox` / `--disable-dev-shm-usage`（修复 CI `code -6` 崩溃）、Windows 增加 `CREATE_NO_WINDOW` 与多级浏览器发现、`browser.executable_path` 配置与 OS 匹配 Chrome UA、启动 stderr 诊断落盘、`Components.close()` 回收子进程、显式拒绝认证代理；抽取跨平台 `runtime/fs.py:write_private_file()` 并新增 AST 守护规则 **R15**。
      - 风控与隔离：`InteractionLoop._execute_api_steps` 仅对写前/鉴权失效（`auth_refreshable=True`）降级刷新会话，写操作遇风控/限流码立即停止禁止重试；`BaiduMetricsCollector` 与 `XhsMetricsCollector` 统一在 `profile_operations` 非阻塞互斥锁内执行 `DIRECT_API -> BROWSER_API`；`AnonymousPoolProxyResolver` 缓存空池结果并将外部拉取移出锁外。
      - 平台一致性：百度身份校验统一收敛至 `/builder/app/appinfo`（`app_id` 唯一真相源，移除 `logininfo` / `legacy_uid` 兜底）；全仓收口 `PlatformId` / `PLATFORM_COOKIE_DOMAINS` 共享常量；补齐 `DomOperator`（`timeout_ms`/`fill_unique`/`click_unique`）、`XhsInteractionAdapter` 24 位 Hex ID 校验及 `BilibiliDirectPublisher` 提交前全量参数与 UPOS 主机白名单校验（含 `cover43` 与 `creation_statement`）。
    - `wt-media-workspace`：同步推进 `config/contract-map.yaml` 至 `2026.12.11.1`，更新 `platform-runtime.md` 与 `0001-platform-runtime-unification.md` 口径。
- **关联提交（本地分支 `feat/platform-runtime-unification`）**：
  - `wt-media-agent`: `569f9e0`（`CHG-20261211-003`）、`09e3c50`（线上实机验证捕获并修复 `AccountSessionStore.verify()` 与百度 `BaiduPublisher`/浏览器兜底双 ID 校验；前序 `468ffd9`、`618c8a5`）
  - `wt-media-cloud`: `f5ff9e6f`（`CHG-20261211-003`）
- **实测验证结果**：
  - `wt-media-agent`：`bash scripts/test.sh` -> **1,159/1,159 OK**（含 AST R1–R15、`test_patch_targets`、`test_platform_runtime_rework`、`LocalBrowserDriver` 跨平台与真机无头 Chromium 启停、B 站 UPOS 直传、`platforms/xhs/` 全套）；真实 Chromium 浏览器回归 `tests/browser/` **130/130 OK**；`rg` 核实 `src/` 除 `runtime/constants.py` 外零散落平台字符串字面量且零残余旧模块导入。
  - **线上真实环境实机验证（本机 BitBrowser `B站_2级号` + `百家号_百变小灵`，零写操作，14/14 项全通）**：
    - B 站：`LocalApiServer.account_check_response`（含匹配/不匹配）、无头 Cookie 捕获入库、`BilibiliApi.read_creator_archives()`（3 条真实作品 6 项指标）、`BilibiliPublicationChecker.check()`（0 开窗确认 `published`）、`BilibiliMetricsCollector`（连续 3 条作品 0 开窗无 `-412`，与列表指标一致）、`BilibiliApiInteractionDriver` WBI 评论同步、`member.bilibili.com/platform/upload/video/frame` 无头 DOM + `/x/vupre/web/archive/pre` 只读审计全部通过。
    - 百家号：`LocalApiServer.account_check_response`（`app_id=1817205987310897` + `legacy_uid=4908760199` 双 ID 兼容）、无头 Cookie 捕获入库、视频列表发现、`BaiduPublicationChecker.check()`（0 开窗双 ID 均确认 `published`）、`BaiduMetricsCollector`（0 开窗双 ID 一致）、`BaiduApiInteractionDriver` 评论同步、创作者首页与 `edit?type=videoV2` 无头 DOM + `BaiduPublisher._verify_identity` 双 ID 审计全部通过。
  - `wt-media-cloud`：`go test ./internal/...` -> **全部包 OK**（exit 0）；`cd web && npm test` -> **186/186 文件、1,428/1,428 用例 OK**（exit 0）。
  - `wt-media-workspace`：5 项治理脚本（`docs/check.py`、`verify_delivery_governance.py`、`verify_skills.py`、`verify_ai_workspace.py`、`verify_m0_config.py`）全部退出 0。
