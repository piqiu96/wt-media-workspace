<!-- governance: class=stable default_load=task -->

# 平台执行引擎工程设计（API / 浏览器双模统一架构）

本文定义 `wt-media-agent` 中所有外部社媒平台能力（账号身份、发布投稿、原稿核验、作品指标、评论同步、互动执行）的统一执行模型、浏览器驱动抽象、风控与代理隔离策略、DOM 集中管理区以及按平台自治的代码架构。架构取舍依据见 [ADR-0001](../../decisions/0001-platform-runtime-unification.md)；相邻业务设计见 [发布管理工程设计](spec-04-publishing.md)、[作品管理工程设计](spec-05-works.md)、[互动管理工程设计](spec-06-interaction.md)、[社媒账号工程设计](spec-01-social-accounts.md)。

---

## 1. 总体分层与浏览器驱动抽象

所有平台能力遵循 **「能 API 解决优先 API，风控强隔离，浏览器驱动去比特强绑定，DOM 变更单区收口，人工有头仅显式触发」** 原则：

```mermaid
flowchart LR
    Runner["L4 编排层<br/>runner/ & local_api/"] --> Reg["L3 能力契约与注册表<br/>platforms/core/registry.py"]
    Reg --> Plat["L2 平台自治包<br/>platforms/{baidu,bilibili,xhs}/"]
    Plat --> Core["platforms/core/<br/>BasePlatformApiClient / DomOperator / Fallback"]
    Core --> Http["IsolatedHttpTransport<br/>(curl_cffi + ProxyResolver + 指纹/CK)"]
    Core --> Driver["drivers/browser/<br/>BrowserRuntimeDriver Protocol"]
    Driver --> Bit["BitBrowserDriver<br/>(指纹隔离 · 无头/有头)"]
    Driver --> Local["LocalBrowserDriver<br/>(本地 Chromium · 独立目录+代理)"]
    Driver --> Ext["OtherFingerprintDriver<br/>(未来扩展)"]
```

- **`EnvironmentProfile`（统一环境描述）**：封装 `driver_type`（`bitbrowser` / `local_chromium` / ...）、`env_id`、`proxy_config`、`fingerprint`（UA / `Sec-CH-UA` / 语言 / 平台）、`cookie_scope`、`isolation_level`。业务层不再直接依赖 `BitBrowserClient`。

---

## 2. 执行模式阶梯与「无头 / 有头」双视角铁律

### 2.1 四类标准模式

| 层级 | 模式枚举 | 触发方式与窗口形态 | 底层实现 | 典型适用场景 |
| :--- | :--- | :--- | :--- | :--- |
| **Mode A** | `DIRECT_API` | **系统自动 · 无浏览器窗口** | 公共 `BasePlatformApiClient`（`curl_cffi` + 账号环境代理 + 指纹头 + 本地加密 CK 缓存） | 身份校验、原稿核验、作品指标、评论同步、风控可控的评论/点赞写操作 |
| **Mode B1** | `BROWSER_API` | **系统自动 · 恒定无头**（若只读复用运营已开窗则不干扰原窗） | 无头启动托管浏览器 → 同源页内 `page.request` / `page.evaluate(fetch)` 调 JSON 接口，**顺带回刷加密 CK 缓存** | `DIRECT_API` 登录态/CSRF 过期（写前/鉴权失败）或强前端动态签名（如小红书 `x-s`）时自动降级，**不碰脆弱 DOM**；写操作遇风控/限流码立即熔断禁重试 |
| **Mode B2** | `BROWSER_UI` | **系统自动 · 恒定无头**（不允许人工干预） | 无头启动托管浏览器 → 经由平台唯一 `dom/` 区操作页面元素 + `page.route` 回执拦截 | 无稳定可用 JSON API 或必须走前端表单的自动执行（如标准视频自动投稿） |
| **Mode C** | `ISOLATED_BROWSER_HEADED` | **仅用户显式点击触发 · 有头**（后台严禁自动启动） | 强制路由至账号专属隔离指纹浏览器（如 BitBrowser 有头窗口） | 仅承接「半自动手动兜底」与「人工开窗修复账号后重试」 |

### 2.2 无头 / 有头双视角触发红线

