<!-- governance: class=stable default_load=task -->

# 发布管理工程设计

本文定义发布管理（`发布计划 / 发布批次 / 发布任务`）的三端职责、核心表模型、两级成片占用、平台定时发布、浏览器执行与安全停止机制。产品流程与状态口径见 [PRD 第六章：发布管理](../../product/modules/prd-04-publishing.md)；关联模块工程设计见 [作品管理工程设计](spec-05-works.md)、[互动管理工程设计](spec-06-interaction.md)。

---

## 1. 总体架构与三端边界

沿用 **Cloud（业务事实与调度）+ Local Agent（本机浏览器执行）+ Desktop（受控本机桥）** 三端协同架构，不引入 MQ、Redis 锁或通用工作流引擎。**V1 优先交付百度（百家号）与 B 站；小红书暂不开发，仅在平台规则与发布器层预留适配扩展位。**

```mermaid
flowchart LR
    UI["Web / Desktop 共用 Vue"] --> P["Cloud publish Service"]
    UI --> I["Cloud image Service<br/>(图片库 / 封面渲染)"]
    S["Cloud Scheduler"] --> P
    P --> DB[("MySQL")]
    I --> DB
    P --> W["Cloud work Service<br/>(事务内关联公开作品)"]
    P --> AI["文案模型客户端<br/>(DeepSeek)"]
    P --> F["Cloud files Service"]
    I --> F
    A["Local Agent<br/>(Playwright + SQLite)"] -->|"Claim / Heartbeat / Report"| P
    A --> B["BitBrowser 账号 Profile"]
    UI -.->|"仅 Desktop"| D["Tauri 本机桥"]
    D --> A
```

| 模块位置 | 核心职责 | 严格边界 |
| :--- | :--- | :--- |
| **Cloud `internal/modules/publish`** | 计划/批次/任务管理、两级成片占用、平台规则、AI 文案、Agent 领取与授权、结果核实/补录与审计 | 跨模块仅调 Service；不操作浏览器；**不耦合评论/首评互动字段** |
| **Cloud `internal/modules/image`** | 图片库（`image_asset`）、封面模板（`cover_template`）及 Go OpenType + Noto CJK 服务端栅格渲染 | 运营工具已实现；与 `files` Service 共用原始文件行锁做删除保护 |
| **Cloud `internal/scheduler`** | 批次分组节流、已定时发布（`scheduled`）到点触发核验、失联心跳扫描 | 仅调用 `publish` Service，不维护第二套状态 |
| **Local Agent** | 领取任务、核实真实 UID 与文件摘要、Playwright 1.58 连接 BitBrowser 上传提交、保存 SQLite 检查点/回执并补报 | 只执行当前认证用户本人账号；不自行重试最终提交 |
| **Desktop / 共用 Vue** | 业务配置与审阅、Tauri 桥接手动发布唤窗、本地续编与本地系统日志查看 | 管理员不获发 Agent Token、关闭本地执行入口；Vue 不直连 SQLite |

---

## 2. 核心数据模型

所有业务表统一采用 `id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY`（对外 API 一律十进制字符串）、UTC `DATETIME(6)`（运营日期按 `Asia/Shanghai` 折算）、InnoDB `utf8mb4`，并带 `revision` 乐观锁防止并发覆盖。

```mermaid
erDiagram
    publication_plan o|--o{ publication_batch : contains
    publication_batch o|--o{ publication_batch_reservation : soft_reserves
    publication_batch o|--o{ publication_task : generates_on_publish
    publication_task ||--o{ publication_attempt : attempts
```

### 2.1 发布计划：`publication_plan`

定位为「周期目标排期 + 集中工作台」，**不保存自动跨批推进游标，不做首次启动后全计划冻结**。

