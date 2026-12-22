---
id: CHG-20261223-007
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: ["CHG-20261223-002"]
affected_repos: ["wt-media-cloud"]
risk: M
---

# CHG-20261223-007：共用前端全页闭环（阶段 1 Mock 视觉门禁 → 阶段 2 切真接口）

## Change
### 1. 目标与硬边界
- **交付结果**：按「先 Mock 验收视觉 → 过联调门禁后切真接口并删净 Mock」两阶段交付全部前端改造：统一账号弹窗三处复用、互动任务双 Tab + 一屏流、评论管理与作品列表纯单平台 Tab/批量置顶/模板组/作品 3 快捷卡与同步开关（解决 **P1-16/17**）。
- **文件白名单**：`wt-media-cloud/web/src/modules/interaction/`、`wt-media-cloud/web/src/modules/work/`（不含 `replication*`）、`wt-media-cloud/web/src/modules/accounts/`、`wt-media-cloud/web/src/modules/publication/pages/PublishingPage.vue`（仅统一账号弹窗回调对齐）、`wt-media-cloud/web/src/shared/api/`、`wt-media-cloud/web/src/__mock__/interaction/`（仅阶段 1 临时存在，阶段 2 必删净）、`wt-media-cloud/web/vite.config*.js`（生产排除 `__mock__`）。
- **明确不改**：**严禁修改** `web/src/modules/work/replication.js`、`web/src/shared/ui/BusinessStatus.vue`、`internal/modules/publish/repository/recovery.go`（这三处仍使用 `awaiting_human`，绝不可误删）；严禁手改 `web/src/generated/`。
- **兼容策略**：`无兼容`
- **DELETE LIST（阶段 2 完成时 `grep` 归零）**：`web/src/__mock__/interaction/`（CI 校验：目录存在即失败）、`web/src/modules/interaction/InteractionFlowDrawer.vue`、`web/src/modules/interaction/InteractionScene.js`；`awaiting_human` 仅限 `web/src/modules/interaction/` 内归零；模板启停二次确认弹窗。
- **关联基线**：`docs/standards/frontend/README.md`、`docs/product/modules/{prd-06-interaction,prd-05-works,prd-01-account}.md`

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：对齐 CHG-002 锁定的 OpenAPI v2 全部字段与状态（主单 8 态、明细 7 态、置顶副行原因、`task_kind`、模板组 `lines[]`、作品 `sync_enabled`、账号批量打标与受限、旧版 Agent 升级提示）。
- **UI 参考标杆**：列表页对齐 `src/modules/publication/pages/PublishingPage.vue`；短弹窗对齐 `src/modules/publication/components/PublishingRecoveryDialog.vue`；壳组件与 Token 对齐 `web/example/common/` 活画廊。
- **实现骨架**：Mock 隔离——仅在 `import.meta.env.DEV && import.meta.env.VITE_MOCK_INTERACTION === '1'` 时动态加载 `web/src/__mock__/interaction/`（数据由 CHG-002 OpenAPI 生成），生产构建树摇/排除。

## Done When
### 3. 按序执行任务（阶段 1 可与 CHG-003~006 并行；阶段 2 须等待联调门禁全绿）
- [ ] **阶段 1（Mock 视觉门禁）** Task 1 (`wt-media-cloud/web`)：搭建 `web/src/__mock__/interaction/` 临时 Mock，完成 5 块正式页面改造：① `AccountSummaryDialog.vue` 增影响面/检查并同步/封停禁重登+一键标受限，三处复用（作品需处理卡 + 互动异常分布 + `PublishingPage.vue`）；② `InteractionTaskPage.vue` 拆 `任务列表|单条操作` 双 Tab + 3 待办卡 + 详情双行进度/`按作品查看|异常明细` 双 Tab + 作品日志弹窗；③ `InteractionTaskEditor.vue` 改一屏流（删 `InteractionFlowDrawer.vue`）；④ `CommentsPage.vue` & `CommentTemplatesPage.vue` 改纯单平台 Tab 跨页记忆、批量置顶 3 筛选、模板组多行粘贴+AI 扩写+去启停确认；⑤ `WorkPage.vue` & `WorkCommentPreviewDialog.vue` 改纯单平台 Tab、3 快捷卡、默认近 7 天/50 条分页、`停止/恢复同步`、评论速览原地置顶、详情去 `1h` 改 `6h/24h/7d`、`AccountsPage.vue` 增批量打标。
- [ ] **阶段 1（人工视觉签收）** Task 2 (`wt-media-cloud/web`)：启动 `VITE_MOCK_INTERACTION=1 npm run dev`，截全屏实图（重点：互动一屏流、互动详情双 Tab、作品列表新版、统一账号弹窗）交用户走查确认视觉无异议。
- [ ] **阶段 2（切真接口 + 删 Mock · 前置：`CHG-20261223-005` + `CHG-20261223-006` 合并且 `M-works-interaction-v1.md#2-联调冒烟门禁` 11 项全绿）** Task 3 (`wt-media-cloud/web`)：切回真实 Cloud API，彻底删除 `web/src/__mock__/interaction/` 及 `DELETE LIST` 全部文件与关键词；跑 `cd web && npm run build:cloud && npm run build:desktop && npm test`，校验 `test ! -e web/src/__mock__/interaction` 与 `grep -rn "awaiting_human" web/src/modules/interaction/` 归零。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（阶段 1 截图路径 + 阶段 2 构建/单测/删除归零退出码）
- **doc-delta**：无