1. **后台自动执行链路绝不弹出有头窗口**：即使批量任务同时遇到掉登录、滑块或字段校验失败，后台 Runner 也一律安全关窗、释放 Profile 锁并落入明确待办/失败态（`failed` / `awaiting_human` / `uncertain`），同批其他独立账号不受影响继续跑，绝不批量炸窗惊扰用户。
2. **有头模式仅限两种用户显式点击触发场景**：

| 有头场景 | 用户视角 | 架构视角 |
| :--- | :--- | :--- |
| **场景 1：半自动手动兜底**<br/>*(缺字段 / 校验失败 / 页面改版)* | 运营对单条失败/待执行任务主动点「手动发布/处理」→ 软件有头打开该账号隔离窗、自动上传并填完所有可写字段、标明缺项 → 运营核对微调并亲自点提交后关窗 | 仅经 Desktop → Local API 显式指令触发；复用同一套 `platforms/<platform>/dom/` 能力（`headless=False, auto_submit=False`），挂 `page.route` 捕获可信回执，关窗后释放 Profile 锁 |
| **场景 2：人工开窗修复后重试**<br/>*(掉登录 / 滑块 / 同步或核验失败)* | 后台静默落待办提示“未登录/需验证”→ 运营主动点账号名/「打开窗口」仅开这 1 个隔离窗 → 亲自登录/过验证并关窗 → 点「检查并同步」或「重试」恢复自动执行 | 仅经 Desktop → Local API 显式开窗（共用 Profile 互斥锁）；修复关窗后同步刷新 `AccountSessionStore` 缓存，后续重试严格回到自动无窗/无头链 |

### 2.3 自动降级与人工接管流转

```mermaid
flowchart TD
    subgraph AUTO["后台自动执行闭环（全程无窗 / 无头，严禁自动弹有头窗口）"]
        REQ["平台能力请求"] --> GATE{"Mode A 允许且通过<br/>隔离守卫?"}
        GATE -->|"通过"| A["Mode A: DIRECT_API<br/>(无窗 · curl_cffi + 代理 + 指纹 + CK)"]
        GATE -->|"不满足 / 策略禁用"| B_ROUTE{"平台该能力是否有 JSON API?"}

        A -->|"成功"| OK["结算成功"]
        A -->|"AuthExpired / 缺 CSRF / 缺签名"| B_ROUTE
        A -->|"风控/限流(-412/-352/429) / 需人工登录/滑块"| STOP["安全关窗释放锁<br/>落待办/失败态 (不弹窗/禁重试)"]

        B_ROUTE -->|"有 JSON API (首选)"| B1["Mode B1: BROWSER_API<br/>(恒定无头 · 同源 fetch/request)"]
        B_ROUTE -->|"必须走页面表单"| B2["Mode B2: BROWSER_UI<br/>(自动执行无头 · 统一 dom/ 区)"]

        B1 -->|"成功 → 回刷加密 CK 缓存"| OK
        B1 -->|"掉登录 / 滑块 / 强风控"| STOP
        B2 -->|"成功"| OK
        B2 -->|"掉登录 / 滑块 / 缺字段 / 元素失效"| STOP
    end

    subgraph HUMAN["人工显式触发通道（由用户在 UI 单条点击发起）"]
        STOP -.->|"场景 1: 用户点「手动发布/处理」"| C1["Mode C: ISOLATED_BROWSER_HEADED<br/>(有头隔离窗 → 自动填能写字段 → 人工提交并关窗)"]
        STOP -.->|"场景 2: 用户点「打开窗口修复账号」"| C2["Mode C: ISOLATED_BROWSER_HEADED<br/>(有头隔离窗 → 人工登录/过验证并关窗)"]
        C1 -->|"捕获回执 / 人工补录"| OK
        C2 -.->|"关窗后刷新 CK · 用户点「重试」"| REQ
    end
```

---

## 3. 风控防线、CK 闭环、代理路由与身份口径

### 3.1 鉴权分级与四级 CK 获取闭环

每个平台接口显式声明鉴权级别 `AuthRequirement`：

