<!-- governance: class=stable default_load=task -->

# 作品管理工程设计

本文定义作品管理（`作品列表` 与 `复刻任务`）的数据模型、多平台指标衰减采集、单作品增量趋势、异常巡检与跨模块复刻编排。产品规则见 [PRD 第七章：作品管理](../../product/modules/prd-05-works.md)；相邻模块见 [发布管理工程设计](spec-04-publishing.md)、[互动管理工程设计](spec-06-interaction.md)。

---

## 1. 模块边界与现有代码基线

Cloud 仓 `internal/modules/work/`（前端 `web/src/modules/work/`，路由 `/work`）已具备以下生产基线：
- **唯一公开作品表 `work`**：由 `publish` Service 在事务内调用 `work.RecordPublication` 写入，按 `UNIQUE(platform, platform_work_id)` 去重；已实现列表、详情、统计卡（`Summary`）与 `cover_file_id` 删除保护；
- **指标表 `work_metric` 与快照表 `work_metric_snapshot`**：已实现 B 站公开接口的 Local Agent `Claim / Report` 租约采集，且每次采集成功均落一条快照记录。

本设计在现有基线上做**向后兼容增量演进**：
1. 扩展平台支持至 **B 站 + 百度（百家号）**（小红书暂缓，预留平台适配位），并将采集频率从硬编码 `1h` 无限轮询改造为**「前快后慢 7 天衰减（爆款延至 14 天）」**；
2. 利用已有 `work_metric_snapshot` 计算 `1h / 6h / 24h` 增量、驱动单作品趋势折线图与自动爆款/异常巡检；
3. 新增**复刻任务**跨模块编排能力（严格遵守“跨模块只调 Service，禁止跨模块直访 Repository”约束）。

```mermaid
flowchart LR
    PUB["publish Service"] -->|"确认公开 (事务内)"| WORK["Cloud work Service"]
    INT["interaction Service"] -->|"回写置顶/未读投影"| WORK
    WORK --> DB[("MySQL<br/>work / work_metric / snapshot / replication")]
    AGENT["Local Agent"] -->|"Claim / Report 指标"| WORK
    WORK -->|"复刻编排"| DISC["discovery / materials Service"]
    WORK -->|"复刻编排"| PROD["production Service<br/>(去重合成批次)"]
    WORK -->|"复刻编排"| PUB
```

---

## 2. 核心数据模型

### 2.1 作品主表：`work`（现有表增量扩展）

在现有 `work` 字段（`id`, `platform`, `platform_work_id`, `work_url`, `platform_account_uid`, `media_account_id`, `operator_id`, `team_id`, `category_id`, `publication_id`, `attempt_id`, `composite_output_id`, `title`, `cover_file_id`, `video_sha256`, `published_at`, `first_observed_at`）基础上，新增两类字段：

| 新增字段 | 类型 / 默认值 | 用途 |
| :--- | :--- | :--- |
| `work_status` | `VARCHAR(24) NOT NULL DEFAULT 'normal'` | 巡检状态：`normal`（正常）/ `suspected_abnormal`（疑似异常）/ `unavailable`（已下架/不可访问） |
| `tags_json` | `JSON NOT NULL`（默认 `[]`） | 表现标签数组：`viral`（爆款）、`high_potential`（高潜）、`watch`（重点关注）；同时记录自动/人工来源 |
| `comment_count`, `unread_comment_count` | `INT UNSIGNED NOT NULL DEFAULT 0` | 作品级评论与未回复投影（由 `interaction` Service 更新） |
| `has_pinned_comment` | `TINYINT(1) NOT NULL DEFAULT 0` | 是否已有置顶评论（支持列表按“未置顶”快速筛选） |
| `pinned_comment_summary` | `VARCHAR(300) NOT NULL DEFAULT ''` | 当前置顶评论正文摘要（作品详情直接展示）。**清空规则**：每次评论同步或在系统内取消置顶/删评时，均以平台当前真实置顶状态全量重算；若置顶评论已在平台被删除或取消置顶，同事务将 `has_pinned_comment` 置 `0` 并清空 `pinned_comment_summary = ''` |

