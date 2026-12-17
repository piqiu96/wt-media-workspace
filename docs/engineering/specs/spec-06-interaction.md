<!-- governance: class=stable default_load=task -->

# 互动管理工程设计

本文定义互动管理（`评论管理` 与 `互动任务`）的跨端架构、核心表模型、评论同步调度、本机 Profile 互斥队列与作品状态回写机制。产品规则见 [PRD 第八章：互动管理](../../product/modules/prd-06-interaction.md)；相邻模块见 [发布管理工程设计](spec-04-publishing.md)、[作品管理工程设计](spec-05-works.md)。

---

## 1. 模块边界与跨端架构

互动管理在 Cloud 侧独立落地为 `internal/modules/interaction/`（共用前端归 `web/src/modules/interaction/`），采用**「云端集中拟稿与队列编排 + 本机 Agent 异步浏览器执行」**模式，**V1 优先覆盖百度（百家号）与 B 站，小红书预留适配位**。

```mermaid
flowchart LR
    UI["共用 Vue<br/>(评论管理 / 互动任务 / 作品速览弹窗)"] --> INT["Cloud interaction Service"]
    INT --> DB[("MySQL<br/>work_comment / interaction_task / item / comment_template")]
    INT -->|"事务内回写置顶/未读投影"| WORK["Cloud work Service"]
    INT --> AI["文案模型客户端<br/>(AI 回复草稿)"]
    AGENT["Local Agent<br/>(Playwright)"] -->|"Claim / Report (共用 Profile 排他锁)"| INT
    AGENT --> B["BitBrowser 账号 Profile"]
```

核心解耦边界：
- **与 `publish` 完全松耦合**：不在 `publication_task` 或 `publication_batch` 中增加互动字段；首评/补发评论仅在作品确认公开（`work` 落库）后由人工入口或后续可选规则触发；
- **单向更新 `work` 投影**：评论同步或互动任务完成后，`interaction` Service 调用 `work` Service 的投影更新接口维护 `comment_count / unread_comment_count / has_pinned_comment / pinned_comment_summary`，不直接写 `work` 表；
- **合规边界**：任务动作限定在 `first_comment / supplement_comment / reply / pin / unpin / delete` 及**仅限作品原发布账号本人单次执行**的 `like / favorite`（服务端强校验 `media_account_id == work.media_account_id`）；不建设多账号协同批量刷赞、刷收藏或刷投币等自动化能力。

---

## 2. 核心数据模型

遵循统一建表约定（自增 `BIGINT UNSIGNED` 主键、对外十进制字符串、UTC `DATETIME(6)`、`revision` 乐观锁）。

### 2.1 评论归档表：`work_comment`（瘦表 + `extra_json`）

为了同时满足「评论管理跨作品分页/未回复筛选」与「表结构简洁」，仅将筛选排序必备字段独立成列，各平台非筛选杂项（头像、评论点赞数、楼中楼父 ID、平台原始元数据等）统一收进单个 `extra_json` 列：

| 关键字段 | 类型 / 说明 |
| :--- | :--- |
| `id`, `team_id`, `operator_id`, `work_id`, `media_account_id` | 主键与归属关联 |
| `platform`, `platform_comment_id` | `UNIQUE(platform, platform_comment_id)` 防重复同步 |
| `author_name`, `content`, `commented_at` | 评论人昵称、评论正文与平台评论时间 |
| `reply_status` | `unreplied`（未回复）/ `replied`（已回复）/ `ignored`（已忽略） |
| `is_pinned`, `is_deleted` | 是否为该作品当前置顶评论、是否已删除 |
| `extra_json` | `JSON NULL`，存放平台差异字段（头像、点赞数、父评论 ID、原始信息等，不参与筛选索引） |
| `synced_at`, `created_at`, `updated_at` | 最近同步与审计时间 |

索引：`UNIQUE(platform, platform_comment_id)`；`(work_id, is_pinned DESC, commented_at DESC)` 供「评论速览弹窗」与按作品筛选；`(team_id, reply_status, commented_at DESC)` 供「评论管理」默认未回复排序。

### 2.2 互动任务主表与明细行：`interaction_task` & `interaction_task_item`

采用**「主任务单 + 明细行」**结构：无论是单条回复还是勾选 10 条评论「批量回复 / 批量置顶 / 批量删除」，在任务列表都只呈现 **1 行任务**（防止批量操作刷屏），明细行支持**有序组合动作与按步断点重试**。

#### 主任务单：`interaction_task`

