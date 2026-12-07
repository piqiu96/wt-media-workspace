# M7：多任务批次真实发布

- **状态**：`VERIFYING`（技术交付与原型一致性修复已合入 `main`，待用户最终整体签收后退场）

## 1. 关联基线

- **产品规则**：[发布管理 §6.3 批次管理](../../docs/product/modules/publishing.md#63-发布批次管理)
- **技术设计**：[发布管理与运营工具工程设计](../../docs/engineering/specs/publishing-management.md)
- **视觉/原型基线**：Cloud `web/example/proto/publishing-design`（`BatchManager.vue`、`BatchWorkbench.vue`、`BatchContentWorkspace.vue`、`BatchDetailContent.vue`）及 [前端规范](../../docs/standards/frontend/README.md)

## 2. 本阶段完工条件与切片状态

- **核心闭环**：保存草稿零正式任务/零资源占用 $\rightarrow$ 首次启动原子创建确认任务与授权 $\rightarrow$ 本人 Agent 按组执行与跨批 Profile 互斥 $\rightarrow$ 组间异常策略与上限控制 $\rightarrow$ 真实公开核实与成功率统计。
- **已完成切片**：`CHG-20261124-107`（批次准备与保存）、`CHG-20261124-108`（原子启动与组间调度）、`CHG-20261125-110~113` & `CHG-20261126-128`（双端一致性走查与异常修复）。
