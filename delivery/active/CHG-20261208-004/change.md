---
id: CHG-20261208-004
parent: delivery/milestones/M-operations-loop.md#爆款复刻
status: IMPLEMENTING
depends_on: ["CHG-20261208-001", "CHG-20261208-002"]
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
---

# CHG-20261208-004：爆款复刻任务（双模式一次配齐与跨模块编排）

## Change

依据 [PRD 第七章 §7.3 复刻任务](../../../docs/product/modules/works.md#73-复刻任务作品管理--复刻任务) 与 [作品管理工程设计 §4](../../../docs/engineering/specs/works.md#4-复刻任务跨模块编排状态机)，在 `wt-media-cloud` 建设 `作品管理 / 复刻任务`（后端扩展 `internal/modules/work/` 跨模块编排 + 共用 Vue 正式页面）。

### 范围清单

1. **数据库与编排状态机**：
   - 新建 `work_replication_task`（主控单）与 `work_replication_item`（明细行，映射账号 ↔ 合成任务 ↔ 成片 ↔ 发布任务）；
   - 实现阶段前缀对称状态机：`pending → material_preparing / material_failed → composing / compose_partial → publish_ready → publishing → completed / partial_completed / failed / cancelled`；
   - 跨模块严格通过 `discovery / production / publish` Service 编排：内部爆款优先复用原素材（过期重抓/支持补传）、外部链接抓取入素材 → 批量合成去重 → 自动调用 AI 微调文案与封面渲染并组装带「软预占」的关联发布批次 → 停在 `publish_ready`；
   - 实现缺量单独重试失败明细行、「降量发布」（剔除失败行保留原目标数）及关联发布批次终态聚合（`completed / partial_completed / failed` + 进行中 `has_exception` 角标）。
2. **共用 Vue 正式页面**：
   - `作品管理 / 作品列表` 与详情接入「发起复刻」（自动带出原爆款素材/类目/标题与封面风格，同平台自动排除原发布账号）；
   - 新增 `作品管理 / 复刻任务` 列表与详情页：支持「新增」外部链接复刻、穿透计数（`目标 / 合成 / 公开`）、详情内直接预览成片/AI 标题/封面缩略图并一键「发布」或点「编辑」跳关联发布批次，发布中点「去处理」跳关联发布批次/任务（返回保留位置）。

## Done When

- [ ] `work_replication_task / item` 迁移、双模式创建、状态机推进、缺量重试/降量发布及终态收敛通过 Go 单测及隔离 MySQL 跨模块集成测试；
- [ ] 共用 Vue `复刻任务` 列表/详情与作品入口完成，按钮词典严格对齐前端规范；
- [ ] Cloud `go test ./...`、Web 全量单测（`npm test`）、`npm run build` 及本地无头浏览器走查全部通过；
- [ ] 验证证据回写本单后推进至 `VERIFYING` 待人工 Review（不合并 `main`）。