| 关键字段 | 类型 / 说明 |
| :--- | :--- |
| `id`, `team_id`, `operator_id`, `platform`, `name` | 主键、团队、执行人（本机执行归属单人）、平台与任务名称 |
| `interval_seconds` | `INT UNSIGNED NOT NULL DEFAULT 10`，作品间默认冷却间隔（可在新增配置时按需调整） |
| `step_interval_seconds` | `INT UNSIGNED NOT NULL DEFAULT 3`，单条明细内动作步间默认固定间隔秒数（可在单条互动流中覆写） |
| `total_count`, `completed_count`, `failed_count` | 明细总数、成功数、失败数（列表直观展示 `8/10` 进度） |
| `status` | `pending`（待执行）/ `queued`（排队中）/ `running`（执行中）/ `awaiting_human`（等待人工）/ `completed`（已完成）/ `partial_completed`（部分完成）/ `failed`（执行失败）/ `cancelled`（已取消） |
| `request_key`, `revision`, `started_at`, `finished_at` | 幂等防重、乐观锁与起止时间 |

#### 任务明细行：`interaction_task_item`

| 关键字段 | 类型 / 说明 |
| :--- | :--- |
| `id`, `task_id`, `item_order` | 主键、所属主任务单与执行顺序 |
| `work_id`, `target_comment_id` | 目标作品 ID（必填，用于索引与作品投影更新）；关联原评论 ID（可空，仅用于快速检索某评论是否有在途任务；具体步骤依赖仍以 `actions_json` 为准） |
| `media_account_id`, `platform_account_uid` | 执行账号与真实平台 UID；**不静态存 `browser_profile_id`**，防止待执行期间账号换绑窗口导致失效（由 Agent 领取执行时动态读取当前绑定 Profile 并冻结入执行记录） |
| `actions_json` | `JSON NOT NULL`，**结构化有序步骤数组** `[{step, action, params?}]`（替代外层孤立 `content` 列）：无参数动作（如 `like`、`favorite`）省略 `params`；有依赖数据的动作自带 `params`（如评论正文 `content`、已有评论 `target_comment_id`，或显式引用前置步骤产出的评论 ID `target_from_step: <step>`，保存时校验 `target_from_step < 当前 step` 且该步产出评论 ID）。其中 `like`、`favorite` 服务端强制校验 `media_account_id == work.media_account_id` |
| `step_results_json` | `JSON NOT NULL`，按 `step` 一一对应记录每步真实回执（如第 1 步发评论成功记下 `platform_comment_id`；若第 2 步置顶失败，**重试时自动跳过已完成步骤，仅重跑失败步，严防重复发评论**） |
| `status`, `attempt_count`, `failure_code`, `failure_message` | 明细级状态（支持对单条失败明细单独重试或放弃） |

`actions_json` 与 `step_results_json` 结构示例：

```json
// 例 1：发首评 → 作者本人点赞 → 置顶第 1 步发出的首评（即使中间隔了 like 也能精准指向 step 1）
// actions_json:
[
  { "step": 1, "action": "first_comment", "params": { "content": "大家最喜欢哪个 Boss？评论区聊聊！" } },
  { "step": 2, "action": "like" },
  { "step": 3, "action": "pin",           "params": { "target_from_step": 1 } }
]

// step_results_json（若第 3 步置顶超时失败，重试时跳过已完成的 step 1、2，直接取 step 1 的 77889900 重跑 step 3）：
[
  { "step": 1, "status": "completed", "platform_comment_id": "77889900", "finished_at": "2026-12-08T05:30:00Z" },
  { "step": 2, "status": "completed", "finished_at": "2026-12-08T05:30:03Z" },
  { "step": 3, "status": "failed",    "error_code": "timeout", "error_message": "置顶按钮响应超时" }
]

// 例 2：回复粉丝评论 + 置顶该评论
// actions_json:
[
  { "step": 1, "action": "reply", "params": { "target_comment_id": "90012", "content": "游戏名叫《XX》，简介里有攻略～" } },
  { "step": 2, "action": "pin",   "params": { "target_comment_id": "90012" } }
]
```

### 2.3 评论模板表：`comment_template`（团队公共 + 个人私有）

| 关键字段 | 类型 / 说明 |
| :--- | :--- |
| `id`, `team_id`, `scope`, `owner_id` | `scope` 为 `team`（团队公共，由高级运营/管理员维护，全团队只读选用）或 `personal`（个人私有，归 `owner_id` 本人维护与可见） |
| `platform`, `category_id`, `template_type` | `platform` 可空/空串表示全平台通用，`category_id=0` 表示通用（仅作快捷筛选，不做强匹配拦截）；`template_type` 为 `reply`（快捷回复）或 `first_comment`（首评引导） |
| `title`, `content`, `enabled`, `revision` | 模板短标题、话术正文、启停状态与乐观锁 |

索引：`(team_id, scope, owner_id, category_id, enabled)`；支持通过「复制」接口将一条团队公共评论模板克隆为当前用户的 `scope='personal'` 私有模板做个性化微调。

