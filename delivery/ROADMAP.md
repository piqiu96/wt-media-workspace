# WT Media 交付路线图（Roadmap）

本文件仅维护系统级演进概览、当前聚焦阶段与后续待办方向池，不记录历史 CHG 统计流水账。各模块当前有效业务规则见 [`docs/product/`](../docs/product/README.md)，工程架构见 [`docs/engineering/`](../docs/engineering/README.md)。

---

## 1. 已交付上线基线

- **基础底座与平台执行引擎**：四仓协作与发布流水线、三角色会话体系、社媒账号矩阵、BitBrowser 窗口与代理管理（含 `anonymous_pool`），以及 `wt-media-agent` 平台执行引擎 API / 浏览器双模统一架构（B 站与百家号指标、创作者身份、评论/互动双模与百家号蓝色真实话题点选）（见 [用户与账号管理](../docs/product/modules/prd-01-account.md)、[ADR-0001](../docs/decisions/0001-platform-runtime-unification.md)、[平台执行引擎工程设计](../docs/engineering/specs/infra-platform-runtime.md)）。
- **OSS 单桶存储与双端 CAS 缓存**：单桶隔离（线上 `wt-media` / 开发测试 `wt-media-test`）、6 类正式写入内容寻址路径（`<id>_<sha256>.<ext>`）与极简 3 步上传（0 写前 `HEAD` / 0 写后 `GET` / 单次 `Stat`）、图片直连公开缓存、三层文件体系同步物理删、素材封面 320px WebP 缩略图转存、全生命周期退场 GC（含无引用发布封面 7 天短周期物理清理），以及 Agent / Compose Worker 双端本地硬盘 CAS 缓存与 Desktop 一键清理（见 [ADR-0002](../docs/decisions/0002-oss-storage-and-caching.md)、[OSS 存储与多级缓存工程设计](../docs/engineering/specs/infra-oss-storage.md)、[运营工具](../docs/product/modules/prd-07-tools.md)）。
- **内容挖掘与自动生产**：抖音链接导入与关键词策略挖掘（含平台短词 AI 选词与源头视频真实画幅提取）、全系统 `aspect`（`landscape / portrait / square`）横竖屏全链路分流、Cloud FFmpeg 三层合成积木（`ad_pip_ending v2`、视频库资产引用保护与 1 帧静态阴影渲染）、成片多候选封面（原素材封面 + 3 张正片自动截帧）、FFmpeg 与分片上传实时进度、统一 `ResourceLogViewer` 脱敏独立日志窗口，以及自动生产调度（见 [内容挖掘](../docs/product/modules/prd-02-discovery.md)、[素材生产](../docs/product/modules/prd-03-production.md)）。
- **发布、作品、互动与复刻闭环**：百度（百家号）与 B 站 9 态发布任务状态机（平台风格 AI 文案生成、发布封面参数化裁切提交期后端物化、批次单批 50 上限、Web `localStorage` 与 Desktop SQLite 双端续编草稿、两级成片占用、定时发布、手动兜底、原稿核验与结构化日志）、公开作品多平台衰减指标、双模式爆款复刻编排及互动管理工作台（见 [发布管理](../docs/product/modules/prd-04-publishing.md)、[作品管理](../docs/product/modules/prd-05-works.md)、[互动管理](../docs/product/modules/prd-06-interaction.md)）。

---

## 2. 当前聚焦阶段（PLANNED / IN_PROGRESS）

活跃交付项见 [`delivery/LEDGER.md`](LEDGER.md)，阶段看板见 [`delivery/milestones/`](milestones/README.md)（阶段签收完结后即退场）：

- **进行中（L2 Milestone）**：[`M-works-interaction-v1`](milestones/M-works-interaction-v1.md)（作品管理 + 互动任务第 1 批：旧原型清退 + 全 R1 并发执行内核重写 + 评论/模板组/账号弹窗/作品稀疏 3 档全链路升级，含 `CHG-20261223-001 ~ 007`，其中 `002~007` 统一发版）。

*(原 `M-platform-runtime`、`M-oss-storage` 及内容生产全链路重构 / 发布封面参数化裁切相关 CHG 已全部完成收口与脚手架退场。)*

---

## 3. 后续延后项与运维待办（Backlog）

- **TODO（发布链路接入统一执行引擎）**：`M-works-interaction-v1` 已让互动、评论同步、作品指标统一走 Agent `platforms/core` 的 `ExecutionEngine`；发布链路（B 站 `publisher.py` 按参数选直连 / 页面发布、百度页面发布）暂未接入，下一批迁移为「runner 只调度 + 引擎选模式 + 平台原子动作」，代码中已留 `TODO(execution-engine)` 标记。
- **TODO（原型清理）**：评估并清理 `wt-media-cloud/web/example/proto/publishing-design` 下其余已转正上线的历史孵化原型（内容生产原型已退场）。
- **小红书平台发布、指标与互动适配**（基于已落地的 `platforms/xhs/` 自治包完成真机联调与全链路开放）。
- **运营工具媒体工具箱扩展**（图片库/视频库压缩、裁切等专题规划）。
- **全端正式版打包、升级、诊断与跨平台稳定性回归**（基于 `releases/manifests/` 发版验证链）。
- **暂缓冻结项**（重新立项前不启动）：多平台私信聚合、独立跨平台综合数据统计看板、抖音博主主动监控。