| 关键字段 | 类型 / 说明 |
| :--- | :--- |
| `id`, `team_id`, `owner_id`, `name`, `description` | 主键、团队、创建/负责人、名称与备注 |
| `date_start`, `date_end` | `DATE NULL`，计划周期 |
| `goals_json` | `JSON NOT NULL`，平台 × 类目目标矩阵 `[{platform, category_id, target_count}]` |
| `status` | `ready`（待执行）/ `running`（进行中）/ `stopping`（停止中）/ `ended`（已结束） |
| `first_started_at`, `cancel_requested_at`, `ended_at`, `end_reason`, `end_note` | 生命周期时间与结束/终止说明 |
| `request_key`, `request_hash`, `revision` | 创建幂等键（防手抖连点/网络超时重试建出两条重复计划，见 §5.1）与乐观锁版本号；唯一索引 `UNIQUE(created_by, request_key)` |

- 计划目标统计与缺口由所属批次的正式任务实时聚合（按 `work_id` 去重），不维护第二套可写成功数；保留 `PlanRecord` 操作审计分页记录与顶部 4 项统计投影（计划目标 / 发布成功 / 目标缺口 / 批次进度）。
- **排期与补批**：支持跨天按日期穿插排期（同平台批次无需连续排列），无全计划冻结或自动跨批推进状态机；进行中计划允许新增批次挂入 `plan_id` 实现**计划内追加补量批次**。

### 2.2 发布批次：`publication_batch` 与软预占表 `publication_batch_reservation`

| 表 / 关键字段 | 类型 / 说明 |
| :--- | :--- |
| **`publication_batch`** | `id`, `team_id`, `plan_id`（可空）, `source_type`（`standalone / plan / replication`）, **`operator_id`**（复用现有字段作为批次负责人，支持单人/团队计划统一模型）, `platform`（保存后锁定）, `name`, `planned_date`（可空）, `targets_json`, `config_json`（候选配对与内容快照）, `configuration_status`（`incomplete / ready`）与 `execution_status`（`not_started / running / paused / stopping / ended / cancelled`）双状态分离，保留 `BatchRecord` 审计记录 |
| **执行控速设置**（新增/编辑批次第 3 步「确认与发布」总览页配置，带默认值；**MySQL 为 4 个独立标量列，Go 侧 `gorm:"embedded"`，对外 API 聚合成 `execution_setting` 对象**） | `concurrency_limit`（每组并发账号上限）, `group_interval_seconds`（组间冷却秒数）, `between_group_policy`（`auto_continue / pause_on_exception`）, `exception_task_limit`（异常上限） |
| **`publication_batch_reservation`**（软预占表） | `id`, `batch_id`, `platform`, `composite_output_id`, `row_key`（候选行的稳定唯一标识，防止用户在未启动批次中拖拽排序或增删行时，软预占记录及 AI 文案/封面异步回填发生错行）, `created_at`；**唯一索引 `UNIQUE(platform, composite_output_id)`** |

> **两级成片占用与「防他人误删」的完整闭环**：
> 1. **计划骨架（未选片）**：不写 `publication_batch_reservation`，零占用；
> 2. **批次保存候选（软预占）**：在保存/编辑未启动批次的同一事务内同步增删该批次的 `publication_batch_reservation` 行。编辑移出成片或删除未启动批次时立刻删行释放；其他新建批次选片查询 `GET /api/v1/publication/output` 同时左连 `publication_batch_reservation` 和 `publication_task.occupied_output_id`，返回 `occupancy_status: none | soft_reserved | hard_occupied` 及预占批次摘要；
> 3. **批次点击「发布」（升级硬占用）**：在单个事务内完成：① 复查全部候选项与资源资格 → ② 删除本批次在 `publication_batch_reservation` 的行 → ③ 一次性插入全部 `publication_task` 行（触发硬占用唯一索引）并标记批次 `running`。任一冲突整体回滚，绝不遗留半批正式任务或孤儿预占；
> 4. **如何防止硬占用/软预占后被他人删掉成片或文件？**
>    - **防重复发**：`publication_task` 的 MySQL 唯一索引 `UNIQUE(platform, occupied_output_id)` 强拦截任何并发抢发（无需手写悲观锁）；
>    - **防删除**：删文件复用现有 `files.LockAvailable` 悲观行锁检查引用；删成片做常规引用查询校验是否存在 `publication_batch_reservation`（软预占）、`publication_task`（硬占用）或 `work`（已公开作品）引用，存在即拒绝删除并提示引用来源（不额外对成片表铺悲观锁，避免过度防御）。