### 2.2 指标与快照表：`work_metric` & `work_metric_snapshot`

沿用 Cloud 现有 `work_metric`（含 `view, like, favorite, coin, reply, danmaku` 可空指针区分 `—` 与 `0`）和 `work_metric_snapshot`（`(work_id, collected_at)` 索引）。其中 `work_metric` 现有 6 个采集控制字段的含义如下：

| 控制字段 | 作用（通俗说明） |
| :--- | :--- |
| `status` | 采集队列状态：`queued`（待抓取）/ `refreshing`（抓取中）/ `ready`（已拿到最新）/ `failed`（上次失败） |
| `last_error` | 上次失败原因码（如限流 `rate_limited`、不可访问 `unavailable`、账号不匹配 `identity_mismatch`） |
| `next_attempt_at` | 下一次允许 Agent 领取抓取的时间点（控制前快后慢衰减频率、以及关机次日开机补采的核心时钟） |
| `failures` | 连续失败次数，用于计算指数退避间隔（`5m → 10m → 20m → 40m → 60m`），采集成功立即清零 |
| `lease_token`, `lease_until` | **90 秒防撞车临时凭证**：Agent 领走后发一张 90 秒有效的 `lease_token` 防止重复领取；若电脑突然关机崩溃，90 秒过期自动释放不卡死，上报时须核对凭证防旧报文覆盖 |

在此基础上，在 `work_metric` 增加**物化增量列**，支持作品列表直接走索引排序与爆款筛选，避免列表分页时实时扫描快照表：
- `delta_view_1h`, `delta_view_6h`, `delta_view_24h`（`BIGINT UNSIGNED NULL`）；
- `auto_collect_stopped`（`TINYINT(1) NOT NULL DEFAULT 0`，超过活跃期后置 1，手动刷新可临时唤醒一次）。
- 列表排序字段扩展：`published_at DESC`（默认）、`view DESC`、`like DESC`、`delta_view_24h DESC`。

### 2.3 复刻任务表：`work_replication_task` & `work_replication_item`

采用**「订单主表 + 订单明细表」**结构：

| 表 | 关键字段 | 说明 |
| :--- | :--- | :--- |
| **`work_replication_task`**（复刻总单） | `id`, `team_id`, `operator_id`, `mode`（`internal / external`）, `source_work_id`（内部复刻，强制同平台禁止跨平台）, `source_url`（外部复刻）, `category_id`, `target_platform`, `compose_strategy_id`, `target_count`, `content_preset_json`（`copywriting_style_id`、`cover_mode: direct \| template`、可选 `cover_template_id` 与业务底图 `background_image_asset_id`）, `material_id`, `compose_batch_id`, `publication_batch_id`, `status`, `has_exception`（异常角标布尔）, `composed_count`, `published_count`, `revision`, `request_key` | 记录整次复刻的目标、预设与三段总进度；新建支持 `start_immediately` 直接进入 `material_preparing`（兼容历史 `pending` 记录）；三组计数独立维护，不覆盖 `target_count` |
| **`work_replication_item`**（复刻明细行） | `id`, `replication_task_id`, `item_order`, `media_account_id`, `platform_account_uid`, `compose_task_id`, `composite_output_id`, `publication_task_id`, `status`, `error_message` | 对应目标成片数的 N 条明细行，精准映射每条的「目标账号 ↔ 合成任务 ↔ 成片 ↔ 发布任务」；**核心用途**是让合成部分失败时能定位并**单独重试失败行**，或在「降量发布」时把失败行剔除、仅拿成功行配对原定账号组装发布批次 |

---

## 3. 指标采集租约与「前快后慢」衰减调度

### 3.1 领取与上报协议（Local Agent）