| 鉴权级别 | 典型场景 | CK 来源与获取闭环 | 失败处置 |
| :--- | :--- | :--- | :--- |
| `ANONYMOUS` | B 站公开指标 `x/web-interface/view`、公开 WBI 密钥拉取 | 不读取任何账号登录 CK；访客态防风控标识（`buvid3`/`buvid4`/`b_nut` 或匿名 WBI key）由轻量 `AnonymousSession` 内存维护，与账号物理隔离 | 遇 `-412`/`429` 退避熔断或经 `ProxyResolver` 切换出口 |
| `ACCOUNT_READ` | 身份校验、原稿核验、百度指标、创作者评论同步 | ① **L1 首选**本机加密缓存 `AccountSessionStore`（AES-GCM + Keyring）；② **L2 试探**环境驱动持久化 Cookie 快照，验真后写入 L1；③ **L3 无头自愈**：L1/L2 失效时降级无头 `BROWSER_API`，成功后从 `context.cookies()` 原子回刷 L1；④ **顺带保鲜**：任何浏览器操作关窗前确认 UID 一致即回刷 L1 | 实时浏览器仍确认未登录/失效 → 明确上报 `not_logged_in`/`expired` 并安全关窗 |
| `ACCOUNT_WRITE` | 发首评、回复、置顶/取消置顶、删评、点赞、收藏、发布 | 沿用 L1→L3 闭环；自动提取 CSRF（如 `bili_jct`）与动态签名；**写前强制二次校验 UID 与目标归属** | 遇风控码立即熔断禁重试；提交后结果不明一律落盘 `result_uncertain` |

### 3.2 代理路由分治与防 `-412` 四件套

按 **「数据归属」** 分治代理，底层抽象 `ProxyResolver` 接口（Phase 1 落地 `ProfileProxyResolver`，Phase 3 扩展 `AnonymousPoolProxyResolver` 与 Cloud `proxies.usage_type = anonymous_pool` 可选匿名池）：

| 数据归属 | 接口类型 | 代理与防风控规则 |
| :--- | :--- | :--- |
| **自有账号数据** | 带登录 CK（`ACCOUNT_READ` / `ACCOUNT_WRITE`） | **严格跟随所属账号 Profile 配置**，保证「登录 IP = 浏览器 IP = API IP」同源一致，**严禁私自套用外部随机/公共兜底代理**；Profile 为直连时默认跟随直连并串行冷却提示（保留开关支持强隔离拒止） |
| **自有账号数据** | 无需登录 CK（如 B 站自有作品公开指标） | 无窗 `DIRECT_API` **优先仅借用该作品所属账号 Profile 的代理与指纹（不带登录 CK，掉登录仍可读）**；若 Profile 为直连则优先尝试可选的 Cloud `anonymous_pool`（池为空时自动缓存空结果并退回低频串行直连，遇 `412/429` 冷却熔断）；**强制叠加防 `-412` 四件套**：① `curl_cffi` Chrome TLS（`trust_env=False`，禁用裸 `urllib`）；② 完整 OS 匹配 Chrome UA / `Sec-CH-UA` / `Accept-Language`；③ 自动维护访客 `buvid3`/`b_nut`；④ 同出口 IP 2～5s 随机抖动限速 |
| **外部非自有数据** | 内容挖掘 / 竞品采集 | **严禁复用运营账号窗口与养号代理**（维持与运营账号物理隔离，如抖音挖掘独立在 Cloud 端执行） |

- **并发与回退红线**：同一账号的 `DIRECT_API` 与 `BROWSER_*` 共用账号非阻塞互斥锁；各平台各能力的模式链在 `manifest.py` 单点声明，遇平台突发风控可配置一键收紧回退。

### 3.3 百度创作者身份校验口径修正

- **现状缺陷**：旧实现调用 `https://image.baidu.com/user/logininfo` 获取百度通行证（Passport）信息，其用户名、头像常与百家号创作者信息不一致，且无法识别未开通或已封禁的百家号状态。
- **目标口径**：以百家号创作者接口 `https://baijiahao.baidu.com/builder/app/appinfo` 为唯一真相源，**本系统记录的百度 `platform_account_id`、昵称、头像及创作者状态均以 `appinfo` 返回的 `app_id` 及创作者档案为准**，彻底移除 `image.baidu.com/user/logininfo` 与 `legacy_uid` 双 ID 兜底，避免未开通创作者账号或双 ID 混用引发的身份歧义。
- *（B 站 `api.bilibili.com/x/web-interface/nav` 与创作中心身份一致，保持 `mid / uname / face` 口径。）*

