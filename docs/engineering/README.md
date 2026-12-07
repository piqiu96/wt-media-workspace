<!-- governance: class=stable default_load=task -->

# 工程文档入口

本目录维护当前有效的全局架构与复杂模块工程设计，只回答 **How & Where（系统如何分层协作、复杂技术状态机如何实现）**，不存放排期路线图、临时计划或开发过程记录。

## 目录结构

- **全局架构（`architecture/`）**：跨四仓长期不变的拓扑、职责边界与通信底座
  - [全局运行架构与跨端通信规约](architecture/system-architecture.md)：四仓职责红线、三类通信模型、存储分工、会话/Agent Token 安全与并发恢复。
  - [Web 与 Desktop 共源双模前端架构](architecture/frontend-dual-runtime.md)：`wt-media-cloud/web` 单一 Vue 源码双应用装配、Runtime 桥接与构建契约。
- **专题工程设计（[specs/](specs/README.md)）**：仅针对涉及跨端状态协同、复杂并发调度或特殊存储机制的模块按需建立（常规单仓 CRUD 不建 Spec）。

## 写作与维护铁律

1. **结论先行，原位更新**：直接写当前生效的设计结论，新变更原位融入对应小节并删除被替代的旧描述，严禁在文末追加 `（CHGxxx 补充）` 补丁或保留过渡期迁移步骤。
2. **三写三禁写**：全局架构只写四仓边界、跨端通信与安全底座；严禁复制单仓内部目录树（归各运行仓 `AGENT-INDEX.md`）、严禁写 AI/Skills 研发流程（归 [通用规范](../standards/README.md)）、严禁复述 PRD 业务规则或代码级接口全集。
