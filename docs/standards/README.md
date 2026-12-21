<!-- governance: class=stable default_load=task -->

# 通用实践规范入口

本目录维护跨模块复用的流程、编码与前端可执行规范（仅存当前有效的 `Do / Don't` 与速查表，按当前任务所属环节按需加载，禁止全量预读）。

## 1. 协作与交付纪律（规划、写文档、收口治理时读）

- [文档与知识事实治理规范](workflow/doc-governance.md)：五类静态事实与两类施工单归属、原型“转正即退役”制、收口 10 秒字段回写判定、图表优先写作法。
- [多仓轻量研发交付工作流](workflow/delivery-workflow.md)：L0/L1/L2 入口分流闸、`change.md` / `.ai/WORK_STATE.md` 跨模型交接、主从双槽并行与发布冻结解耦。

## 2. 编码与审查红线（写代码、独立 Code Review 时读）

- [编码质量与演进红线](coding/code-quality.md)：单一事实源、中文 Why 注释纪律、反过度抽象、错误与防御边界、分级测试底线。
- [WT Media 项目专属红线](project-redlines.md)：四仓边界、权限与不重复投稿不变量、凭据与资产保护、前端复用与异步可观测底线（供通用 `flow-*` Skill 动态引用）。

## 3. 前端 UI 与交互速查卡（仅画原型、改 Vue 页面、UI 走查时读）

详见 [前端规范索引](frontend/README.md)：
- [视觉与样式规范](frontend/visual-tokens.md)（Token、五层样式复用、`shared/ui` 清单与按钮/状态色）
- [后台页面布局规范](frontend/page-layout.md)（列表骨架、表格列与内联开关、Dialog/Drawer/独立页容器选型）
- [交互行为与反馈规范](frontend/interaction-feedback.md)（标准动词、权限显隐、10s 静默刷新、异步/批量与五类反馈）
