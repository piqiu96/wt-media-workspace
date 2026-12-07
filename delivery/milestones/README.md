<!-- governance: class=index default_load=task -->

# 在途 Milestone 看板索引

本目录**仅保留当前正在施工或待最终签收的阶段 Milestone**。Milestone 作为连接静态事实文档与单次 `CHG` 工单的薄路由看板，一旦下属 CHG 全部合入且稳定结论已回写 `docs/`，**立即退场移除**，不再保留已完成阶段的历史账本。

## 当前在途阶段

| Milestone | 状态 | 当前关联活跃 CHG | 目标摘要 |
| :--- | :--- | :--- | :--- |
| [M4 内容生产收尾（运营文件与资源库）](M4-content-production.md) | `VERIFYING` | [CHG-20261129-132](../active/CHG-20261129-132/change.md) | 统一文件目录、资源入库复用、缩略图刷新与原图引用结算回收 |
| [M7 多任务批次真实发布](M7-batch-publishing.md) | `VERIFYING` | 无（待整体签收退场） | 多账号批次准备、原子启动建单、组间异常控制与可信公开结果 |
| [M-publishing-plan 发布计划推进与结束](M-publishing-plan.md) | `VERIFYING` | 无（待整体签收退场） | 平台×类目目标拆批、启动冻结、10% 阈值推进与缺口核实结束 |
| [M-publishing-operations 多平台发布扩展](M-publishing-operations.md) | `IN_PROGRESS` | [CHG-20261126-130](../active/CHG-20261126-130/change.md) | 广告画中画成片衔接、B 站单条/批次/计划发布与原稿核验闭环 |

## Milestone 维护与退场铁律

1. **薄索引结构**：每个 Milestone 仅声明「关联基线链接（产品 / 技术 Spec / 契约 / 视觉参考）」与「本阶段目标及 CHG 切片状态」，不复制 PRD 业务正文。
2. **完结即退场**：本阶段签收完成后，通过 `flow-govern` 核对长期事实已归位至 `docs/product/` 与 `docs/engineering/`、孵化期 `proto/` 已退役，随后删除本阶段 `M-*.md` 并刷新 [`ROADMAP.md`](../ROADMAP.md)。
