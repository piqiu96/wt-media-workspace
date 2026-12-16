# WT Media 交付路线图（Roadmap）

本文件仅维护系统级演进概览、当前聚焦阶段与后续待办方向池，不记录历史 CHG 统计流水账。各模块当前有效业务规则见 [`docs/product/`](../docs/product/README.md)，工程架构见 [`docs/engineering/`](../docs/engineering/README.md)。

---

## 1. 已交付上线基线

- **基础底座与账号环境**：四仓协作与发布流水线、三角色会话体系、社媒账号矩阵、BitBrowser 窗口与代理管理（见 [用户与账号管理](../docs/product/modules/prd-01-account.md)）。
- **内容挖掘与自动生产**：抖音链接导入与关键词策略挖掘、Cloud FFmpeg 多组成片合成（含广告画中画 v2）与自动生产调度、运营文件目录与资源库（图片库、视频库、封面模板、文件管理与异步缩略图）（见 [内容挖掘](../docs/product/modules/prd-02-discovery.md)、[素材生产](../docs/product/modules/prd-03-production.md)、[运营工具](../docs/product/modules/prd-07-tools.md)）。
- **发布、作品、互动与复刻基础闭环**：百度（百家号）与 B 站发布计划/批次/任务（两级成片占用、平台定时发布、手动兜底、原稿核验与执行日志）、公开作品多平台衰减指标与单作品趋势、双模式爆款复刻编排，以及互动管理云端与前端工作台（评论管理、评论模板、互动任务队列，真实平台领取默认关闭，待平台执行引擎重构阶段二实测开放）（见 [发布管理](../docs/product/modules/prd-04-publishing.md)、[作品管理](../docs/product/modules/prd-05-works.md)、[互动管理](../docs/product/modules/prd-06-interaction.md)）。

---

## 2. 当前聚焦阶段（PLANNED / IN_PROGRESS）

活跃交付项见 [`delivery/LEDGER.md`](LEDGER.md)，阶段看板见 [`delivery/milestones/`](milestones/README.md)（阶段签收完结后即退场）：

1. **[M-platform-runtime：平台执行引擎统一重构（API / 浏览器双模）](milestones/M-platform-runtime.md)**（`IN_PROGRESS`）：按 [ADR-0001](../docs/decisions/0001-platform-runtime-unification.md) 与 [平台执行引擎工程设计](../docs/engineering/specs/infra-platform-runtime.md)，统一 `wt-media-agent` 浏览器驱动抽象、合并 `clients/` 与 `platforms/` 按平台自治拆分、收口 DOM 变更区、修复 B 站指标 `-412` 与百度无窗指标/创作者身份口径，随后通过真实平台探针打通 B 站与百家号评论同步及互动 API 双模闭环。

*(原 `M-operations-loop` 下属 `CHG-20261208-001～005` 已全部合入四仓 `origin/main` 并完成看板退场；其遗留的真实平台评论/互动及百家号自动预约真机验收项已转由 `M-platform-runtime` 阶段二承接。)*

---

## 3. 后续延后项与运维待办（Backlog）

- **TODO（原型清理）**：评估并清理 `wt-media-cloud/web/example/proto/publishing-design` 下已转正上线的历史孵化原型。
- **TODO（临时开关代码清理）：`files_private_prefixes_verified`**（待共享对象存储网关完成私有封面/缩略图前缀的匿名访问拦截验证后，直接移除 Cloud 中该临时过渡开关配置与判断代码）。
- **小红书平台发布、指标与互动适配**（前置：`M-platform-runtime` 统一平台架构在百度与 B 站跑通后复用 `platforms/xhs/` 模板接入）。
- **运营工具媒体工具箱扩展**（图片库/视频库压缩、裁切等专题规划）。
- **全端正式版打包、升级、诊断与跨平台稳定性回归**（基于 `releases/manifests/` 发版验证链）。
- **暂缓冻结项**（重新立项前不启动）：多平台私信聚合、独立跨平台综合数据统计看板、抖音博主主动监控。
