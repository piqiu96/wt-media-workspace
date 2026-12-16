<!-- governance: class=stable default_load=task -->

# Decision 0001: 平台依赖能力（API / 浏览器双模）统一执行架构

## Status

Accepted

## Context

`wt-media-agent` 中涉及外部社媒平台的能力（账号身份校验、投稿发布、原稿核验、作品指标采集、评论同步、互动执行）在多轮演进后出现明显架构分裂：

1. **传输栈五马分车**：裸 `urllib.request`（绕过代理、残缺 UA 触发 B 站 `-412` 封控）、仅支持 `GET` 的 `curl_cffi`、手写裸 WebSocket CDP、Playwright `page.request` 与 Playwright DOM 并存；仅读账号身份一件事便存在 3～4 套重复实现。
2. **目录边界坍塌**：第三方平台协议散落在 `clients/<platform>/` 与 `platforms/<platform>/` 两处，出现跨平台互相导入（如百度导入 B 站异常类与互动私有基类），且平台能力白名单散落 6 处。
3. **浏览器引擎强耦合比特浏览器**：`BitBrowserClient` 直接穿透到各 Runner 与 Service，难以切换本地浏览器或其他指纹浏览器。
4. **DOM 易变代码混写进千行业务文件**：页面改版排查成本高；且互动模块早期 ARIA DOM 夹具与真实线上页面脱节。
5. **百度身份校验口径失真**：`image.baidu.com/user/logininfo` 返回百度通行证（Passport）信息，而非百家号创作者真实昵称、头像与开通状态。

## Decision

统一确立 `wt-media-agent` 平台执行引擎的五项长期架构约束（完整工程设计见 [平台执行引擎工程设计](../engineering/specs/infra-platform-runtime.md)）：

1. **API 优先 + 三层执行阶梯 + 双视角无头/有头铁律**：
   - 统一收敛为四类标准模式：`DIRECT_API`（无窗隔离直连 API）→ `BROWSER_API`（恒无头，浏览器同源上下文调 JSON API 并回刷加密 CK 缓存）→ `BROWSER_UI`（系统自动页面交互，恒无头）→ `ISOLATED_BROWSER_HEADED`（隔离指纹浏览器有头兜底）。
   - **后台自动链严禁弹出有头窗口**；`ISOLATED_BROWSER_HEADED` 仅由用户在 UI 单条显式点击触发（场景 1：半自动手动兜底填表；场景 2：人工开窗处理掉登录/验证后回自动链重试）。
2. **浏览器与运行环境驱动抽象**：新增 `drivers/browser/` 抽象 `BrowserRuntimeDriver`，解耦 `BitBrowserClient` 强绑定，支持按环境插拔 `BitBrowserDriver`、`LocalBrowserDriver` 及未来其他指纹浏览器。
3. **风控隔离防线与务实代理收敛**：
   - 全面淘汰裸 `urllib.request`，统一 `curl_cffi`（`trust_env=False`）与 Profile 指纹同源；同账号 API 与浏览器共用互斥锁。
   - **按数据归属分治代理**：自有账号数据（含无需登录 CK 的自有作品公开指标）无窗优先复用该账号所属 Profile 代理与指纹（登录态严禁私自切换随机代理，防异地封控；匿名读不强绑登录 CK 并叠加防 `-412` 四件套）；底层预留 `ProxyResolver` 供未来按需接入 Cloud 代理管理 `anonymous_pool`，一期零新增表与页面；外部非自有采集严禁碰触运营号环境。
4. **DOM 变更集中管理区**：业务流程、Runner 与回执校验严禁出现选择器字面量；每个平台在 `platforms/<platform>/dom/` 集中维护 `selectors.py` 与原子 PageObject，配合公共 `DomOperator` 输出结构化定位诊断。
5. **合并 `clients/<platform>` 与 `platforms/`，按平台自治拆分**：
   - `clients/` 仅保留系统非平台客户端（`cloud/`、`transfer/`）；所有第三方社媒平台代码 100% 聚合至 `platforms/`。
   - 顶层仅放公共抽象 `platforms/core/`（公共 API 基类、双模 `HttpTransport` 注入、降级编排器、`DomOperator`、`ProxyResolver`、`PlatformRegistry`），禁止按动作在顶层拆目录；单平台包内同时提供低阶原子 SDK（`api.py`，供独立模块直调）与高阶统一适配器（`adapter.py`，供 Runner 多态编排）。
   - 百度账号主标识、昵称、头像及创作者状态统一以百家号创作者接口 `/builder/app/appinfo`（`app_id`）为唯一真相源，移除旧百度通行证 `logininfo` / `legacy_uid` 兜底。

## Consequences

- **Positive**：消除传输栈碎片化与跨平台耦合，修复 B 站指标 `-412` 封控根因，让百度指标与评论同步/互动脱离脆弱 DOM 并大幅减少窗口争抢；前端改版排查收口至单目录；扩展新平台（如小红书）零改动 Runner。
- **Negative**：Phase 1 涉及 `wt-media-agent` 内部目录迁移与大量测试导入路径更新；需要为 B 站/百家号评论与创作者接口完成一次受控真实账号探针。
- **Follow-up**：按 [M-platform-runtime](../../delivery/milestones/M-platform-runtime.md) 分三阶段推进（阶段一底座重构与身份/指标改造 → 阶段二真实平台探针与评论/互动 API 双模落地 → 阶段三按需扩展代理池/本地浏览器/B 站 API 发布/小红书）；合入后同步刷新 `wt-media-agent/AGENT-INDEX.md` 与 `DIRECTORY_MAP.md`。
