---
id: CHG-20261211-001
parent: delivery/milestones/M-platform-runtime.md#阶段一底座收敛与目录重构
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-agent", "wt-media-workspace"]
risk: H
---

# CHG-20261211-001：平台执行引擎底座统一、目录合并与身份/指标 API 化

## Change

依据 [ADR-0001：平台依赖能力统一执行架构](../../../docs/decisions/0001-platform-runtime-unification.md) 与 [平台执行引擎工程设计](../../../docs/engineering/specs/infra-platform-runtime.md)，在 `wt-media-agent` 内完成平台执行引擎阶段一重构：统一浏览器驱动抽象与公共 API/DOM 底座、合并 `clients/` 与 `platforms/` 按平台自治拆分、抽离投稿 DOM 至各自 `dom/` 目录、修复 B 站指标 `-412` 封控根因、实现百度指标无窗 API 优先采集，并按实测探针统一百度创作者身份校验口径。

### 范围与明确不改红线

- **明确不改**：
  - 不修改 `wt-media-cloud` 数据库表结构及 Cloud/Desktop 跨仓 OpenAPI 契约（`ProxyResolver` 仅预留接口，本期不建 `anonymous_pool` 代理池）；
  - 不改写互动/评论真实平台 API 适配（归阶段二独立 CHG，本期仅将现有互动适配器迁入对称目录并消除百度跨平台继承 B 站私有基类）；
  - 不实现小红书业务代码，不改 B 站投稿为 `DIRECT_API`（保留 `BROWSER_UI` 默认路径与手动兜底）。
- **核心架构约束**：
  1. **无头/有头铁律**：`BROWSER_API` 与自动 `BROWSER_UI` 恒无头；严禁后台自动任务在掉登录/风控时弹有头窗口，有头仅保留现有 Local API 显式手动触发入口（`manual-fill` 与人工开窗）。
  2. **风控与代理红线**：全面禁用裸 `urllib.request` 与 `trust_env=True`；`DIRECT_API` 强制走 `curl_cffi` + `ProxyResolver`（登录态严禁私换随机代理；B 站公开指标复用所属 Profile 代理且不带登录 CK + Chrome UA/ClientHints + 访客 `buvid3` + 同 IP 2～5s 抖动）。
  3. **DOM 集中区守卫**：业务流程与 Runner 严禁残留选择器或按钮文案字面量；在 `tests/test_dependency_boundaries.py` 新增 AST 守卫规则（无跨平台 import、无裸 `urllib` 调平台、选择器收敛于 `platforms/<platform>/dom/`）。
  4. **双入口解耦**：`<platform>/api.py`（低阶原子 SDK，无 Runner/Cloud/SQLite 依赖，供 `local_api` 及独立模块直调）与 `<platform>/adapter.py`（高阶统一契约，供 Runner 多态调用）清晰分层。
  5. **百度创作者身份先探针再定稿**：改动百度身份接口前，必须先以授权测试账号对 `baijiahao.baidu.com/builder/app/appinfo` 及 `builder/rc/home` 初始化 XHR 做 15 分钟只读探针核实真实字段；主 `platform_account_id` / `name` / `avatar_url` 以创作者接口为准，若同时返回旧百度通行证真实 UID 则冗余保存 `legacy_uid`。

### 按序执行任务

- [x] **Task 1 (`wt-media-agent`)：抽象浏览器驱动层 `drivers/browser/`** — 定义 `BrowserRuntimeDriver` / `EnvironmentProfile` 协议，适配 `BitBrowserDriver`，预留 `local_chromium.py`，统一 `BrowserSession` 与 `ProfileReadSession`。验证：`PYTHONPATH=src .venv/bin/python -m unittest tests/test_bitbrowser_runtime.py tests/test_local_account_check.py`。
- [x] **Task 2 (`wt-media-agent`)：建立公共平台底座 `platforms/core/`** — 实现 `contracts.py`、`execution.py`（四类模式与通用 `ApiFirstFallback`）、`api_client.py`（`BasePlatformApiClient` 支持 `curl_cffi` GET/POST/Form/JSON + 双模 `HttpTransport` 注入 + 风控码归一化）、`proxy_resolver.py`（`ProfileProxyResolver`）、`dom_operator.py`、`errors.py`、`registry.py`（`PlatformRegistry` 收口 6 处分散白名单）。
- [x] **Task 3 (`wt-media-agent`)：合并 `clients/{baidu,bilibili}` 与 `platforms/{baidu,bilibili}` 并抽离 `dom/`** — 将原 `clients/baidu/*`、`clients/bilibili/*`、`clients/platform_identity.py`、`clients/platform_urls.py` 迁入对称的 `platforms/{baidu,bilibili}/`（`manifest / api / rules / dom/{selectors,publish_page,interaction_page} / adapter`）；抽离投稿选择器与原子操作至各自 `dom/`；互动公共基类迁入 `platforms/core/`，消灭跨平台导入。验证：`bash scripts/test.sh`。
- [x] **Task 4 (`wt-media-agent`)：修复 B 站指标防 `-412` 与百度指标无窗化** — B 站指标迁入 `platforms/bilibili/` 并叠加所属 Profile 代理 + 防 `-412` 四件套；百度指标接入 `AccountSessionStore` + `ApiFirstFallback`（无窗 `DIRECT_API` 优先、失效无头 `BROWSER_API` 自愈回刷）；`runner/work_metrics.py` 改走 `PlatformRegistry` 消除硬编码平台分支。验证：`PYTHONPATH=src .venv/bin/python -m unittest tests/test_work_metrics.py`。
- [x] **Task 5 (`wt-media-agent`)：统一身份校验（4 合 1）与百度创作者身份口径修正** — 已以授权本机 BitBrowser 测试 Profile（`百家号_百变小灵`、`B站_2级号`）完成只读探针核实 `baijiahao.baidu.com/builder/app/appinfo`（`data.user.app_id` / `userid` / `name` / `//` 协议相对 `avatar` / `status`）与 B 站 `DIRECT_API` 防 `-412`；统一 `local_api` 与 `platforms/` 全部身份校验走 `<platform>/api.py`（`DIRECT_API -> BROWSER_API` 恒无头），淘汰裸 `urllib` 与重复 CDP fetch，冗余保留 `legacy_uid` 并支持新旧 ID 平滑兼容。验证：`bash scripts/test.sh` + `tests/browser/` + `tests/test_dependency_boundaries.py`。
- [x] **Task 6 (`wt-media-agent` & `wt-media-workspace`)：同步仓内索引文档** — 更新 `wt-media-agent/AGENT-INDEX.md` 与 `DIRECTORY_MAP.md`，通过 Workspace 门禁 `python3 scripts/docs/check.py && python3 scripts/verify/verify_ai_workspace.py`。