---

## 4. DOM 统一管理区与单目录按平台自治架构

### 4.1 DOM 变更集中管理铁律

1. 业务编排、`adapter.py`、Runner、回执校验中**严禁出现任何 CSS/XPath/ARIA 选择器或页面按钮文案字面量**（纳入 AST 边界测试守护）。
2. 每个平台在唯一目录 `platforms/<platform>/dom/` 内分成两层：
   - `selectors.py`：全部选择器集中注册表，支持多候选回退列表并标注实测日期；
   - `*_page.py`：继承 `platforms/core/dom_operator.py` 的原子 PageObject（只做元素等待/点击/输入/状态读取，不含 Cloud 状态机或 SQLite 逻辑）。
3. 公共 `DomOperator` 在定位超时或匹配不唯一时抛出 `DomSelectorBroken(platform, page, selector_name, matched_count)` 并落盘本机脱敏截图与局部结构快照，前端改版只查一个目录即可定位修复。

### 4.2 合并 `clients/` 与 `platforms/` 后的目标包边界

取消 `clients/<platform>/` 与 `platforms/<platform>/` 双目录分裂，不按动作建顶层目录；统一收口为单个 `platforms/` 包（`clients/` 仅留 `cloud/`、`transfer/`；浏览器引擎迁入 `drivers/browser/`）：

| 路径 | 职责边界 |
| :--- | :--- |
| `drivers/browser/` | `BrowserRuntimeDriver` 协议、`bitbrowser/` 驱动、`local_chromium.py` 驱动与统一 Playwright CDP 会话管理 |
| `platforms/core/` | 公共抽象：`contracts.py`（统一能力协议）、`execution.py`（模式枚举与降级编排器）、`api_client.py`（`BasePlatformApiClient` + 双模 `HttpTransport` 注入）、`proxy_resolver.py`、`dom_operator.py`、`errors.py`（统一错误与风控信号）、`registry.py`（`PlatformRegistry` + `PlatformManifest`，收口 6 处分散平台白名单） |
| `platforms/baidu/` | 百度自治包：`manifest.py`、`api.py`（一份原子接口代码通过注入不同 `HttpTransport` 同时服务 `DIRECT_API` 与 `BROWSER_API`）、`rules.py`、`dom/{selectors,publish_page,interaction_page}.py`、`adapter.py` |
| `platforms/bilibili/` | B 站自治包（结构 100% 对称）：`manifest.py`、`wbi.py`、`api.py`、`rules.py`、`dom/{selectors,publish_page,interaction_page}.py`、`adapter.py` |
| `platforms/xhs/` | 小红书自治平台包骨架（已注册至 `PlatformRegistry` 与 `local_api` 账号检查；Cloud 侧发布/指标/互动协议待业务正式启用小红书时按需接入） |

### 4.3 双层对外调用方式

- **通用调度层（`runner/`）**：通过 `PlatformRegistry.get(platform)` 获取 `PlatformAdapter` 调用统一动作，彻底消灭平台 `if/else` 与跨平台 import。
- **独立/专项模块（如 `local_api` 账号检查、单平台专有接口/诊断工具）**：直接经 `account_env.open_api(BilibiliApi)` / `open_api(BaiduApi)` 调用 `<platform>/api.py` 的原子接口，既无需硬塞进通用动作协议，又自动强制经过代理/指纹隔离、CK 缓存与风控错误归一化。

---

## 5. 各平台 × 各能力默认模式路由矩阵

