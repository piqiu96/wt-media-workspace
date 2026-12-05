<!-- governance: class=index default_load=task -->

# Engineering Specs

Long-lived engineering specs belong here only when they describe current system design.

Do not place implementation plans, progress notes, session handoffs, or temporary code-delivery records in this directory. A CHG's formal record is `delivery/active/<change-id>/change.md`; use optional `.ai/WORK_STATE.md` for temporary execution state and add `evidence/` only when needed.

This file is the index. Every other `*.md` in this directory must be listed below; keep the list complete when a spec is added or removed.

## Governance and delivery designs

- [WT Media 多仓研发交付与发布治理方案 V1](wt-engineering-delivery-governance.md)：Quick Task、跨仓 CHG、Worktree、Codex App/CLI、批量调度、Merge-CHG、Release 的目标架构与验收边界。文中未实现的命令和能力均标记为目标设计。
- [WT Media 四仓治理清障与演进路线图 V1](repository-governance-roadmap.md)：先清障、再恢复基础运转、随后系统审计和工程化/LOOP 演进的优先级，Workspace + Cloud 优先、Agent + Desktop 后续同步。

## Current capability designs

- [发布管理与运营工具工程设计](publishing-management.md)：六表与三端职责、正式创建、浏览器发布、计划推进、生成与文件引用保护；三项产品范围选择集中标记待裁定，不代表能力已经实现。

- [社媒账号：数据、接口与本机执行](social-accounts.md)：矩阵维护、人工登录识别、CK 明细、写前保护与单表 JSON 接入批次；ADR-0030。

- 窗口与代理的事实归属、本机执行及恢复见 [ADR-0027](../../decisions/0027-operating-resource-data-and-local-execution.md#decision)，角色、同步与批量操作见 PRD 第三章 [§3.4](../../product/prd/详细文档/第三章_用户与账号管理.md#34-browser-profile-管理) 与 [§3.5](../../product/prd/详细文档/第三章_用户与账号管理.md#35-代理管理)。
- [M4-M5 Cloud 内容生产工程设计](内容生产设计.md)：Cloud Scheduler / Worker / FFmpeg、对象存储与恢复，以及多组任务、统一批次、表／接口收敛和 MySQL 并发替换边界；区分现有实现与待实施目标（ADR-0017、ADR-0031）。
- [Web / Desktop 前端架构与视觉体系基线](../../standards/frontend/前端架构与视觉规范.md)：一套 Vue 源码两种运行模式、仓库与目录职责、开发与构建命令、多仓库版本锁定，以及 Design Token、组件库边界、页面模板与 UI Review 清单。

## 历史规格

- [2026-09-24 内容生产规格](2026-09-24-m4-m5-cloud-content-production.md)保留当时的验证矩阵和迁移约定。当前模型、进程与传输职责见[内容生产工程设计](内容生产设计.md)。
- [2026-10-29 运营资源规格](2026-10-29-operating-resources.md)保留当时的窗口与代理操作说明。当前资源归属见 [ADR-0027](../../decisions/0027-operating-resource-data-and-local-execution.md#decision)。
