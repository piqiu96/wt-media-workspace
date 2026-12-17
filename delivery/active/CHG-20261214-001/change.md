---
id: CHG-20261214-001
parent: none
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud", "wt-media-agent", "wt-media-desktop"]
risk: H
---

# CHG-20261214-001：发布任务 9 态状态机收口、异常反脆弱、结构化日志与 UI 瘦身治理

## Change

### 1. 目标与边界

- **交付结果**：将发布任务从 11 态收口为 **9 态**（合并 `已取消/已放弃 → 已终止` 并自动释放成片硬占用；彻底退役 `等待人工 / 去处理 / scene / resume`），修复 `结果待确认` 死胡同与 `发布失败` 无法改预约时间，补齐 `平台审核中 / 已定时待公开` 随时「重新核验」（30s 冷却）与精简「补录结果」（B 站 `aid → BV` 自动预填、百家号预览快捷跳），实现手动发布回执秒级流转，落地 10 类分类前缀错误/阻塞码、执行反脆弱（心跳 3 次容忍、关窗 3 次重试、`readInput` 降噪、解除历史 attempt 连坐）、Cloud + Agent 结构化 KV 系统日志与前端提示/7 处无用确认清理。
- **明确不改（Scope Redlines）**：
  1. **不重设计任务详情页整体布局**，也不重写现有本地系统日志查看弹窗组件（`local_task_log_open`）；仅删除底部孤立卡 5「发布日志」白卡，将日志按钮移至卡 4「发布进度」`ResourceSection #actions` 右侧；
  2. 不在「补录结果 → 已公开」保存时引入阻塞式实时抓页验真（维持格式 + B 站 `aid` 一致性 + 防重校验后直转 `published`）；
  3. 不在执行记录行内拆单行日志按钮，不引入双 Tab；
  4. 不触碰计划/作品/互动模块的非发布任务相关逻辑，不修改 `delivery/active/` 下其他进行中 CHG。
- **关联基线**：
  - 产品基线：[docs/product/modules/prd-04-publishing.md](../../../docs/product/modules/prd-04-publishing.md)（§6.1.2、§6.3.4、§6.4、§6.5.1、§6.7.2、§6.7.4~6.7.6）
  - 工程基线：[docs/engineering/specs/spec-04-publishing.md](../../../docs/engineering/specs/spec-04-publishing.md)（§2.3~2.4、§3.2、§3.4、§5.2）
  - 前端与代码规范：[interaction-feedback.md](../../../docs/standards/frontend/interaction-feedback.md)、[page-layout.md](../../../docs/standards/frontend/page-layout.md)、[code-quality.md](../../../docs/standards/coding/code-quality.md)
  - 跨仓契约索引：[config/contract-map.yaml](../../../config/contract-map.yaml)

### 2. 数据/接口字段与实现红线

- **MySQL 迁移与生成列（`wt-media-cloud`）**：
  1. 存量兼容清洗：`UPDATE publication_task SET status = 'cancelled' WHERE status = 'abandoned'`；`UPDATE publication_task SET status = 'failed', failure_code = COALESCE(NULLIF(failure_code, ''), 'account_auth_expired') WHERE status = 'awaiting_human'`；同步清洗 `publication_attempt` 中 `awaiting_human → interrupted` 并释放对应孤儿 Profile 锁；
  2. 修改 `publication_task` 生成列：
     - `occupied_output_id` 改为 `CASE WHEN status <> 'cancelled' THEN composite_output_id ELSE NULL END`（保留 `UNIQUE(platform, occupied_output_id)`，使安全终止自动释放硬占用）；
     - `executing_account_uid` 改为 `CASE WHEN status IN ('running', 'uncertain') THEN platform_account_uid ELSE NULL END`；
  3. 按需新增/复用 `last_manual_check_at DATETIME(6) NULL`（支撑 `reviewing / scheduled` 30s「重新核验」冷却）。
