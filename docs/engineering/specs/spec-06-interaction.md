<!-- governance: class=stable default_load=task -->

# 互动管理工程设计

本文定义互动管理的执行架构、调度与防重机制、Cloud ↔ Agent 协议语义和并发锁序。业务规则见 [PRD 第八章：互动管理](../../product/modules/prd-06-interaction.md)；相邻模块见 [发布管理工程设计](spec-04-publishing.md)、[作品管理工程设计](spec-05-works.md)。完整字段、索引与接口格式以 Cloud migration 和 OpenAPI 为准。

---

## 1. 执行架构

```mermaid
flowchart LR
    subgraph Cloud["Cloud：裁判 + 排队"]
        CR["建任务：查重 + 生成明细"] --> Q[("明细队列")]
        AS[("账号执行状态")]
        Q --> CL["Claim：挑 1 条能执行的"]
        AS --> CL
        RP["Report：落结果 / 更新账号状态 / 推进置顶"] --> Q
        RP --> AS
        J["后台任务：租约清扫 / 主单汇总 / 熔断清队 / 过期清扫"] -.-> Q
    end
    subgraph Agent["本机 Agent：执行者"]
        P["并发池：百度 5 路 + B站 5 路"] --> W["写前登记 → R1 直连 API → 当场核对"]
        W -. "Cookie 失效" .-> R3["无头 R3 刷新会话"]
    end
    CL -- "派单 + 租约" --> P
    W -- "结果 / 续租" --> RP
```

- **执行路线**：全动作以 **R1**（本机直连 API + 账号独立代理 + 会话缓存）为主；Cookie 失效时用**无头 R3** 刷新会话。自动执行全程不弹有头窗口。
- **执行账号**：评论、点赞、收藏由**执行账号**（运营本人账号）执行；置顶、作者回复、作者删评由**作品作者号**执行。
- **单向投影**：interaction 只通过 work Service 投影接口更新作品评论数、置顶摘要和互动计数，不直写 `work` 表。
- **沿用的现网机制**：建任务 `request_key` 幂等、领取回执表 `interaction_claim_request`、上报 `report_hash` 去重、`step_results` 按步回执（已完成步骤的 comment_id 不可改）。

---

## 2. 核心数据模型（只列承载机制的关键列）

| 表 | 关键列 | 不变量 |
| :-- | :-- | :-- |
| **`interaction_account_state`**（新） | `exec_media_account_id`（主键）、`lease_item_id`、`lease_until`、`next_available_at`、`fuse_type`、`fused_at` | 每个参与执行的账号有且仅有一行，建任务时 `INSERT IGNORE`；`lease_item_id` 非空表示该号正在执行 |
| **`interaction_task`** | `task_kind`（`batch_task / single_op`）、`status`、`is_paused`、`summary_dirty`、各状态计数列 | 计数列在汇总时由 `GROUP BY` 结果直接写入，不做 `+1` 累加；类目快照写入 `interaction_task_category` 供列表权限查询 |
| **`interaction_task_item`** | 冗余的 `operator_id / platform / priority`、`exec_media_account_id`、`item_kind`（`action_set / pin`）、`depends_on_item_id`、`target_comment_id`、`action_mask`、`comment_count`、`status`、`sub_reason`、`failure_type`、`lease_token`、`lease_until`、`retry_generation`、`not_before`、`verify_after`、`cooldown_until`、`deadline_at`、`comment_refunded` | 领单只查这一张表加账号状态表，不关联主单；`sub_reason` 取值：`waiting_parent / waiting_audit / verifying / needs_decision / already_pinned_skip` |
| **`work_comment`** | `commenter_media_account_id`、`author_platform_uid`、`audit_status`（`auditing / approved / rejected`） | 同一 `platform_comment_id` 只能绑定一条互动明细 |
| **`comment_template`** | 单表 1 行 = 1 个模板组，`content` 按行拆条 | 建任务时把选中的那一条文案**快照**进明细，之后改模板不影响已建任务 |
| **`media_accounts`** | `platform_extra_json`（百度 `uk`、B 站默认收藏夹 ID） | 并发写入只能用 `JSON_SET` 原子更新 |

