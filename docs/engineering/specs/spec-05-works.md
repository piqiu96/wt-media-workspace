<!-- governance: class=stable default_load=task -->

# 作品管理工程设计

本文定义作品管理的数据模型、指标与评论采集调度、增量计算和复刻编排机制。业务规则见 [PRD 第七章：作品管理](../../product/modules/prd-05-works.md)；相邻模块见 [发布管理工程设计](spec-04-publishing.md)、[互动管理工程设计](spec-06-interaction.md)。完整字段、索引与接口格式以 Cloud migration 和 OpenAPI 为准。

---

## 1. 模块边界

```mermaid
flowchart LR
    PUB["publish Service"] -->|"确认公开（同事务）"| WORK["work Service"]
    INT["interaction Service"] -->|"评论 / 置顶 / 互动投影"| WORK
    AGENT["本机 Agent"] -->|"按账号 Claim / Report 指标与评论"| WORK
    WORK -->|"复刻编排"| DISC["discovery / materials"]
    WORK -->|"复刻编排"| PROD["production"]
    WORK -->|"复刻编排"| PUB
```

- **唯一公开台账 `work`**：只由 publish Service 在确认公开的事务内调用 `work.RecordPublication` 写入；按 `UNIQUE(platform, platform_work_id)` 去重。
- **跨模块只调 Service**：interaction 和复刻编排都通过 Service 接口读写作品，不直接访问对方的表。

---

## 2. 核心数据模型（只列承载机制的关键列）

| 表 | 关键列 | 不变量 |
| :-- | :-- | :-- |
| **`work`** | `work_status`（`normal / suspected_abnormal / unavailable`）、`tags_json`（含来源：自动 / 人工）、`has_pinned_comment`、`pinned_comment_summary`、`comment_count`、`unread_comment_count`、`sync_enabled`、`sync_resume_until`、`platform_thread_id` | 置顶投影在每次评论同步、系统内取消置顶或删评时，按平台真实状态全量重算；恢复同步时写入 `sync_resume_until = now + 续采期` |
| **`work_metric`** | 各项指标（可空，区分 `—` 与 `0`）、`status`、`next_attempt_at`、`failures`、`lease_token`、`lease_until`、`delta_view_6h / 24h`、`auto_collect_stopped` | 采集失败不覆盖旧指标；租约过期后自动释放 |
| **`work_metric_snapshot`** | `(work_id, collected_at)` | 每次采集成功写 1 条，用于计算增量和趋势 |
| **`account_sync_state`** | 主键 `(media_account_id, sync_kind)`、`status`、`next_due_at`、`requested_work_ids_json`、`lease_token`、`lease_until`、`paused_reason` | 指标和评论各有一行；暂停只影响对应的 kind，不连带发稿 |
| **`work_replication_task / item`** | 总单：`mode`、`status`、`target_count`、`composed_count`、`published_count`、`compose_batch_id`、`publication_batch_id`；明细：每条成片对应「账号 ↔ 合成任务 ↔ 成片 ↔ 发布任务」 | 三个计数独立维护，降量或失败都不改 `target_count`；明细用于定位单条失败、单独重试或降量剔除 |

---

## 3. 指标与评论采集调度

### 3.1 按账号批量采集

```mermaid
sequenceDiagram
    participant A as 本机 Agent
    participant C as Cloud
    participant P as 平台
    A->>C: Claim（按 kind：metrics / comments）
    C->>C: 优先派单作品直拉；否则选 next_due_at 已到或 queued 的账号（SKIP LOCKED）
    C-->>A: 账号 + 本次要拉的作品（到期作品 + requested 作品）+ 租约
    A->>P: 按账号批量拉取（每页 50 条）；批量页没覆盖的 requested 作品单独精确拉取
    A->>C: Report
    C->>C: 同事务：写指标 / 评论 → 计算增量与打标 → 重算该账号的 next_due_at
```

- **评论也走定时档**：评论同步与指标同步同样按 `next_due_at` 定时领取。每次只拉**到期作品和 requested 作品**，不拉全量最近作品。
- **进页不抓**：列表查询不触发平台抓取；只有作品详情从未采集过时，通过 `DirectBroker` 静默补采 1 次。
- **单实例约束**：`DirectBroker` 是内存实现，所以 Cloud 只能单实例部署。
- **删稿识别**：精准识别删稿 / 私密后置 `work_status='unavailable'` 并停采；与登录失效、风控严格区分。登录失效或风控时，只暂停该账号对应 kind 的同步，统一账号弹窗检查通过后恢复。

### 3.2 `next_due_at` 如何计算

```mermaid
flowchart LR
    T["各作品的档位到期时间<br/>（发布时长 + 标签 + 同步开关）"] --> MIN["账号 next_due_at = 最早到期时间"]
    EV["TriggerEvent<br/>首次公开 / 发评后补拉"] -->|"LEAST(原值, now + 延时)"| MIN
    MAN["手动刷新"] -->|"受手动冷却限制，合并 requested"| Q["status = queued"]
    MIN --> CL["到点可被 Claim"]
    Q --> CL
```

