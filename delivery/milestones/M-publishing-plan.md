# M-publishing-plan：发布计划推进与结束

- **状态**：`VERIFYING`（技术交付与双端走查修复已合入 `main`，待最终整体签收后退场）

## 1. 关联基线

- **产品规则**：[发布管理 §6.2 发布计划](../../docs/product/modules/publishing.md#62-发布计划管理)
- **技术设计**：[发布管理与运营工具工程设计](../../docs/engineering/specs/publishing-management.md)
- **前置阶段**：[M7 多任务批次真实发布](M7-batch-publishing.md)
- **视觉/原型基线**：Cloud `web/example/proto/publishing-design`（`PlanPage.vue` 与 `plan/`）及 [前端规范](../../docs/standards/frontend/README.md)

## 2. 本阶段完工条件与切片状态

- **核心闭环**：平台×类目目标矩阵与拆批（骨架零占用） $\rightarrow$ 全部待执行批次配置完成后首次启动并冻结配置 $\rightarrow$ 按顺序及 10% 失败率阈值自动/人工确认推进（未决任务阻断） $\rightarrow$ 全批处理完核实公开缺口，达成或填写未达成原因结束。
- **已完成切片**：`CHG-20261124-109`（计划目标拆批、冻结推进与缺口结算）及 `CHG-20261125-110/111`、`CHG-20261126-128` 走查对齐。