- **OpenAPI 与跨端契约变更（先锁契约再写代码）**：
  - `wt-media-cloud/contracts/cloud-api/v1/publication.openapi.yaml` & `contracts/business-enums/` & `contracts/cloud-error-codes/`：
    - 状态枚举收口为 9 态（移除 `abandoned / awaiting_human`）；attempt 状态收口为 3 态（移除 `awaiting_human`）；
    - 下线 `POST /publication/{id}/abandon`、`GET /publication/{id}/scene`、`POST /publication/{id}/resume`；
    - 列表/详情任务投影新增/统一：`block_code`（`pending/queued` 阻塞码）、`allowed_actions`、`disabled_reasons`、`suggested_work_url`（B 站由 `aid` 计算 `https://www.bilibili.com/video/BV...`）、`preview_url`（百家号由 `article_id` 组装原预览链接）；
    - `PUT /publication/{id}/content`：放开安全 `failed` 任务同步修改 `scheduled_publish_at` 与 `not_before`；
    - `POST /publication/{id}/cancel`：统一承接 `pending / queued / running(提交前安全停止) / failed`，原因选填，不校验免责勾选或 10 字依据，落 `cancelled` 自动释放硬占用；
    - `POST /publication/{id}/resolve`：允许任务所属运营在 `uncertain` 选 `failed`（释放窗口锁并写审计日志），允许 `reviewing / scheduled` 直接选 `failed`（去除 `scheduled` 24h 硬等），`reviewing / scheduled` 不再接收 `reviewing` 空操作；
    - `POST /publication/{id}/check`：`reviewing` 随时可调、`scheduled` 过 `scheduled_publish_at` 后随时可调，服务端实施 30s 冷却防连点；
    - `GET /publication/{id}/copy`（前端按钮「复用」）：禁止 `failed` 调用；`cancelled` 返回含原成片与原封面（账号/预约时间置空）；`published` 返回不含原成片与封面（账号/预约时间置空）。
  - `wt-media-cloud/contracts/cloud-agent-api/v1/publications.openapi.yaml` & `wt-media-agent/contracts/local-agent-api/`：
    - 移除 `scene / resume` 本地与云端协议；`report` 收到 `manual_receipt`（含 `article_id / aid`）立即流转 `reviewing / scheduled`，不再硬卡 `SceneClosed`（仅关窗释放 Profile 锁）；
    - 统一透传 10 类前缀标准码（`queue_* / agent_* / browser_* / network_* / account_* / platform_* / content_* / submit_* / check_* / conflict_*`）替代笼统的 `PUBLICATION_NOT_SUBMITTED`。
- **结构化 KV 系统日志（Cloud + Agent）**：
  - 统一输出 `ts`、`level`、`src(cloud|agent)`、`event`、`task_id`、`attempt_id`、`platform`、`uid`、`profile_id`、`stage`、`code`、`logid`、`duration_ms`、`http`、`platform_code`、`site`，覆盖 `claim.skipped`、`cloud.report`、下载/上传耗时、窗口启停、平台原始码与核验结果；严禁输出 Cookie/Token/代理密码。
- **UI 参考样板与 7 处清理清单（`wt-media-cloud/web`）**：
  - 对齐现成组件：`PublishingPage.vue`、`PublishingRecoveryDialog.vue`、`PublishingTerminationDialog.vue`、`PublishingExecutionHistory.vue`、`BatchExecutionControls.vue`、`BatchCandidateWorkspace.vue`、`BilibiliContentFields.vue`、`ResourceDetailPage.vue`、`ResourceSection.vue`；
  - 顶部 4 张统计卡更新为 `全部任务 / 执行中 / 结果待确认 / 发布失败`；`pending / queued` 状态下方展示 1 行 `block_code` 映射短字；
  - 列表保留独立「重新核验」按钮（补齐 `scheduled` 过预约时间）；补录弹窗移除 `reviewing/scheduled` 的「仍在审核」、B 站自动预填 `BV` 链接、百家号提供「打开原预览页」链接；
  - 反馈分层：单项操作报错走 Toast（4s）、表单校验留控件下方 `FormError`、顶部 `FeedbackAlert` 仅保留整页加载失败与全局环境阻断；
  - 7 处无用单选/确认清理：① 隐藏百度唯一项创作声明（静默带入）；② 常规新建隐藏 B 站只读创作声明（静默带入）；③ 终止弹窗删 2 条必勾免责 Checkbox 与 10 字依据框；④ 批次启动缺口弹窗保留缺口展示、删多余 Checkbox、按钮改「仍要发布（缺口 N 条）」；⑤ 「重试」直发无弹窗、「执行」保留极简 1 行确认；⑥ 终止/批次暂停原因改选填；⑦ 批次编辑态移除未保存候选不弹危险确认框；
  - 详情页删除卡 5 `PublishingTaskLog.vue` 独立白卡，将「查看发布日志」按钮移至卡 4「发布进度」`ResourceSection #actions` 右侧，复用现有日志弹窗。
