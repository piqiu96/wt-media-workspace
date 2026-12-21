<!-- governance: class=stable default_load=task -->

# WT Media 项目专属红线（供执行与审查按需加载）

本文件集中存放从通用 `flow-*` Skill 中剥离出的 **WT Media 四仓专属硬约束**。改代码、做走查或独立 Review 时按涉及范围核对，严禁在通用 Skill 中重复硬编码。

---

## 1. 四仓架构与分层边界

- **`wt-media-cloud`**：唯一业务事实中心（MySQL + Go API + Discovery/Compose Worker + Web/Desktop 共用 Vue）；数据库迁移必须落在 `migrations/`，Handler 层不直写裸 SQL。
- **`wt-media-agent`**：仅负责运营本机执行（BitBrowser、下载、辅助发布、指标/评论采集与互动），不越权裁定 Cloud 业务状态。
- **`wt-media-desktop`**：仅作 Tauri 2 系统壳、系统桥与 Local Agent Sidecar 管控，不复制业务规则；Vue 共享层不直接穿透调用 Tauri。
- **`wt-media-workspace`**：控制面与长期事实库，不放运行时业务代码，不成为运行仓编译或运行依赖。

## 2. 安全、并发与数据不变量（触犯即 `[BLOCKER]`）

1. **权限与本机归属**：后端 Service 与 Local Agent 各自校验 `main_user_id` 与角色归属；管理员与高级运营不代普通成员执行本机任务。
2. **外部写操作不盲目重试**：发布提交、发评论、修改 Cookie/Profile 等不可逆外部操作，超时或结果不明一律落入 `uncertain` / `RESULT_UNKNOWN`，禁止在底层自动重试导致重复投稿或重复发评。
3. **资产与凭据保护**：严禁泄露或明文落盘 Agent Token 与账号凭据；严禁误删人工上传资产或已被软预占/硬占用/已公开作品引用的成片与文件。
4. **跨端契约兼容**：Desktop 前端静态资源随安装包发布，不随 Cloud 热更新；修改共享 API 时，按工单「兼容策略」处理已发布旧客户端兼容性，严禁手改自动生成的契约类型。

## 3. 前端与可观测性底线

- **组件与标杆复用**：共用前端统一使用 TDesign Vue Next 与 `wt-media-cloud/web/src/shared/ui/` 壳组件，按 [前端规范索引](frontend/README.md) 指定的正式 `.vue` 标杆页对齐；严禁硬编码野生色值与暴力 `!important`。
- **关键异步链路可观测**：发布、复刻、指标采集、互动任务执行失败时，必须保留 `task_id`、`attempt_id`、`stage` 与原始报错原因直显，禁止静默吞错为模糊提示。
