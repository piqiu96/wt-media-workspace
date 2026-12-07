---
id: CHG-20261208-002
parent: delivery/milestones/M-operations-loop.md#定时兜底与作品升级
status: IMPLEMENTING
depends_on: ["CHG-20261208-001"]
affected_repos: ["wt-media-cloud", "wt-media-agent", "wt-media-desktop", "wt-media-workspace"]
risk: H
---

# CHG-20261208-002：平台定时发布、手动兜底与作品多平台衰减升级

## Change

依据 [PRD 第六章：发布管理](../../../docs/product/modules/publishing.md)、[PRD 第七章：作品管理](../../../docs/product/modules/works.md) 及对应工程设计 [publishing.md](../../../docs/engineering/specs/publishing.md)、[works.md](../../../docs/engineering/specs/works.md)，集中完成跨 Cloud / Agent / Desktop 三端的发布增强与作品数据闭环升级（V1 覆盖百度与 B 站）。

### 范围清单

1. **平台定时发布（`scheduled`）**：
   - `publication_task` 新增 `scheduled_publish_at` 与 `scheduled`（已定时待公开）状态；
   - Agent 在百度/B 站上传填表时支持勾选平台预约发布时间并提交，受理后结算 attempt 置为 `scheduled`（不阻塞批次继续跑）；Cloud Scheduler 到点后触发原公开核验链路。
2. **半自动有头「手动发布」兜底（`auto_submit=false`）**：
   - 为 `pending / failed / awaiting_human` 任务提供「手动发布」入口；Desktop 经 Tauri 桥调 Local Agent 有头打开对应账号 BitBrowser 窗口，复用自动脚本上传并填好全部字段，停在最终发布按钮之前交由人工微调提交，完成后复用「补录结果」闭环。
3. **作品列表升级与多平台衰减采集**：
   - `work` 扩展 `work_status`（`normal / suspected_abnormal / unavailable`）、`tags_json`（`viral / high_potential / watch`）与互动摘要投影列；`work_metric` 增加 `delta_view_1h / 6h / 24h` 物化增量列与 `auto_collect_stopped`；
   - 采集调度由硬编码 `1h` 改为「首次公开立刻抓 1 次 → 0~3h 每 30m → 3~6h 每 1h → 6~24h 每 3h → 1~3d 每 6h → 3~7d 每天 1 次 → 7d 停抓（爆款 14d）」及关机次日开机单次补采；扩展百度指标采集与异常巡检；
   - `WorkPage.vue` 支持状态与标签独立筛选、按播放/点赞/24h 增量排序、多选「批量刷新指标」（移除行内单个刷新按钮）以及单作品详情 1h/6h/24h 增量趋势折线图。

## Done When

- [ ] Cloud/Agent/Desktop 跨仓 OpenAPI 契约与 `contracts.lock.json` 对齐并通过契约校验；
- [ ] `scheduled` 定时发布与 `auto_submit=false` 半自动填表通过 Cloud 单测、Agent 单元与隔离浏览器回归、Desktop Rust 测试；
- [ ] 作品多平台衰减调度、关机补采逻辑、增量物化排序、批量刷新与趋势图通过 Go/Web/Agent 全量测试与前端构建；
- [ ] 自动化与受控浏览器验证证据回写本单后推进至 `VERIFYING`，真实平台账号发稿/百度实测项明确列为待人工真机复核（严禁无人值守向真实平台发稿或合并 `main`）。
