# WT Media 交付路线图（Roadmap）

本文件仅维护系统级演进概览、当前聚焦阶段与后续待办方向池，不记录历史 CHG 统计流水账。各模块当前有效业务规则见 [`docs/product/`](../docs/product/README.md)，工程架构见 [`docs/engineering/`](../docs/engineering/README.md)。

---

## 1. 已交付上线基线

- **基础底座与平台执行引擎**：四仓协作与发布流水线、三角色会话体系、社媒账号矩阵、BitBrowser 窗口与代理管理（含 `anonymous_pool`），以及 `wt-media-agent` 平台执行引擎 API / 浏览器双模统一架构（B 站与百家号指标、创作者身份、评论/互动双模与百家号蓝色真实话题点选）（见 [用户与账号管理](../docs/product/modules/prd-01-account.md)、[ADR-0001](../docs/decisions/0001-platform-runtime-unification.md)、[平台执行引擎工程设计](../docs/engineering/specs/infra-platform-runtime.md)）。
- **OSS 单桶存储与双端 CAS 缓存**：单桶隔离（线上 `wt-media` / 开发测试 `wt-media-test`）、图片直连公开缓存、三层文件体系同步物理删、素材封面 320px WebP 缩略图转存、全生命周期退场 GC，以及 Agent / Compose Worker 双端本地硬盘 CAS 缓存与 Desktop 一键清理（见 [ADR-0002](../docs/decisions/0002-oss-storage-and-caching.md)、[OSS 存储与多级缓存工程设计](../docs/engineering/specs/infra-oss-storage.md)、[运营工具](../docs/product/modules/prd-07-tools.md)）。
- **内容挖掘与自动生产**：抖音链接导入与关键词策略挖掘（含平台短词 AI 选词）、Cloud FFmpeg 多组成片合成（`ad_pip_ending v2`、视频库资产引用保护与高性能 1 帧静态阴影渲染）与自动生产调度（见 [内容挖掘](../docs/product/modules/prd-02-discovery.md)、[素材生产](../docs/product/modules/prd-03-production.md)）。
- **发布、作品、互动与复刻闭环**：百度（百家号）与 B 站 9 态发布任务状态机（平台风格 AI 文案生成、两级成片占用、定时发布、手动兜底、原稿核验与结构化日志）、公开作品多平台衰减指标、双模式爆款复刻编排及互动管理工作台（见 [发布管理](../docs/product/modules/prd-04-publishing.md)、[作品管理](../docs/product/modules/prd-05-works.md)、[互动管理](../docs/product/modules/prd-06-interaction.md)）。

---

## 2. 当前聚焦阶段（PLANNED / IN_PROGRESS）

活跃交付项见 [`delivery/LEDGER.md`](LEDGER.md)，阶段看板见 [`delivery/milestones/`](milestones/README.md)（阶段签收完结后即退场）：

- 当前无在途 L2 Milestone；正在推进 L1 演进 **[CHG-20261217-002](active/CHG-20261217-002/change.md)**（Phase 1 已完结：`aspect` 画幅统一、三层合成积木与多候选封面；Phase 2 进行中：内容生产体验与状态机重构、实时进度与脱敏日志、OSS 去冗余回读及生产历史原型退场）。

*(原 `M-platform-runtime` 与 `M-oss-storage` 下属全部 CHG 已合入四仓 `origin/main` 并完成看板退场。)*

---

## 3. 后续延后项与运维待办（Backlog）

- **TODO（原型清理）**：评估并清理 `wt-media-cloud/web/example/proto/publishing-design` 下其余已转正上线的历史孵化原型（内容生产原型已纳入 `CHG-20261217-002` Phase 2 退场）。
- **小红书平台发布、指标与互动适配**（基于已落地的 `platforms/xhs/` 自治包完成真机联调与全链路开放）。
- **运营工具媒体工具箱扩展**（图片库/视频库压缩、裁切等专题规划）。
- **全端正式版打包、升级、诊断与跨平台稳定性回归**（基于 `releases/manifests/` 发版验证链）。
- **暂缓冻结项**（重新立项前不启动）：多平台私信聚合、独立跨平台综合数据统计看板、抖音博主主动监控。