## Done When

- [x] `wt-media-agent` 内 `clients/` 仅保留 `cloud/`、`transfer/`；第三方平台能力 100% 对称收敛在 `platforms/{core,baidu,bilibili}/`，浏览器引擎抽象在 `drivers/browser/`，AST 边界测试证实零跨平台 import、零裸 `urllib` 调平台、选择器全部收敛在 `platforms/<platform>/dom/`。
- [x] 百度作品指标在已有有效 `AccountSessionStore` 缓存时可零开窗经 `DIRECT_API` 完成采集，缓存失效时自动降级无头 `BROWSER_API` 并回刷缓存；B 站指标走 `curl_cffi` + 完整 Chrome 指纹 + 访客 `buvid3` + 所属 Profile 代理 + 抖动限速。
- [x] 百度/B 站账号身份校验在 `local_api` 与各业务执行链完全复用同一套 `<platform>/api.py` 协议；百度创作者接口已完成真实只读探针核实并按创作者主 ID/昵称/头像返回（含 `legacy_uid` 冗余与 `//` 头像补全）。
- [x] `wt-media-agent` 全量 `bash scripts/test.sh`、隔离浏览器测试 `tests/browser/` 及 Workspace 治理门禁全部退出 0。

## 执行期补充与验收记录

- **代码提交**：`wt-media-agent` 分支 `feat/platform-runtime-unification` 提交 `468ffd9`（103 files changed）。
- **实机只读探针实测记录（2026-12-11，零写入操作）**：
  - 百家号 Profile `2010824dc9b64b8389b248e35cd4c342`（`百家号_百变小灵`，无头开窗且 `closed=True`）：`GET /builder/app/appinfo` 返回 `errno=0`，`data.user.app_id=1817205987310897`、`data.user.userid=4908760199`（与 `logininfo.user_id` 一致）、`name="白变小灵"`（而旧 `logininfo.user_name=""`）、`avatar="//pic.rmb.bdstatic.com/..."`、`status="audit"`。已据此修正 `parse_baidu_creator_identity` 支持 `userid` 与 `//` 协议头补全，并新增 `verify_baidu_owner` 兼容旧 `userid` 与新 `app_id`。
  - B 站 Profile `2164abe178114ee8ade80f97ee70d02f`（`B站_2级号`，`socks5` 代理，**零开窗 `DIRECT_API`**）：匿名指标 `fetch_public("170001")` 借用 Profile 代理（剥离登录 Cookie）+ `curl_cffi` + 访客 `buvid3` 返回 `code=0`（无 `-412`）；登录态 `nav` 返回 `status=200, code=0, isLogin=True, has_wbi_img=True`。
  - 百家号评论列表只读探针：`GET /pcui/comment/list?page=1&size=5` 返回 `status=200, errno=0, data.reply_list`。
- **实测验证结果**：
  - `cd ../wt-media-agent && PYTHONPATH=src .venv/bin/python -m unittest tests/test_dependency_boundaries.py`：40/40 通过（exit 0，含 R1–R14 及对照组）。
  - `cd ../wt-media-agent && bash scripts/test.sh`：1,122/1,122 通过（exit 0，耗时 54.355s）。
  - `cd ../wt-media-agent && PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser`：130/130 通过（exit 0，耗时 227.292s）。
  - `python3 scripts/docs/check.py && python3 scripts/verify/verify_delivery_governance.py && python3 scripts/verify/verify_ai_workspace.py`：全部退出 0。
