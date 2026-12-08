---
id: CHG-20261208-002
parent: delivery/milestones/M-operations-loop.md#定时兜底与作品升级
status: VERIFYING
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
   - B 站支持自动上传、预约填表和提交，受理后结算 attempt 置为 `scheduled`（不阻塞批次继续跑）；Cloud Scheduler 到点后触发原公开核验链路。百家号支持预约填表和交由本人提交，自动提交移至 [CHG-20261208-005](../CHG-20261208-005/change.md)。
2. **半自动有头「手动发布」兜底（`auto_submit=false`）**：
   - 为 `pending / failed / awaiting_human` 任务提供「手动发布」入口；Desktop 经 Tauri 桥调 Local Agent 有头打开对应账号 BitBrowser 窗口，复用自动脚本上传并填好全部字段，停在最终发布按钮之前交由人工微调提交，完成后复用「补录结果」闭环。
3. **作品列表升级与多平台衰减采集**：
   - `work` 扩展 `work_status`（`normal / suspected_abnormal / unavailable`）、`tags_json`（`viral / high_potential / watch`）与互动摘要投影列；`work_metric` 增加 `delta_view_1h / 6h / 24h` 物化增量列与 `auto_collect_stopped`；
   - 采集调度由硬编码 `1h` 改为「首次公开立刻抓 1 次 → 0~3h 每 30m → 3~6h 每 1h → 6~24h 每 3h → 1~3d 每 6h → 3~7d 每天 1 次 → 7d 停抓（爆款 14d）」及关机次日开机单次补采；扩展百度指标采集与异常巡检；
   - `WorkPage.vue` 支持状态与标签独立筛选、按播放/点赞/24h 增量排序、多选「批量刷新指标」（移除行内单个刷新按钮）以及单作品详情 1h/6h/24h 增量趋势折线图。

## Done When

- [x] Cloud/Agent/Desktop 跨仓 OpenAPI 契约与 `contracts.lock.json` 对齐并通过契约校验；
- [x] B 站自动预约、Cloud 到点核验和百度/B 站 `auto_submit=false` 半自动填表通过 Cloud 单测、Agent 单元与隔离浏览器回归、Desktop Rust 测试；
- [x] 作品多平台衰减调度、关机补采逻辑、增量物化排序、批量刷新与趋势图通过 Go/Web/Agent 全量测试与前端构建；
- [x] 自动化与受控浏览器验证证据已回写，真实平台验收列为待人工真机复核。


## 执行期补充与剩余项

- **百家号自动预约移至 [CHG-20261208-005](../CHG-20261208-005/change.md)。** 百家号匿名访问会跳转登录页，现有资料无法确认视频预约 POST 的模式、时间字段和编码。Agent 在最终按钮点击前拒绝自动提交，运营仍可使用半自动预约填表。互动管理和复刻继续按原依赖推进。
- **自动化已过，待人工真机复核。** 使用获授权的真实账号确认 B 站定时受理、预约后公开核验、两端手动交接与关窗补录，以及百家号创作者后台指标字段映射。工单范围内走查了隔离页面和模拟响应。百家号指标的播放、点赞、收藏与评论映射仍需对照一份实际后台样本。
- 独立审查发现的手动交接和未知开窗应答丢失、旧 Agent 领取预约核验及网络故障误标作品状态，均已补回归。预约兼容性以 Agent 明示能力为准。旧 Agent 仍能领取即时任务与普通公开核验。

## 已执行验证

2026 年 12 月 8 日，`feat/operations-loop`。

| 范围 | 证据 |
| --- | --- |
| Cloud | `go test ./...` 通过 78 个包，`go build ./...` 退出 0。回环 MySQL 使用一次性 Schema，发布仓库 173 项、作品仓库 5 项顶层测试通过，含 133 条迁移新库重放、百家号稿件回填、租约、旧 Agent 能力及手动应答丢失场景。 |
| 契约 | 24 项发布与作品契约测试通过，Cloud–Agent 三份 OpenAPI 与 Local Agent OpenAPI 通过 schema 校验，三份消费版本锁对齐 `2026.12.08.2`。 |
| Web | `npm test -- --maxWorkers=4` 通过 175 个文件、1,324 项测试，`npm run build` 退出 0。正式作品页、批次向导和计划编辑器的本地受控浏览器走查通过。 |
| Agent | `bash scripts/test.sh` 通过 1,061 项。`PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser -v` 通过 93 项。首轮浏览器回归出现一次 service worker 清理导航竞争，单项及最终全量复跑通过。 |
| Desktop | `bash scripts/test.sh` 退出 0，Rust 562 项通过、6 项标记忽略，打包和脚本回归通过。 |
| Workspace | `python3 scripts/docs/check.py`、`python3 scripts/verify/verify_delivery_governance.py`、`python3 scripts/verify/verify_m0_config.py` 退出 0。 |

拆分百家号自动提交时，Agent 在同一提交上复跑百家号 50 项和 B 站 43 项隔离浏览器用例，全部通过，覆盖百家号预约填表及拦截、B 站预约提交与时间校验。Workspace 三项门禁再次通过。

## 本地提交

- Cloud 与共用 Web `52ea817b47c499b9fc50357ffc8025c69ddb84a9`
- Agent `c969cecde38c1fdc88355c207761244c2be7ec29`
- Desktop `bc87c1579f4358e5d10a4f499fac5df120182893`
- Workspace 契约索引 `f2df880f9f430d588998f022ac1da2e9003d6331`

### 2026-12-08 打包桌面走查

新版 macOS DMG 的发布任务支持选择「已定时待公开」。高级运营可在 13 条已有作品中选择「24 小时播放增量」并查询。通过桌面状态与原生进程核对随包 Agent 已启动；两平台预约、手动交接及真实指标采集留待有已绑定窗口的账号验证。 安装包 `0.1.0-local.7d3848453a`，前端 `0.1.0+c17672e`，Agent 源 `6ae6141`。

使用 `operator01` 的独立 Web 会话补验作品数据。6 条百家号作品和 7 条 B 站作品的指标历史接口均可读，7 条 B 站作品有历史样本，6 条百家号作品暂无历史样本。该次读取使用本地 Cloud 存量数据。