**索引要求**（具体定义以 migration 为准）：必须覆盖以下 6 类查询，且都不能全表扫描：
1. 按 `operator + platform + 状态 + 优先级` 领单；
2. 按任务分状态汇总；
3. 按「作品 + 执行账号」查重；
4. 按作品查置顶明细；
5. 按依赖关系或目标评论做联动；
6. 按租约 / 核对时间清扫。

---

## 3. 调度与执行机制

### 3.1 Claim 选单规则

> **一句话**：按优先级挑 1 条 queued 明细，前提是它的执行账号此刻「不忙、间隔已过、没熔断」，任务没暂停，置顶的前置评论已完成。

```mermaid
flowchart TD
    A["Agent 来领单"] --> V{"protocol = interaction.v2?"}
    V -- 否 --> E0["返回空（旧客户端）"]
    V -- 是 --> S["一条 SQL 选单：<br/>① queued 且 not_before 已到，或 uncertain(verifying) 且 verify_after 已到<br/>② 账号状态：lease 为空 / next_available_at 已到 / fuse_type 为空<br/>③ 任务未暂停；sub_reason ≠ waiting_parent<br/>ORDER BY priority, not_before, id<br/>FOR UPDATE SKIP LOCKED LIMIT 1"]
    S -- 无 --> E1["返回空"]
    S -- 有 --> K{"置顶明细?"}
    K -- 是 --> LW["锁作品行，确认无其他 running 置顶"]
    LW -- 有冲突 --> E1
    LW -- 无 --> R
    K -- 否 --> R["占 profile（R1：window_slot=0）"]
    R --> U["账号状态写 lease；明细 → running 并写 lease_until；<br/>主单用条件 UPDATE 转 running（最后执行）"]
    U --> OK["派单：queued 的派 mode=execute，uncertain 的派 mode=verify"]
```

- **优先级**：单条操作为 1，批量任务为 2。发稿不走互动队列，它的优先权靠 profile 互斥加「有发稿在等就不派互动」来保证。
- **禁止**：在一个事务里循环锁多个候选；锁主单行；领不到时批量推后明细。

### 3.2 账号执行状态：同号互斥、间隔与熔断

```mermaid
stateDiagram-v2
    [*] --> 空闲
    空闲 --> 执行中: Claim
    执行中 --> 冷却中: Report（写 next_available_at）
    执行中 --> 冷却中: 租约过期被清扫
    冷却中 --> 空闲: 间隔到点
    执行中 --> 熔断: 上报账号可恢复 / 不可恢复失败
    熔断 --> 空闲: 统一账号弹窗检查通过（account_banned 不解除）
```

- **熔断清队（异步）**：Report 事务里只写 `fuse_type`。后台任务按 `task_id` 升序，把该号的 queued 明细转为 failed，并标记 `summary_dirty`。**每批处理前重新读取 `fuse_type`**，已经解除熔断就停手。
- **解除熔断**：只清空 `fuse_type`，不自动重跑已失败的明细。

### 3.3 租约、崩溃回收与 profile 互斥

```mermaid
flowchart LR
    C["Claim：lease_until = now + 租约时长"] --> H["running 上报即续租"]
    H --> D["Report 结束：释放账号 lease 与 profile"]
    C -. "Agent 崩溃 / 断网" .-> X["清扫任务：lease_until 已过"]
    X --> X1["明细 → uncertain(verifying)，verify_after = now<br/>释放 profile 与账号 lease，标 summary_dirty"]
```

- **过期不回 queued**：租约过期的 running 明细**一律转 uncertain**，因为无法知道写请求是否已经发出。
- **R1 与发稿互斥**：`publication_profile_use` 允许 `kind='interaction' AND window_slot=0`。按 profile 的唯一约束覆盖 `window_slot>0 OR kind='interaction'`，窗口槽唯一约束只覆盖 `window_slot>0`。效果是 R1 不占发稿窗口槽，但同一个 profile 仍与发稿严格互斥。
- **R3 刷新占槽**：R3 无头刷新时，**升级同一条** profile_use 的 `window_slot`，刷新完降回 0，不另插新行。

### 3.4 写请求结果不明的防重

