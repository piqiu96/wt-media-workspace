<!-- governance: class=index default_load=task -->

# 专题工程设计（Engineering Specs）

本目录仅维护**复杂跨端业务模块或核心技术子系统的当前有效工程设计**（数据库模型、并发调度、状态机与异常恢复）。常规单仓 CRUD 模块无需在此创建文档；排期计划与执行过程归 `delivery/`，不进入本目录。

本文件为唯一索引，目录下每个 `*.md` 均须在下方登记：

- [发布管理工程设计](spec-04-publishing.md)：发布计划/批次/任务数据模型、软硬两级成片占用、平台定时发布、Playwright 浏览器执行与安全停止、手动兜底、AI 文案与百度/B站规则。
- [作品管理工程设计](spec-05-works.md)：唯一公开作品表、Local Agent 指标租约与前快后慢衰减调度、增量快照与巡检、跨模块复刻任务编排状态机。
- [互动管理工程设计](spec-06-interaction.md)：评论同步归档、异步互动任务队列、与发布任务共用本机 Profile 互斥锁及作品置顶投影回写。
- [平台执行引擎工程设计](infra-platform-runtime.md)：API / 浏览器双模四级模式、无头/有头触发红线、浏览器驱动抽象、风控与代理路由、DOM 集中管理区及按平台自治包架构。
- [社媒账号：数据、接口与本机执行](spec-01-social-accounts.md)：矩阵维护、人工登录识别、Cookie 明细、写前保护与单表 JSON 接入批次；共享窗口与代理执行边界见 [窗口和代理执行](../architecture/arch-system.md#窗口和代理执行)。
- [Cloud 内容生产工程设计](spec-03-production.md)：Cloud Scheduler / Worker / FFmpeg、Schema 驱动模板与资产引用、短事务文件删除围栏、对象存储与并发恢复边界。
- [OSS 存储与多级缓存工程设计](infra-oss-storage.md)：单一 `wt-media` 桶路径规范、图片公开直连与 3 天强缓存、第三方素材缩略图与全生命周期退场 GC、Agent/Worker 双端本地硬盘 CAS 缓存。

前端双模运行架构见 [Web 与 Desktop 共源双模前端架构](../architecture/arch-frontend-dual-runtime.md)，视觉 Token 与页面交互见 [前端规范](../../standards/frontend/README.md)。