### 2.3 发布任务：`publication_task`

正式发布单元，共 **9 个状态**（流转与锁域见下图，后端统一通过动作评估器输出 `allowed_actions`、`disabled_reasons` 与 `block_code`）：

```mermaid
stateDiagram-v2
    [*] --> pending : 创建 / 批次启动
    pending --> queued : start
    pending --> running : manual-fill
    pending --> cancelled : cancel（释硬占用）

    queued --> running : claim / manual-fill
    queued --> cancelled : cancel（释硬占用）

    running --> reviewing : 回执（立即发布）
    running --> scheduled : 回执（定时发布）
    running --> published : 立即公开核实
    running --> failed : 提交前失败/阻断
    running --> uncertain : 提交后超时 / 手动待提交
    running --> cancelled : 提交前安全停止（释硬占用）

    uncertain --> reviewing : manual_receipt / resolve
    uncertain --> scheduled : manual_receipt（定时）
    uncertain --> published : resolve
    uncertain --> failed : 本人 resolve（释窗口锁）

    reviewing --> published : check / resolve
    reviewing --> failed : resolve
    scheduled --> published : 到点 check / resolve
    scheduled --> failed : resolve

    failed --> pending : retry（批次 / not_before）
    failed --> queued : retry（独立任务）
    failed --> running : manual-fill
    failed --> cancelled : cancel（释硬占用）
```

| 枚举 | 页面显示 | 关键字段与约束 |
| :--- | :--- | :--- |
| `pending` / `queued` | 待执行 / 排队中 | 硬占用生效；下发 `block_code`；`pending` 未领取可编辑 |
| `running` | 执行中 | 占 `executing_account_uid` 与 Profile 排他锁；提交屏障前可安全停止 |
| `uncertain` | 结果待确认 | 占 `executing_account_uid`；允许所属运营 `resolve → failed` 释锁 |
| `reviewing` | 平台审核中 | 随时 `check`（`last_manual_check_at` 30s 冷却）或 `resolve(published/failed)` |
| `scheduled` | 已定时待公开 | 不阻塞批次；到 `scheduled_publish_at` 自动核验，过点随时 `check`（30s 冷却）或 `resolve` |
| `failed` | 发布失败 | 可 `retry`、编辑（含 `scheduled_publish_at`/`not_before`）、`manual-fill` 或 `cancel` |
| `published` | 已发布 | 事务内关联 `work_id`、`platform_work_id`、`work_url`、`published_at`，计入目标 |
| `cancelled` | 已终止 | 唯一未投稿终态，不可恢复，**自动释放硬占用** |

核心列与生成列唯一约束：
- `scheduled_publish_at DATETIME(6) NULL`、`last_manual_check_at DATETIME(6) NULL`；投稿回执（`platform_submission_id`, `target_url`）与公开作品列严格分离。

```sql
-- 1. 硬占用唯一约束：同成片同平台仅允许一条非 cancelled 任务
occupied_output_id = CASE WHEN status <> 'cancelled' THEN composite_output_id ELSE NULL END
UNIQUE (platform, occupied_output_id)

-- 2. 同账号 UID 串行执行约束
executing_account_uid = CASE WHEN status IN ('running', 'uncertain') THEN platform_account_uid ELSE NULL END
UNIQUE (platform, executing_account_uid)
```

### 2.4 执行尝试：`publication_attempt`、排他锁与结构化系统日志