复用现有 `ClaimMetrics`（`FOR UPDATE SKIP LOCKED` + `90s` 随机 `lease_token`）与 `ReportMetrics`：
- **平台扩展**：领取查询条件由 `work.platform='bilibili'` 放宽为按 Agent 声明的 `supported_platforms` 过滤（V1 为 `bilibili` 与 `baidu`）；B 站仍走无 Cookie 公开接口不占浏览器窗口，百度按账号环境读取创作者后台数据并遵守与发布任务同一 Profile 排他。
- **批量手动刷新**：`POST /api/v1/work/metrics/refresh` 接收 `work_ids[]`（批量勾选）或单条 ID，权限校验后批量置 `status='queued', next_attempt_at=NOW()`（正在有效租约内的跳过），前端 Toast 提示「已请求更新，负责人登录桌面端后自动获取」。

### 3.2 衰减调度、增量计算与巡检规则

每次 `ReportMetrics` 成功入库时，在同一事务内完成四件事：
1. 写入 `work_metric_snapshot`，更新 `work_metric` 最新计数；
2. 查询该作品 `1h / 6h / 24h` 前最近一条快照，回填 `delta_view_1h / delta_view_6h / delta_view_24h`；
3. **自动打标与巡检**：
   - 若 `delta_view_6h` 或 `delta_view_24h` 命中平台配置阈值，自动向 `work.tags_json` 追加 `high_potential` 或 `viral`；
   - 若上报明确错误 `work_deleted / unavailable` 则置 `work_status='unavailable'`；若发布满 24h 且累计 `view == 0`，置 `work_status='suspected_abnormal'`；
4. **计算下一次 `next_attempt_at`（初期加密 + 前快后慢衰减）**：

| 发布后时长 `age = now - work.published_at` | 下次调度间隔 | 说明 |
| :--- | :--- | :--- |
| **首次公开入库** | **立即入队**（0~10 分钟内抓第 1 次） | 避免刚发完前 1 小时一直看到 0 或 `—` |
| `0 ~ 3h` | `30 分钟` | 紧盯冷启初期数据跳动 |
| `3 ~ 6h` | `1 小时` | 捕获早期起量与 6h 增量 |
| `6 ~ 24h` | `3 小时` | 持续跟踪首日推流与 24h 增量 |
| `1 ~ 3d`（24 ~ 72h） | `6 小时` | 跟踪二次推流 |
| `3 ~ 7d` | `24 小时`（每天 1 次） | 记录周度定型表现 |
| `> 7d`（普通作品） / `> 14d`（含 `viral` 标签） | **停止自动采集**（`auto_collect_stopped=1`） | 仅保留按需手动刷新 |

- **关机离线 / 次日开机补采规则**：
  - 运营发完稿即关机时，桌面端离线期间不触发抓取；
  - **次日开机登录桌面端后**，Agent 扫描所有 `next_attempt_at <= NOW()` 的作品，**立即补采 1 次最新数据**（绝不把关机期间错过的次数连发 N 遍）；
  - 补采完成后，直接按**当前真实已发布时长 `NOW() - published_at`** 落入上表对应档位计算下次时间；若中间无早期快照，窗口增量以发布起点 `0` 为基线计算，保证数字真实无误。

采集失败（`rate_limited / unavailable / invalid_response`）不覆写已有计数，沿用 `5m → 10m → 20m → 40m → 60m` 指数退避重试。

---

## 4. 复刻任务跨模块编排状态机

Cloud Scheduler 周期扫描处于进行中状态的 `work_replication_task`，按阶段推进状态并保证幂等（绝不重复建合成批次或发布批次）；枚举命名按阶段前缀严格对称：

```mermaid
flowchart TD
    P["pending<br/>(待开始)"] -->|"执行"| MP["material_preparing<br/>(素材准备中)"]
    MP -->|"失败"| MPF["material_failed<br/>(素材准备失败)"]
    MPF -->|"重试 / 上传素材"| MP
    MP -->|"素材就绪"| COMP["composing<br/>(合成与配内容中)"]
    COMP -->|"全部成功 + AI配好内容"| PR["publish_ready<br/>(待确认发布)"]
    COMP -->|"部分失败缺量"| CP["compose_partial<br/>(合成待处理)"]
    CP -->|"重试失败项"| COMP
    CP -->|"降量发布"| PR
    PR -->|"发布"| PUB["publishing<br/>(发布中)"]
    PUB -->|"全达成"| DONE["completed<br/>(已完成)"]
    PUB -->|"0 < 公开 < 目标"| PART["partial_completed<br/>(部分完成)"]
    PUB -->|"公开 = 0"| FAIL["failed<br/>(已失败)"]
```

