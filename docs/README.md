<!-- governance: class=index default_load=always -->

# 文档总入口

本文件是 Workspace 静态事实库的唯一导航入口。各目录仅维护所属领域的最新有效结论，一条事实只写一处，不复制正文。

## 1. 长期静态事实目录

- [产品需求](product/README.md)：产品总览与各业务模块（`modules/`）的目标、角色、核心信息项、状态流转与异常边界。
- [工程设计](engineering/README.md)：全局架构与通信规约（`architecture/`）及复杂跨端模块专题设计（`specs/`）。
- [接口契约](contracts/README.md)：跨仓契约归属地图与兼容性策略（具体 Schema 留在提供方代码仓）。
- [技术决策](decisions/README.md)：极少数长期影响全局架构或技术路线的重大取舍（ADR）。
- [通用规范](standards/README.md)：按需加载的流程与文档纪律（`workflow/`）、编码红线（`coding/`）与前端视觉/布局/交互速查卡（`frontend/`）。
- [运行与部署](devops/README.md)：端口总账、本地启停与线上部署配置入口。

## 2. 原型与体验事实

- 公共视觉组件与交互模式画廊位于 Cloud `web/example/common/`，正式复用组件位于 `web/src/shared/ui/`。
- `web/example/proto/` 仅作 0$\rightarrow$1 新模块或重度改版的孵化沙盒；**模块正式上线合入 `main` 后即退役删除对应 `proto/`**，日常演进以 `web/src/` 正式业务页面为准。

## 3. 动态交付与施工脚手架

- [交付路线图](../delivery/ROADMAP.md)：已交付概览、当前聚焦阶段与后续待办方向池。
- [当前活跃交付索引](../delivery/LEDGER.md)：查看正在执行的 CHG。
- [在途 Milestone 看板](../delivery/milestones/README.md)：仅存当前施工阶段，完结即退场。
- [待启动项](../delivery/planned/README.md)、[专项报告](../delivery/reports/README.md)与[历史归档](../delivery/completed/README.md)（历史目录默认不加载）。

细则与收口判定统一遵循 [文档与知识事实治理规范](standards/workflow/doc-governance.md)。