- **作品档位**（发布后时长）：`0~24h`、`1~7 天`、`7~14 天`（7~14 天这一档只针对带爆款 / 高潜 / 重点关注标签，或 `now < sync_resume_until` 的作品）。超出档位，或 `sync_enabled=0` 时，作品不参与计算；满期置 `auto_collect_stopped=1`。
- **`TriggerEvent`**：不受手动冷却、发稿后冷却的限制；合并 `requested_work_ids` 时，超过上限**保留最新的**。
- **离线补采**：桌面端重新上线后，到期账号自然会被领取，按当前发布时长落入对应档位。

### 3.3 评论同步的标删与审核中保护

```mermaid
flowchart TD
    S["全量评论同步结果"] --> A{"本地评论是否出现在公开列表?"}
    A -- 出现 --> AP["audit_status = approved，is_deleted = 0"]
    A -- 未出现 --> B{"audit_status = auditing?"}
    B -- 否 --> DEL["is_deleted = 1"]
    B -- 是 --> C{"超过审核宽限期?"}
    C -- 否 --> KEEP["保持 auditing，不标删"]
    C -- 是 --> REJ["audit_status = rejected"]
```

- **同步不触发联动**：同步推断出的删除，**不触发**删评联动，也**不返还**评论次数；这两件事只由本系统的删评动作触发（见 [spec-06 §3.7](spec-06-interaction.md#37-生成期防重与评论计数)）。

### 3.4 采集成功时的同事务处理

1. 写入快照，更新最新指标（百度同时回填 `platform_thread_id`）；
2. 找到 6h / 24h 前最近的一条快照，计算 `delta_view_6h / 24h`；
3. 增量命中平台阈值时，自动追加 `high_potential` 或 `viral` 标签；
4. 巡检：发布满 24h 且播放为 0 置 `suspected_abnormal`，播放大于 0 恢复 `normal`。

采集失败时不覆盖旧指标，按指数退避重试。

---

## 4. 复刻任务编排

```mermaid
flowchart TD
    P["pending"] --> MP["material_preparing"]
    MP -->|失败| MPF["material_failed"]
    MPF -->|"重试 / 上传素材"| MP
    MP -->|素材就绪| COMP["composing"]
    COMP -->|"全部成功 + 内容就绪"| PR["publish_ready"]
    COMP -->|缺量| CP["compose_partial"]
    CP -->|重试失败项| COMP
    CP -->|降量发布| PR
    PR -->|发布| PUB["publishing"]
    PUB --> DONE["completed"]
    PUB --> PART["partial_completed"]
    PUB --> FAIL["failed"]
```

- **幂等推进**：Scheduler 周期扫描进行中的复刻单，按阶段推进，绝不重复创建合成批次或发布批次。
- **发起即开跑**：`start_immediately=true` 时，在创建事务内直接进入 `material_preparing`。内部复刻强制 `target_platform == source_work.platform`。
- **素材阶段**：内部复刻优先复用原素材，已过期则按原链接重抓；外部复刻调用 discovery 抓取。
- **合成与配内容**：调用 production 创建合成批次。全部完成后，N 条成片合并为 1 次 AI 请求生成标题，按封面方式渲染封面，然后创建 `source_type='replication'` 的待发发布批次（带软预占）。
- **降量发布**：把失败的明细标为 `dropped`，只用成功的成片组装发布批次，`target_count` 保持不变。
- **收敛**：关联发布批次有 failed 或 uncertain 时置 `has_exception=1`；批次结束且没有未决任务时，按 `published_count` 和 `target_count` 收敛为终态。

---

## 5. 关键接口（路径意图，省略 `/api/v1`）

| 域 | 接口 | 语义 |
| :-- | :-- | :-- |
| 作品查询 | `GET /work`、`/work/summary`、`/work/{id}`、`/work/{id}/metric-snapshots` | 支持按状态、标签、是否置顶筛选和排序；返回趋势数据 |
| 作品变更 | `POST /work/metrics/refresh`、`POST /work/sync-switch`、`PUT /work/{id}/tags` | 手动刷新入队；批量切换同步开关；人工打标 |
| Cloud ↔ Agent | `POST /cloud-agent/work-metrics/claim`、`/{id}/report` | 按账号租约领取与上报 |
| 复刻 | `GET/POST /work-replication`、`/{id}/{start,retry-material,upload-material,retry-compose,degrade-to-publish,publish,cancel}` | 受 `request_key` / `expected_revision` 保护 |

---

## 6. 技术配置默认值（影响正确性）

| 配置 | 默认值 |
| :-- | :-- |
| 档位频率 | 0~24h 每 4 小时；1~7 天每天 1~2 次；7~14 天每天 1 次 |
| 恢复同步续采期 | 7 天 |
| 采集租约 | 90s |
| 失败退避 | 5m → 10m → 20m → 40m → 60m |
| 手动刷新冷却 | 5 分钟（按账号） |
| 发稿后跳过采集 | 15 分钟（`TriggerEvent` 不受此限制） |
| `requested_work_ids` 上限 | 200（超出时保留最新） |
| 批量接口每页条数 | 50 |
| 审核中评论宽限期 | 24h |
| 发评后补拉延时（过审窗口） | 待 CHG-6 定值 |