关键工程约束：
1. **同平台与发起即开跑**：内部复刻（`mode='internal'`）强校验 `target_platform == source_work.platform`（禁止跨平台复刻）。`POST /work-replication` 支持 `start_immediately=true`，事务内创建即置 `status='material_preparing', operation='material'`（无需再点一次启动，历史 `pending` 记录仍兼容）。
2. **素材准备阶段**：内部复刻优先通过 `production` Service 校验原 `material_id` 文件是否存在；若已过期清理则尝试按原链接重抓，失败转 `material_failed` 等待运营「重试」或「上传素材」。外部复刻直接调 `discovery` 抓取解析。
3. **合成与自动配内容阶段**：调用 `production` Service 创建关联 `compose_batch_id`；合成全部完成后，调用 `publish` 批量准备候选内容：
   - **批量 AI 标题生成**：将本次待生成的 N 条成片合并为 1 次批量 LLM 请求生成 N 个差异化标题（模板合成模式下同步生成封面短标题，直接用图模式下不生成封面短标题）；内部同平台复刻默认直接复用原作品发布记录的标签/话题，外部复刻由 AI 补齐标签/话题；
   - **双模式封面渲染**：`cover_mode='direct'` 时直接基于每条新合成成片缩略图自动居中裁齐目标平台双比例封面；`cover_mode='template'` 时按所选模板渲染（若为业务底图模板且指定了 `background_image_asset_id` 则使用该图片库底图，否则使用新合成成片缩略图）；
   - 准备就绪后创建 `source_type='replication'` 的待发 `publication_batch`（加软预占），复刻单转入 `publish_ready`。
4. **缺量降量事务**：当部分合成项失败转入 `compose_partial` 时，运营点「按现有 N 条发布」（降量发布）将失败的 `work_replication_item` 标为 `dropped`，仅以成功成片组装 `publication_batch`，同时保留 `work_replication_task.target_count` 原值。
5. **发布态角标与终态同步**：复刻单进入 `publishing` 后，动态聚合关联 `publication_batch` 的任务状态——存在 `failed / uncertain` 时置 `has_exception=1`；当关联发布批次进入 `ended` 且无未决任务时，按 `published_count` 与 `target_count` 比较原子收敛为 `completed`、`partial_completed` 或 `failed`（人工取消为 `cancelled`）。

---

## 5. 关键接口契约（路径意图，省略 `/api/v1`）

| 域 | 接口 | 核心语义 |
| :--- | :--- | :--- |
| **作品查询与趋势** | `GET /work`、`GET /work/summary`、`GET /work/{id}`、`GET /work/{id}/metric-snapshots` | 支持 `work_status`、`tag`、`has_pinned_comment` 筛选及 `sort_by` 排序；`metric-snapshots` 返回单作品趋势折线图数据 |
| **作品轻量变更** | `POST /work/metrics/refresh`、`PUT /work/{id}/tags` | 批量/单条触发指标刷新入队；人工维护作品表现标签 |
| **Cloud ↔ Agent 指标** | `POST /cloud-agent/work-metrics/claim`、`POST /cloud-agent/work-metrics/{id}/report` | 租约领取（支持 `supported_platforms`）与结果上报 |
| **复刻任务** | `GET/POST /work-replication`、`GET/PUT /{id}`、`POST /{id}/{start,retry-material,upload-material,retry-compose,degrade-to-publish,publish,cancel}` | 一次配齐新增、分阶段异常处置与「发布」直启关联发布批次；均受 `request_key` / `expected_revision` 保护 |