- 每次 Agent 领取创建一条 `publication_attempt`（`attempt_no` 递增，`input_snapshot_json` 冻结本次输入不可改，含 `steps_json`、`logs`、`evidence_json` 与 `report_seq` 防过期报文覆盖）。
- 状态仅描述执行过程，共 **3 态**：`running / completed / interrupted`。
- **实际 Profile 排他记录**：以 `(bitbrowser_owner, profile_id)` 唯一标识物理浏览器窗口，**由发布任务、公开核验及[互动任务](spec-06-interaction.md#33-租约崩溃回收与-profile-互斥)共同争用**。占用窗口的记录（`window_slot>0`）无超时自动释放，必须凭原持有人安全关窗证据结算释放（或在任务所属运营确认 `uncertain → failed` 且确认现场关闭后释放）；互动 R1 不开窗的记录（`window_slot=0`）随互动明细租约过期由清扫任务释放。
- **结构化 KV 系统日志（Cloud + Agent 双端）**：日志统一采用结构化 KV 格式，必带 `ts`、`level`、`src(cloud|agent)`、`event`、`task_id`、`attempt_id`、`platform`、`uid`、`profile_id`、`stage`、`code`、`logid`、`duration_ms`、`http`、`platform_code`、`site`；覆盖 `claim.skipped`（含阻塞码）、`cloud.report`、下载/上传分片耗时、窗口启停、平台原始返回码与核验结果，严禁输出 Cookie、Token、代理密码或私有鉴权串。任务详情页在「发布进度」卡片标题行右侧提供唯一的「查看发布日志」入口。

---

## 3. 核心业务链路与工程边界

### 3.1 批次执行节奏与「平台定时发布」

1. **点击「发布」即刻开跑**：批次按 `concurrency_limit` 分组并发执行不同本人账号（同 UID、同 Profile 严格互斥），本组全部结算（成功、进入审核/定时或安全失败）后等待 `group_interval_seconds` 进入下一组。
2. **平台定时发布收尾**：若任务设置了 `scheduled_publish_at`，Agent 立即上传视频、在平台表单勾选定时发布并填入目标时间后提交。收到平台预约受理回执即结算 attempt、任务置为 `scheduled`——**立即释放本机执行席位与 Profile，不阻塞批次继续跑下一条**。Cloud Scheduler 在到达 `scheduled_publish_at`（加缓冲偏移）后，将其纳入公开核验队列，核实公开后转 `published` 并事务内写入 `work` 表。

### 3.2 执行链路、提交屏障与手动兜底

自动发布（无头 `auto_submit=true`）与手动发布兜底（有头 `auto_submit=false`，支持 `pending / failed` 及未领取独立百家号定时 `queued`）共用同一套脚本与提交屏障：

```mermaid
sequenceDiagram
    participant C as Cloud
    participant A as Local Agent
    participant B as BitBrowser / 平台

    A->>C: claim / manual-fill（锁 UID 与 Profile）
    A->>B: CDP 连接开窗 + 首次实读 UID 核对
    A->>B: set_input_files 本地直传视频 + 填表
    alt 提交屏障前阻断（未登录 / 验证码 / 旧草稿 / 停止指令）
        A->>B: 安全关窗（最多重试 3 次）
        A->>C: complete（failed / cancelled + 分类码，释锁）
    else 进入提交屏障
        A->>B: 二次实读 UID 核对
        A->>C: report(stage=submitting) 换取提交许可
        alt 自动发布（auto_submit=true）
            A->>B: 唯一一次点击提交 + 监听回执
        else 手动发布（auto_submit=false）
            B-->>A: 运营微调并手动点击发布，抓包捕获回执
        end
        alt 捕获可信回执（article_id / aid）
            A->>C: report(manual_receipt / complete) → 立即转 reviewing / scheduled
            A->>B: 确认关窗（手动模式等用户关窗，超 2m 提示）
            A->>C: 释放 Profile 排他锁
        else 超时 / 断网 / 无回执
            A->>C: complete → uncertain（交由 resolve 结案）
        end
    end
```

**核心工程边界与反脆弱参数**：

| 机制 | 硬约束 / 参数 |
| :--- | :--- |
| **连接与大文件** | Playwright $\ge 1.58$ `connect_over_cdp(is_local=True)`；大视频校验 SHA-256 后以本机绝对路径直传 `set_input_files`，规避 CDP 50 MiB 限制 |
| **单次提交底线** | 本地 SQLite 落盘 `submitting` 检查点，严禁把最终提交放入自动重试循环；点击后超时或断网一律转 `uncertain` |
| **心跳与关窗容错** | 心跳容忍连续失败 **3 次（约 45s）** 再判失联中断；提交前失败重试关窗 **3 次**，仍未确认记 `browser_close_unconfirmed`（不伪装 `uncertain`） |
| **执行中校验降噪** | `readInput` 仅因致命变更中断在途尝试（任务已终止、批次已停止、账号停用/UID 变更、视频/封面删除）；Cookie/代理维护锁仅延迟 `Claim` 不杀在途尝试；合法性校验仅查当前未决尝试与回执，不受历史失败尝试连坐 |
| **手动兜底解耦** | 抓包命中回执后立即上报 `manual_receipt` 流转 `reviewing / scheduled`，与关窗释放 Profile 锁解耦 |

### 3.3 批量内容准备、AI 文案、封面渲染与文件删除保护

- **静默默认值与主表直显**：Cloud `GET /api/v1/publication/platform-rules` 下发各平台开放状态（V1 开放 `baidu / bilibili`，前端筛选与表单统一消费此配置）、字段限制、封面规格及默认项。前后端画幅方向字段与枚举统一复用 `aspect`（`landscape / portrait / square`，无 `horizontal` 同义词）。配对阶段通过 `reconcileAllocation` 保留相同配对已编文案与封面，并支持在线视频预览；选定成片后，封面面板直接消费成片 `cover_candidates`（原素材封面 + 3 张正片自动截帧）平铺一行供一键切换主图或模板底图；内容配置复用 `/publication/generate` 与 `/cover/render` SSE 流式接口，主表顶部 3 个轻量批量动作直写表格行内（默认仅补空白），审阅后点「一键全部确认」。
- **服务端封面裁切物化、模板渲染与体积压缩边界**：
  - **直接用图（成片候选 + 图片库）参数化裁切**：编辑期与本机续编草稿（Desktop SQLite / Web `localStorage`，纯 JSON，无 IndexedDB 或本地图片缓存）仅记录极简坐标 `CoverCrop { source_file_id, x, y }`（`0..1`，居中 `0.5, 0.5`，与模板底图裁切共用同一坐标模型），编辑期 0 上传（已移除 `POST /api/v1/files/publication-cover-crop`）；单批默认上限收紧至 **50 条**（`max_candidates = 50`）。正式保存任务/批次时采用「事务外前置纯校验 → 事务外 4 并发内网物化（未变跳过、原比例直通复用、同源图单次读取）→ MySQL 短事务落库」；`ValidateBatch` 仅校验源图权限与裁切后最小像素，0 写 OSS；
  - **模板合成（T2）**：`POST /cover/render` 在 Cloud `image` 模块内以 Go 图像 + OpenType + 内置 Noto CJK 字体按底图 `{ x, y }` 裁切并渲染，点击「生成封面」即落 OSS 并按 `render_input_hash` 绑定（同槽位覆盖自动删除旧图），切回默认图时清空 `*_render`；不依赖运营电脑字体，不以预览样例冒充正式成品；
  - **无引用封面短周期清理**：未被引用的 `publication_crop` 与 `publication_template` 超过 **7 天**自动物理清理（OSS 对象 + DB 记录）；
  - **图片体积超限处理**：封面图片（含直接裁切与模板合成成品）超过平台 5 MiB 限制时，服务端支持在保持原尺寸比例前提下按质量阶梯渐进压缩至阈值内；
  - **视频体积控制边界**：发布阶段不做临时二次转码（耗时长且损画质），统一在「素材生产 / 合成策略」侧由 FFmpeg 控码率（**并特别保护广告引导插入片段画质，禁止低质过度压缩**）；图片库/视频库的通用媒体工具箱留待后续「运营工具」专题单独规划。
- **文件防删除保护（悲观行锁 `SELECT ... FOR UPDATE`）**：
  - `operations_files` 扩展 `metadata_json` 与 `deleted_at`；删除图片/文件前先在事务中对 `operations_files` 目标主键加**悲观行锁**（让同一毫秒内试图“删除该文件”与“发布引用该文件”的两个并发请求排队串行），再依次检查 `image_asset`、`cover_template`、`publication_batch_reservation`、`publication_task`、`work` 引用，存在任一引用即拒绝删除。

### 3.4 10 类带前缀统一错误码 / 阻塞码字典

Cloud 与 Agent 统一采用 `<分类前缀>_<简明语义>` 编码规范，用于 `block_code`、`failure_code`、结构化日志与告警聚合：

| 前缀 | 归属域 | 标准码清单 |
| :--- | :--- | :--- |
| **`queue_*`** | 排队与调度阻塞（非失败） | `queue_capacity_full`、`queue_account_cooldown`、`queue_account_risk_paused`、`queue_not_before`、`queue_batch_waiting_group`、`queue_batch_paused`、`queue_batch_stopped`、`queue_admission_closed` |
| **`agent_*`** | 客户端 / 进程 / 下载 | `agent_offline`、`agent_upgrade_required`、`agent_token_invalid`、`agent_heartbeat_timeout`、`agent_download_failed` |
| **`browser_*`** | 比特浏览器 / Playwright DOM | `browser_service_unavailable`、`browser_profile_busy`、`browser_profile_maintenance`、`browser_open_unconfirmed`、`browser_close_unconfirmed`、`browser_closed_unexpectedly`、`browser_upload_timeout`、`browser_dom_broken` |
| **`network_*`** | 网络与窗口代理 | `network_proxy_error`、`network_connection_failed`、`network_timeout` |
| **`account_*`** | 账号登录态 / 身份 / 权限 | `account_not_logged_in`、`account_auth_expired`、`account_uid_mismatch`、`account_banned`、`account_disabled` |
| **`platform_*`** | 平台风控 / 审核 / 规则 | `platform_captcha_required`、`platform_rate_limited`、`platform_risk_blocked`、`platform_draft_exists`、`platform_tag_rejected`、`platform_cover_rejected`、`platform_schedule_invalid`、`platform_api_error` |
| **`content_*`** | 资源占用 / 输入校验 | `content_output_occupied`、`content_input_changed`、`content_invalid` |
| **`submit_*`** | 提交屏障 / 手动待提交 | `submit_manual_pending`、`submit_result_uncertain` |
| **`check_*`** | 审核与定时公开核验 | `check_not_found_3x`、`check_blocked`、`check_timeout_24h` |
| **`conflict_*`** | 接口并发 / 状态冲突 (409) | `conflict_revision`、`conflict_state`、`conflict_parent_blocked` |

---

## 4. 平台适配规则（V1 百度 + B 站，预留小红书）

Cloud 通过 `platform-rules` 与 Agent 领取时的 `supported_platforms` 能力声明双重控制开放范围（未开放平台一律拒绝创建与领取）；小红书当前关闭，仅保留配置槽位与 `Publisher` Protocol 扩展点。

| 平台 | V1 状态 | 实测字段、封面规格与核验要点 |
| :--- | :--- | :--- |
| **百度（百家号）** | **开放** | `description` 作为作品发布标题/描述；横版 `cover_file_id` 为 16:9 且至少 720×405 像素，竖版 `portrait_cover_file_id` 为 3:4 且至少 414×552 像素。新建和编辑发布任务、批次备料均校验尺寸，单张封面不超过 5 MiB。稿件与公开作品以百度数字标识与专属 URL 核验 |
| **B 站** | **开放** | 独立 `title`（$\le 80$ 字）、`description` 简介（$\le 2000$ 字，无补充可留空）、最多 10 个标签（逐条等待校验，单个被拒可跳过并记日志，至少保留 1 项）、分区按官方 `human/type2/list` ID+名称成对核对（如“游戏”=`1008`）、声明默认“内容无需标注”且与“自制禁转”独立；双封面为 **4:3 首页推荐（`cover_file_id`）+ 16:9 个人空间（`space_cover_file_id`）**；以十进制 `aid` 及匿名公开可播放证据（`playurl` 或页面 `__playinfo__` 匹配原 `cid`）确认公开 |
| **小红书** | **暂缓（预留）** | 仅保留平台枚举占位与适配层接口，不开放创建、配对或 Agent 领取 |

---

## 5. 并发保护通俗说明、接口契约与本地存储

### 5.1 幂等键、乐观锁与悲观行锁分工（防重与防冲突三件套）

| 机制 | 解决什么真实问题 | 怎么做（一句话原理） |
| :--- | :--- | :--- |
| **幂等键（`request_key` + `request_hash`）** | 防止点「新增/发布/领取」时手抖连点或网络超时重试，导致建出两条一模一样的记录 | 前端每次发起动作生成一个唯一单号 `request_key`，服务端算本次内容指纹 `request_hash` 并建唯一索引 `UNIQUE(created_by, request_key)`：同单号同内容重试直接返回上次结果；同单号内容不同直接报错拒绝 |
| **乐观锁（`revision` + `expected_revision`）** | 防止两人同时编辑同一条计划/批次/任务时，后点保存的人把先保存的改动静默覆盖掉 | 不锁表；提交时带上读取时的版本号 `expected_revision`，更新执行 `WHERE id=? AND revision=?`，若已被别人改过（影响 0 行）则提示刷新核对 |
| **悲观行锁（`SELECT ... FOR UPDATE`，严格收敛）** | 仅用于两处核心底线：① 复用现有 `files.LockAvailable` 保护文件删除；② Agent 领取任务抢物理 Profile 排他锁，防两任务打架 | 按主键升序锁单行（不锁表、不阻普通读），且**严禁在事务内做网络/AI/渲染/文件 IO**（纯 DB 事务 2~5ms 结束）；其余场景（防重复发靠唯一索引、删成片做常规引用查询、普通编辑靠乐观锁）不铺悲观锁，杜绝过度防御 |

### 5.2 关键接口契约

- **契约唯一源**：正式接口定义由 Cloud `contracts/cloud-api/v1/publication.openapi.yaml`、`contracts/cloud-agent-api/v1/publications.openapi.yaml` 及 Agent Local API 维护；Workspace 不维护第二套可写 OpenAPI。

| 业务域 | 关键路径意图（省略 `/api/v1`） | 核心语义 |
| :--- | :--- | :--- |
| **发布计划** | `GET/POST /publication-plan`、`GET/PUT /{id}`、`POST /{id}/finish`、`POST /{id}/cancel` | 渐进配置，允许新增批次挂入进行中计划；无自动跨批推进接口 |
| **发布批次** | `POST /publication-batch/allocate`、`GET/POST /publication-batch`、`PUT /{id}`、`DELETE /{id}`、`POST /{id}/start`、`pause/resume/stop` | 保存同步软预占；删除未启动批次立刻释放软预占；`start` 事务化升级硬占用并建 task |
| **发布任务** | `GET/POST /publication`、`GET /{id}`、`PUT /{id}/content`、`POST /{id}/{start,retry,cancel,resolve,check}`、`GET /{id}/copy` | `content` 支持 `pending` 与安全 `failed` 编辑文案/封面/定时；`cancel` 统一终止并释放硬占用；`resolve` 支持 `uncertain` 本人判 `failed` 及 `reviewing/scheduled` 直接判 `failed`；`check` 对 `reviewing` 随时与过点 `scheduled` 随时可用（30s 冷却）；`copy`（复用）按终态差异化返回预填载荷 |
| **内容与资源** | `GET /publication/platform-rules`、`GET /publication/output`、`POST /publication/generate`、`POST /cover/render` | `output` 返回 `soft_reserved / hard_occupied` 占用态；AI 与封面渲染共用 SSE 流式反馈 |
| **Cloud ↔ Agent** | `POST /cloud-agent/publication-task/claim`、`/{id}/report`、`/{id}/complete` | `claim` 校验 `supported_platforms`、本人归属、UID 与 Profile 排他；`report` 兼提交屏障复查与 `manual_receipt` 即时流转 |
| **Desktop ↔ Agent** | `GET/PUT/DELETE /publication-draft/{type}`、`POST /publication-run/{task_id}/manual-fill`、本地日志读取 | 本机 SQLite 续编草稿（按 `environment + user_id + draft_type` 隔离）、手动兜底（有头开窗并自动上传填表，不点最终发布）与本地系统日志读取 |

- **Agent 本机 SQLite**：统一通过 `storage/database.py` SQLAlchemy ORM 管理 `task_checkpoint`、`task_result`、`publication_draft`、`agent_metadata`；执行结果先落盘 outbox 再补报 Cloud，网络与浏览器操作严格在数据库短事务外执行。
