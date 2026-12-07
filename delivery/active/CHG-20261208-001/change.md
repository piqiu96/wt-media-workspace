---
id: CHG-20261208-001
parent: delivery/milestones/M-operations-loop.md#发布重构
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
---

# CHG-20261208-001：发布批次与计划精简重构（软预占、零套娃配置与渐进计划）

## Change

依据最新定稿的 [PRD 第六章：发布管理](../../../docs/product/modules/publishing.md) 与 [发布管理工程设计](../../../docs/engineering/specs/publishing.md)，对 `wt-media-cloud`（Go 后端 + MySQL Migration + OpenAPI 契约 + 共用 Vue）的发布批次与发布计划完成精简重构，不改变 Agent/Desktop 协议。

### 范围清单

1. **两级成片占用（软预占 + 硬占用）**：
   - 新增前向迁移建立 `publication_batch_reservation` 软预占表及 `UNIQUE(platform, composite_output_id)` 索引；
   - 未启动批次保存/编辑事务内同步增删软预占行，删除未启动批次立刻释放；`GET /api/v1/publication/output` 左连软预占与硬占用返回 `occupancy_status`（`none / soft_reserved / hard_occupied`）及预占批次摘要；
   - 批次点击「发布」（`POST /publication-batch/{id}/start`）在单事务内删自身软预占、建 `publication_task` 升级硬占用；删成片做常规引用查询校验是否存在软/硬占用或作品引用（不额外铺悲观锁）。
2. **发布计划渐进配置与团队协作**：
   - 移除 `plan_configuration_frozen` 全计划冻结、10% 失败率自动跨批推进状态机与前端 `planPreparation.js` 中「同平台批次必须连续排列」校验；
   - 未启动批次随时可编辑/增删/调序，允许进行中计划新增批次挂入 `plan_id` 实现「追加补量批次」；
   - 复用 `publication_batch.operator_id` 支持团队计划按批次指派负责人（普通运营默认本人，高级运营可在 `PlanWorkbench.vue` 指派团队成员），严守本人执行权限红线；
   - 列表待执行行操作提供「去执行」，保留顶部 4 卡、全宽只读抽屉、`PlanRecord` 审计与返回保滚动。
3. **发布批次交互瘦身（零套娃主表直显）**：
   - 第 1 步资源配对：保留盘点、类目优先级拖拽、`reconcileAllocation`（重配保已编内容）、在线视频预览、局部筛选与双状态分离；将「系统推荐」正名为目标区旁轻量「按库存均摊」小入口（计划批次隐藏），保留唯一主按钮「自动配对」；
   - 第 2 步内容配置：平台默认值静默带入；拆掉旧 `BatchSelectedPreparation.vue` 弹窗内二次预览套娃，改为表格顶部 3 个独立轻量按钮（批量 AI 生成文案 / 批量配封面 / 批量配置定时），复用现有 SSE 接口将结果直接流式回显在主表行内（默认仅补空白），运营在主表审阅、单行微调（人工改完默认已确认）并点「一键全部确认」；
   - 前端平台筛选下拉消费 `platform-rules`，隐藏未开放的小红书；全页按钮词典严格对齐 [interaction-feedback.md](../../../docs/standards/frontend/interaction-feedback.md)（如批次启动用「发布」、新增页用「保存 / 保存并发布」）。

## Done When

- [ ] `publication_batch_reservation` 迁移、两级占用与删成片引用校验通过 Go 单测及隔离 MySQL 回归；
- [ ] 发布计划渐进配置、跨平台穿插排期、计划内追加补批、团队按批指派负责人通过后端单测与权限校验；
- [ ] 共用 Vue 批次/计划重构完成（含按库存均摊、零套娃顶部 3 按钮主表直显、一键全部确认、隐藏小红书与标准按钮词典）；
- [ ] Cloud `go test ./...`、契约校验、Web 全量单测（`npm test`）与 `npm run build` 全部通过；
- [ ] 本地无头浏览器对批次/计划关键路径走查通过，验收证据写入本单，状态推进至 `VERIFYING` 待人工 Review（不合并 `main`）。