---

## 3. 评论同步与本机 Profile 互斥执行

### 3.1 评论同步策略（Local Agent 驱动）

- **自动同步范围**：Cloud Scheduler 扫描满足以下任一条件且负责人在线的作品生成拉取任务，由本机 Agent 领取执行（离线顺延，不建云端无头爬虫）：
  1. 发布 `7 天内` 的新公开作品（周期与作品指标采集错峰，如每 `2~6h` 拉取一次）；
  2. 带有 `viral`（爆款）或 `watch`（重点关注）标签的作品（延长至 `14 天`）。
- **按需手动拉取**：运营在「评论管理」点击「拉取评论」时，为当前筛选目标写入即时同步请求。
- **幂等入库与投影全量重算**：同步结果按 `(platform, platform_comment_id)` Upsert 进 `work_comment`，同一事务内调用 `work` Service **按平台最新真实状态全量重算** `comment_count / unread_comment_count / has_pinned_comment / pinned_comment_summary`（若原置顶评论在平台已被删除或取消置顶，旧评论 `is_pinned` 置 `0`，作品表同步置 `has_pinned_comment=0` 且清空 `pinned_comment_summary=''`）。

### 3.2 与发布任务共用本机 Profile 互斥锁与同窗口会话复用

- **动态读取 Profile 与物理窗口排他**：Agent 领取待执行明细时，Cloud 实时读取 `media_account_id` 当前绑定的 `browser_profile_id` 并冻结进本次执行记录，同时与 `publication_task` **争用同一份 `(bitbrowser_owner, profile_id)` 物理 Profile 排他记录**；Agent 本机同步加同一把 Profile 锁，严禁同一窗口同时跑发布和发评论。
- **同账号窗口会话复用**：同一任务单（或连续排队）中若有多条明细属于同一个物理 Profile，Agent **复用已打开的同一个 BitBrowser 窗口按 `interval_seconds` 依次执行完再关窗**，避免批量回复 10 条时反复开关 10 次浏览器。
- **优先级策略**：同一 Profile 同时存在待领取发布任务与互动任务（或评论同步）时，**优先放行发布任务**，避免互动任务阻塞正常发稿。
- **按步断点防重与结果回写**：每条明细按 `actions_json` 顺序执行，每完成一步立即记录 `step_results_json`（如发评论返回 `platform_comment_id`）；点击发送后超时/断网严禁静默重发，重试时跳过已完成步骤仅跑失败步。全部明细收尾后，主任务按 `completed_count` 与 `total_count` 自动收敛为 `completed`、`partial_completed` 或 `failed`，并事务内更新 `work_comment` 及 `work` 投影字段。

---

## 4. 关键接口契约与权限红线

### 4.1 核心路径意图（省略 `/api/v1`）

| 域 | 接口 | 核心语义 |
| :--- | :--- | :--- |
| **评论管理** | `GET /comment`、`POST /comment/sync`、`POST /comment/batch-action`、`POST /comment/{id}/ai-draft` | 标准筛选列表（支持 `work_id` 直达）；单条或批量勾选回复/置顶/取消置顶/删除均生成一条 `interaction_task`（含对应 `items`）异步入队，Info Toast 提示 `任务已提交` |
| **作品速览弹窗** | `GET /work/{id}/comment-preview` | 只读返回当前置顶评论 + 最新 5~10 条评论摘要，供作品列表/详情轻量弹窗消费 |
| **互动任务** | `GET/POST /interaction-task`、`GET/PUT /{id}`、`POST /{id}/{start,cancel}`、`POST /{id}/items/{item_id}/{retry,abandon}` | 新增首评/补发或批量任务、编辑配置、执行/取消，以及详情内对单条失败明细按步重试或放弃 |
| **评论模板** | `GET/POST /comment-template`、`PUT/DELETE /{id}`、`POST /{id}/copy-to-personal` | 维护团队公共（高级运营/管理员）与个人私有评论模板，支持将公共模板一键复制为个人私有模板 |
| **Cloud ↔ Agent** | `POST /cloud-agent/interaction-task/claim`、`/{id}/items/{item_id}/report`、`POST /cloud-agent/comment-sync/claim`、`/{id}/report` | 领取时动态查账号当前 Profile 并争用共用排他锁；支持同 Profile 连续明细复用窗口执行 |

### 4.2 权限与安全红线

- **普通运营**：仅可查看授权范围内评论，仅可使用**本人账号**新增、执行、重试或处理人工验证；
- **高级运营**：可查看本团队授权范围内评论与任务进度，但对成员互动任务**禁止代执行、代重试或代操作本机窗口**；
- **管理员（技术）**：仅保留全局只读查看与云端管理，前端隐藏本机执行入口，后端不签发互动执行 Agent 凭证。