- **避坑注意事项**：
  1. 严格保持「最终提交不可自动重试」底线，点击最终提交后超时/断网仍走 `uncertain`；
  2. 心跳连续失败容忍 3 次（~45s）再判失联；提交前失败重试关窗 3 次，未确认记 `browser_close_unconfirmed` 不伪装 `uncertain`；
  3. 执行中 `readInput` 仅拦致命变更（已终止、批次停止、账号停用/UID 变更、视频/封面删除），Cookie/代理锁仅延迟 `Claim` 不杀在途尝试；解除 `requireSafeAttemptHistory` 历史 attempt 连坐拦截；
  4. 后端动作评估器作为唯一真相源输出 `allowed_actions + disabled_reasons`，移除前端 `legacy` 状态推导分支；
  5. B 站 `aid ↔ BV` 编解码与现有 `manual_resolution.go` 算法保持双向一致，补单测覆盖边界值。

### 3. 按序执行任务（Contract → Provider → Consumer）

- [x] **Task 1 (`wt-media-workspace`)**：更新产品基线 `docs/product/modules/prd-04-publishing.md` 与工程规格 `docs/engineering/specs/spec-04-publishing.md`，落盘本 CHG 并登记 `delivery/LEDGER.md`；验证 `python3 scripts/docs/check.py` 与 `python3 scripts/verify/verify_delivery_governance.py`。
- [x] **Task 2 (`wt-media-cloud` 契约 + Go 后端 + 迁移)**：更新 `contracts/cloud-api/v1/publication.openapi.yaml`、`contracts/cloud-agent-api/v1/publications.openapi.yaml`、枚举与错误码契约；新增 MySQL 迁移 `20261214_143_publication_nine_state_cleanup.sql` 与 `20261214_144_publication_last_manual_check_at.sql`；在 `internal/modules/publish/` 收口 9 态状态机、退役 `abandon/scene/resume`、实现 `block_code` 与统一动作评估器、修复 `uncertain/reviewing/scheduled` 补录与 30s 冷却 `check`、放开 `failed` 编辑定时时间、实现 `manual_receipt` 即时流转与 B 站 `aid → BV` 生成、`readInput` 降噪与解除历史 attempt 连坐、补齐 Cloud 结构化 KV 日志；验证 `go test ./internal/... ./cmd/... && go run ./cmd/config-check && go build ./cmd/server`。
- [x] **Task 3 (`wt-media-agent`)**：更新 `contracts/local-agent-api/` 与错误码契约；在 `runner/publication*.py` 与 `platforms/` 彻底移除 `wait_for_human` / `park` / `resume` 挂起与 `scene/resume` 路由，全平台提交前遇未登录/验证码/旧草稿安全关窗落 `failed`；落地 10 类前缀标准错误码；实现心跳 3 次容忍、提交前失败 3 次重试关窗（未确认报 `browser_close_unconfirmed`）、手动发布 `observe_manual_receipt` 命中回执立刻上报 Cloud 流转（关窗再释锁）；在 `runtime/publication_logs.py` 输出结构化 KV 日志（含脱敏断言）；验证 `.venv/bin/python -m unittest discover -s tests`。
- [x] **Task 4 (`wt-media-desktop`)**：移除 `local_publication_scene` / `local_publication_resume` Tauri IPC 命令与前端桥接，同步更新 `contracts.lock.json`（保留现有 `local_task_log_open` 日志弹窗与 `local_publication_manual` 不变）；验证 `./scripts/test.sh`。
- [x] **Task 5 (`wt-media-cloud/web`)**：适配 9 态文案与统计卡（`已终止` / `发布失败`）、消费后端 `allowed_actions + disabled_reasons + block_code` 移除 `legacy` 推导；重构「复用」预填与切平台保留通用文案；补齐 `reviewing/scheduled` 独立「重新核验」按钮与精简「补录结果」（B 站 `BV` 自动预填、百家号预览链接）；将单项操作报错切为 Toast、字段校验切至 `FormError`；完成 7 处无用单选/确认清理与精简文案；删除详情页底部卡 5「发布日志」白卡并将按钮移至卡 4 `ResourceSection #actions` 右侧；验证 `npm test && npm run build`。
- [ ] **Task 6 (联调与验收)**：本地已应用最新迁移 `143` & `144` 并完成四仓全量单测/构建及独立 Diff Review（已修复审查发现的全部 P0/P1/P2 问题）；待人工实机启动 `Cloud + Agent + Desktop` 完成最终 `VERIFYING` 交互走查后关闭本 CHG。