```mermaid
sequenceDiagram
    participant W as Agent
    participant DB as 本机 SQLite
    participant P as 平台
    participant C as Cloud
    W->>DB: 写前登记 intent(step, started_at)
    W->>P: 写请求（零底层重试）
    alt 正常返回
        W->>C: running / completed + comment_id
    else 断连
        W->>W: 等待核对间隔
        W->>P: 用发评号查自可见评论
        alt 唯一命中
            W->>C: completed + comment_id
        else 0 条或多条命中
            W->>C: uncertain(needs_decision)
        end
    end
    Note over C: 租约过期 → uncertain(verifying) → 派 mode=verify（只读，只能回报「查到」或「转人工」）
    Note over W,C: 人工重试：冷静期后 retry_generation + 1；Agent 只有看到代数增大才重新执行
```

- **核对匹配条件**：同时满足以下四条才算命中。
  - 发评号 uid 一致；
  - 内容完全一致；
  - `ctime ≥ intent 开始时间 − 时钟偏差`；
  - comment_id 不在本系统已知集合里。
- **Cloud 侧兜底**：Report 时强校验 comment_id 唯一绑定，同一条评论不能被两条明细认领。

### 3.5 置顶推进

```mermaid
flowchart LR
    A["父评论明细"] -- 成功 --> B["同事务：写入目标评论<br/>sub_reason: waiting_parent → waiting_audit<br/>not_before = 首探延迟，deadline_at = 过审时限"]
    A -- 失败 --> F1["置顶 → failed（评论未成功）"]
    B --> C["Claim：锁作品行，确认无 running 置顶"]
    C --> D{"Agent 只读探测"}
    D -- "已有置顶，且未勾选替换" --> T["already_pinned → terminated(already_pinned_skip)"]
    D -- "已过审（或替换模式）" --> E["执行置顶 → completed"]
    D -- 仍在审 --> G["still_auditing → not_before 按阶梯延后"]
    G --> C
    G -- "超过 deadline_at" --> F2["failed（等待过审超时）"]
```

- **替换模式**：置顶明细带 `replace_existing=true` 时，探测到已有置顶也照常执行置顶，不回报 `already_pinned`。
- **父评论重试的级联**：父评论被人工重试时，置顶恢复为 `waiting_parent`；人工确认成功但缺少 comment_id 时，置顶转 terminated。
- **主单已终止**：即使父评论之后完成，也不再推进置顶。
- **探测不占写间隔**：探测是只读请求，不占同号写间隔；同一作者号的多个作品可以合并批量探测。

### 3.6 主单汇总与人工操作边界

**汇总方式**：本任务的 Report 在同一事务里直接汇总；跨任务的影响只给对方打 `summary_dirty`，由后台任务按 id 升序重算。汇总按 `GROUP BY status, item_kind, sub_reason` 计数，再套用下表。

| 优先级 | 汇总条件 | 主单状态 |
| :---: | :-- | :-- |
| 1 | 尚未执行 | `pending` |
| 2 | `is_paused=1`，且有 queued / running / 核对中 | `paused` |
| 3 | 有 running 或核对中，或（有 queued 且已有完结或待人工） | `running` |
| 4 | 全部 queued | `queued` |
| 5 | 动作集全部 completed，置顶 ∈ {completed, already_pinned_skip} | `completed` |
| 6 | 全部 terminated 且 0 成功 | `terminated` |
| 7 | 有成功，且有 failed / 待人工 / 非跳过类 terminated | `partial_completed` |
| 8 | 0 成功，且有 failed 或待人工 | `failed` |

分组含义：**完结** = completed / failed / terminated；**待人工** = uncertain(needs_decision)；**核对中** = uncertain(verifying)。任务因重试重新执行时，清空 `finished_at`。

| 操作 | 作用范围 | 不碰的明细 |
| :-- | :-- | :-- |
| 终止任务 / 过期清扫 | pending、queued（过期清扫额外排除 `waiting_parent`、`waiting_audit`） | running、uncertain |
| 终止剩余未决 | failed、uncertain(needs_decision) | running、uncertain(verifying) |
| 撤销排队（单条） | 单条 queued | 其他 |
| 重试 | failed、uncertain(needs_decision)（需过冷静期），`retry_generation + 1` | 其他 |