| 能力 | 鉴权级别 | 百度（百家号）自动链 | B 站自动链 | 人工有头触发方式 |
| :--- | :--- | :--- | :--- | :--- |
| **账号身份校验** | `ACCOUNT_READ` | `DIRECT_API` → `BROWSER_API`（无头） | `DIRECT_API` → `BROWSER_API`（无头） | 掉登录静默回报 → 场景 2：用户开窗登录后点「检查并同步」 |
| **原稿公开核验** | `ACCOUNT_READ` | `DIRECT_API` → `BROWSER_API`（无头） | `DIRECT_API` → `BROWSER_API`（无头） | 掉登录静默失败 → 场景 2：用户开窗修复后重试 |
| **作品指标采集** | 百度 `ACCOUNT_READ`<br/>B 站 `ANONYMOUS`（可选 `ACCOUNT_READ` 批量） | `DIRECT_API` → `BROWSER_API`（无头） | `DIRECT_API`（复用所属 Profile 代理 + 防 `-412` 四件套；阶段二评估创作者列表批量读） | 绝不自动弹有头；掉登录静默回报由场景 2 修复 |
| **评论同步** | `ACCOUNT_READ` | `DIRECT_API` → `BROWSER_API`（无头） | `DIRECT_API`（WBI）→ `BROWSER_API`（无头） | 绝不自动弹有头；掉登录/滑块静默失败由场景 2 修复 |
| **互动执行**<br/>*(首评/回复/置顶/删评/赞/收藏)* | `ACCOUNT_WRITE` | 阶段二探针确认：稳定接口走 `DIRECT_API → BROWSER_API`；强风控走 `BROWSER_API → BROWSER_UI`（均无头） | `DIRECT_API`（`reply/{add,top,del}` + `archive/like` + 收藏）→ `BROWSER_API`（无头） | 自动执行均无头；遇掉登录/滑块安全关窗落待办，场景 2 修复后按步断点重试 |
| **发布投稿** | `ACCOUNT_WRITE` | `BROWSER_UI`（无头） | 默认 `BROWSER_UI`（无头）；预留 `DIRECT_API`（`biliup` UPOS）按需开启 | 自动投稿全程无头；失败/缺字段走场景 1 半自动手动发布，掉登录走场景 2 修复后重试 |

---

## 6. 开源生态参考基线

| 开源仓库 | 地址与状态 | 核心参考价值 |
| :--- | :--- | :--- |
| `dreammis/social-auto-upload` | https://github.com/dreammis/social-auto-upload（活跃） | 多平台发布以 Playwright/Patchright 浏览器自动化保稳，B 站单独集成 `biliup` API 提速 |
| `biliup/biliup-rs` | https://github.com/biliup/biliup-rs（活跃） | B 站 UPOS 分片直传 API、多账号 Cookie 隔离与 `renew` 刷新机制 |
| `Nemo2011/bilibili-api` | https://github.com/Nemo2011/bilibili-api（活跃） | `curl_cffi`（`impersonate="chrome"`）+ WBI 动态签名 + `SESSDATA`/`bili_jct`/`buvid3` 全套评论与互动 API |
| `SocialSisterYi/bilibili-API-collect` | https://github.com/SocialSisterYi/bilibili-API-collect（2026-01 归档，生态延续） | `x/v2/reply/{add,top,del}`、`x/web-interface/archive/like` 等协议字段与错误码规范 |
| `cv-cat/BaijiaApis` | https://github.com/cv-cat/BaijiaApis（开源参考） | `curl_cffi` + Cookie 调取百家号作品列表、互动指标与评论数据 |
| `onlyliu1001/BaiJiaHaoSdk` | https://github.com/onlyliu1001/BaiJiaHaoSdk（开源参考） | 百家号官方 OpenAPI（`app_id`/`app_token`），作为未来合规资质账号可选通道参考 |
| `NanmiCoder/MediaCrawler` | https://github.com/NanmiCoder/MediaCrawler（原库归档，架构流传） | CDP 托管真实浏览器上下文 + 页内 `evaluate(fetch)` 借原生前端签名调 API（`BROWSER_API` 范式） |
| `xpzouying/xiaohongshu-mcp` | https://github.com/xpzouying/xiaohongshu-mcp（活跃） | 小红书会话持久化、Cookie 管理与自动化交互参考 |
| `gitroomhq/postiz-app` / `leaperone/MultiPost-Extension` / `wechatsync/Wechatsync` | https://github.com/gitroomhq/postiz-app<br/>https://github.com/leaperone/MultiPost-Extension<br/>https://github.com/wechatsync/Wechatsync | Provider Adapter + Capability Manifest 架构抽象；Wechatsync / MultiPost 对百家号采用 `baijiahao.baidu.com/builder/app/appinfo` 获取创作者资料 |