## Done When

- [x] 数据库与 API 已收口为 9 态，`cancelled`（已终止）自动释放成片硬占用，`abandoned` 与 `awaiting_human`（含 `scene/resume` 跨端链路）已彻底下线且存量数据平滑迁移。
- [x] `发布失败` 支持编辑定时时间且无「复用」按钮；`已终止` 复用带原成片与原封面，`已发布` 复用不带原成片与封面；`结果待确认` 允许所属运营判「未发布 → 发布失败」释放锁；`平台审核中` 与过预约时间的 `已定时待公开` 均支持随时「重新核验」（30s 冷却）与精简「补录结果」（B 站自动预填 `BV` 链接）。
- [x] 手动发布抓包命中回执后立刻流转 `reviewing / scheduled`，窗口锁在关窗后释放；心跳容忍 3 次抖动、提交前关窗重试 3 次、`readInput` 降噪与解除历史 attempt 连坐均有单测覆盖。
- [x] 10 类前缀错误/阻塞码与 Cloud + Agent 结构化 KV 系统日志全链路生效（无敏感信息泄露），列表 `pending/queued` 透明展示行内阻塞短字。
- [x] 单项报错全转 Toast、字段校验留 `FormError`、7 处无用单选/确认已清理；详情页保持原有 4 卡布局且唯一日志按钮位于「发布进度」标题行右侧，复用现有日志弹窗。
- [x] `wt-media-cloud`（Go + Web）、`wt-media-agent`、`wt-media-desktop` 全量单测与构建全绿，本地迁移与独立 Diff Review 已完成并回填。

## 执行期补充与验收记录

- **执行期补充约束**：
  1. `publication_task.executing_account_uid` 延续迁移 `20261212_141` 设计，仅对 `status = 'running'` 生成非空值（已关窗的 `uncertain` 不锁死同账号其他投稿，未关窗现场仍由 `publication_attempt.active_profile_id` 与 `publication_profile_use` 严格互斥）；后续归档治理时同步修订 `docs/engineering/specs/spec-04-publishing.md#L141` 示例片段。
  2. 提交前失败重试关窗 3 次仍未确认时，为满足 Cloud `StatusFailed` 必须携带 `scene_closed = true` 的安全底线，Agent 仍报 `status = uncertain` 但以专用码 `browser_close_unconfirmed` 区分于 `submit_result_uncertain`。
  3. 错误码字典补充 `agent_stopped_pre_submit` 覆盖提交前一般性安全停止；「重新核验」30s 冷却由独立列 `last_manual_check_at`（迁移 `20261214_144`）承载，避免快速 API 核验清空 `manual_check_requested_at` 后绕过冷却。
- **实测验证结果**：
  - `wt-media-workspace`：`python3 scripts/docs/check.py` → exit 0（`docs governance ok (13 indexes)`）。
  - `wt-media-cloud`（迁移）：`go run ./cmd/migrate` → exit 0（依次成功应用 `20261214_143_publication_nine_state_cleanup` 与 `20261214_144_publication_last_manual_check_at`，共 145 项）。
  - `wt-media-cloud`（Go）：`go test ./internal/... ./cmd/...`、`go test -count=1 ./internal/modules/publish/... ./internal/infra/database/migration/...`、`go run ./cmd/config-check`、`go build ./cmd/server` → 全部 exit 0。
  - `wt-media-cloud/web`：`npm test && npm run build` → exit 0（186 test files 全部通过，含 `uiStandards.test.js`；Vite 生产构建通过）。
  - `wt-media-agent`：`.venv/bin/python -m unittest discover -s tests` → exit 0（1154 tests OK）；修复独立 Diff Review 后的回归单测 + 浏览器测试全部通过。
  - `wt-media-desktop`：`./scripts/test.sh` → exit 0（565 Rust tests + 12 control + 20 release-versions + 16 python 全绿）。
  - **独立 Diff Review**：由只读审查子代理完成四仓逐行审查，识别并修复全部 P0/P1/P2 问题（含迁移 `143` 唯一索引重排、历史 `awaiting_human → failed` 尝试处置兼容、手动回执未关窗防过早 settle 漏锁、独立 `last_manual_check_at` 冷却列、高级运营禁用态 Tooltip 展示、批次任务「复用」开放、OpenAPI 版本与契约字段清理、Cloud `logid` 与 Agent 下划线敏感词脱敏）。
