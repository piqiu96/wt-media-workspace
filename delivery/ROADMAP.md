# WT Media 交付路线图（Roadmap）

本文件仅维护系统级演进概览、当前聚焦阶段与后续待办方向池，不记录历史 CHG 统计流水账。各模块当前有效业务规则见 [`docs/product/`](../docs/product/README.md)，工程架构见 [`docs/engineering/`](../docs/engineering/README.md)。

---

## 1. 已交付上线基线

- **基础底座与账号环境**：四仓协作与发布流水线、三角色会话体系、社媒账号矩阵、BitBrowser 窗口与代理管理（见 [用户与账号管理](../docs/product/modules/account.md)）。
- **内容挖掘与自动生产**：抖音链接导入与关键词策略挖掘、Cloud FFmpeg 多组成片合成（含广告画中画 v2）与自动生产调度、运营文件目录与资源库（图片库、视频库、封面模板、文件管理与异步缩略图）（见 [内容挖掘](../docs/product/modules/discovery.md)、[素材生产](../docs/product/modules/production.md)、[运营工具](../docs/product/modules/tools.md)）。
- **单条快速发布与作品基线**：百度（百家号）与 B 站无头自动发布、原稿核验与执行日志、AI 标题/简介辅助、已核实公开作品列表与 B 站六项指标（见 [发布管理](../docs/product/modules/publishing.md)、[作品管理](../docs/product/modules/works.md)）。

---

## 2. 当前聚焦阶段（PLANNED / IN_PROGRESS）

活跃交付项见 [`delivery/LEDGER.md`](LEDGER.md)，阶段看板见 [`delivery/milestones/`](milestones/README.md)（阶段签收完结后即退场）：

1. **[M-operations-loop：发布精简、作品升级、互动与复刻闭环](milestones/M-operations-loop.md)**（`IN_PROGRESS`，当前活跃 [`CHG-20261208-001`](active/CHG-20261208-001/change.md)）：按 4 个有序 CHG 切片依次闭环（① 发布批次/计划云端重构 → ② 平台定时/手动兜底与作品多平台衰减升级 → ③ 互动管理 0→1 → ④ 爆款复刻任务），V1 聚焦百度（百家号）与 B 站。

*(原 `M4`、`M7`、`M-publishing-plan`、`M-publishing-operations` 及 `CHG-130`、`CHG-132` 代码均已合入三运行仓 `origin/main` 并完成看板退场。)*

---

## 3. 后续延后项与运维待办（Backlog）

- **TODO（临时开关代码清理）：`files_private_prefixes_verified`**（待共享对象存储网关完成私有封面/缩略图前缀的匿名访问拦截验证后，直接移除 Cloud 中该临时过渡开关配置与判断代码）。
- **小红书平台发布与指标适配**（前置：`M-operations-loop` 在百度与 B 站全流程跑顺用起来后再适配）。
- **运营工具媒体工具箱扩展**（图片库/视频库压缩、裁切等专题规划）。
- **全端正式版打包、升级、诊断与跨平台稳定性回归**（基于 `releases/manifests/` 发版验证链）。
- **暂缓冻结项**（重新立项前不启动）：多平台私信聚合、独立跨平台综合数据统计看板、抖音博主主动监控。