所有批量 UPDATE 都必须带状态条件。

### 3.7 生成期防重与评论计数

- **建任务加锁**：建任务时按 id 升序锁作品行（`SELECT … FOR UPDATE`），在锁内用 `action_mask`、`comment_count` 查重并校验评论上限。
- **评论计数口径**：成功 + 排队中的评论明细，减去 `comment_refunded=1` 的明细。
- **返还规则**：只有本系统删评成功时，才给原评论明细打 `comment_refunded=1`。同步发现评论消失，不触发返还，也不触发删评联动。

### 3.8 全局加锁顺序

```mermaid
flowchart LR
    L1["明细"] --> L2["账号状态"] --> L3["作品"] --> L4["评论"] --> L5["profile_use"] --> L6["主单（最后）"]
```

所有事务都按这个顺序拿锁。Claim 用 `SKIP LOCKED` 拿明细和账号状态，不会等待。跨任务联动只改对方明细，不锁对方主单。

---

## 4. Cloud ↔ Agent 协议 v2（字段语义）

| 方向 | 字段 / 状态 | 语义 |
| :-- | :-- | :-- |
| Claim 请求 | `protocol: "interaction.v2"` | 版本门禁，缺失则返回空 |
| Claim 响应 | `mode` | `execute`：执行动作集；`verify`：只读核对，禁止发任何写请求 |
| | `retry_generation` | 人工重试代数；Agent 只有看到它增大，才丢弃本地 uncertain 记录 |
| | `lease_until`、`exec_media_account_id`、`target_platform_comment_id`、`replace_existing` | 租约截止、执行账号、置顶目标评论、是否替换已有置顶 |
| Report | `running` | 进度上报，同时续租 |
| | `failure_type` | `account_recoverable / account_banned / work_unavailable / local_env / network_transient` |
| | `still_auditing` | 置顶目标仍在审核；Cloud 映射为 queued，并按阶梯延后 `not_before` |
| | `already_pinned` | 作品已有置顶；Cloud 映射为 terminated(already_pinned_skip) |

已退役：开窗授权 `open`、`scene_closed`、同窗交接（`next / successor`）、`awaiting_human`。

---

## 5. Agent 执行护栏

- **并发与日志**：按平台分池，百度 5 路、B 站 5 路；领取日志**按并发槽隔离**，一条记录卡住不影响其他槽。
- **写请求零重试**：只读和预查请求允许退避重试；写请求断连一律走 §3.4 的核对流程。
- **本机问题先判断**：先判断是不是本机问题（断网、大面积代理故障）。是的话只在本机停止领取并上报 Agent 状态，**不再上报账号类失败**，避免误熔断一批账号。
- **比特浏览器限流**：本机 54345 接口全局限流，所有模块共用一个令牌桶；按 profile 缓存请求环境，改代理时清缓存。
- **平台行为约束**：

| 约束 | 百度 | B 站 |
| :-- | :-- | :-- |
| 执行置顶前读取当前置顶状态 | ✓ | ✓ |
| 支持发评号查自可见评论（核对用） | ✓ | ✓（评论列表按时间排序） |
| 点赞 / 收藏为非开关接口，执行前预查 | ✓ | ✓ |
| 不可恢复的封停码 | — | `-102` → `account_banned` |

---

## 6. 技术配置默认值（影响正确性）

| 配置 | 默认值 |
| :-- | :-- |
| Agent 并发 | 百度 5 + B 站 5 |
| 明细租约时长 | 90s，running 上报即续租 |
| 租约清扫周期 | 30s |
| 主单汇总 / 熔断清队周期 | 1~2s |
| 同号写间隔 | 百度 5~8s；B 站 8~10s（待补测定死） |
| 断连核对等待 | 5s |
| 置顶首探延迟 / 探测阶梯 / 过审时限 | +10s / 15s → 30s → 60s → 120s / 15 分钟 |
| 时钟偏差容忍 | 30s |
| 人工重试冷静期、任务有效期、每人排队上限 | 待 CHG-3 定值 |
