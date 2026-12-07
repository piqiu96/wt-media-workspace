<!-- governance: class=index default_load=task -->

# 专题工程设计（Engineering Specs）

本目录仅维护**复杂跨端业务模块或核心技术子系统的当前有效工程设计**（数据库模型、并发调度、状态机与异常恢复）。常规单仓 CRUD 模块无需在此创建文档；排期计划与执行过程归 `delivery/`，不进入本目录。

本文件为唯一索引，目录下每个 `*.md` 均须在下方登记：

- [发布管理与运营工具工程设计](publishing-management.md)：六表与三端职责、正式创建、浏览器发布、计划推进、AI 生成与文件引用保护。
- [社媒账号：数据、接口与本机执行](social-accounts.md)：矩阵维护、人工登录识别、Cookie 明细、写前保护与单表 JSON 接入批次；共享窗口与代理执行边界见 [窗口和代理执行](../architecture/system-architecture.md#窗口和代理执行)。
- [Cloud 内容生产工程设计](内容生产设计.md)：Cloud Scheduler / Worker / FFmpeg、对象存储与恢复，以及多组任务、统一批次、表／接口收敛与并发边界。

前端双模运行架构见 [Web 与 Desktop 共源双模前端架构](../architecture/frontend-dual-runtime.md)，视觉 Token 与页面交互见 [前端规范](../../standards/frontend/README.md)。
