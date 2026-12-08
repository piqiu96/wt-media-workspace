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
   - 为 `pending / failed` 及符合条件的未领取独立百家号预约任务提供「手动发布」入口。`awaiting_human` 通过「去处理」继续原窗口，确认未投稿、安全关窗且结算为 `failed` 后可转手动发布。Desktop 经 Tauri 桥调 Local Agent 有头打开对应账号 BitBrowser 窗口，复用自动脚本上传并填好全部字段，停在最终发布按钮之前交由人工微调提交，完成后复用「补录结果」闭环。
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

- **百家号自动预约由 [CHG-20261208-005](../CHG-20261208-005/change.md) 交付。** 该工单记录真实预约协议、待公开状态和到点回读。
- 真实平台待验收项为 B 站预约受理与到点核验、两平台完整手动交接和关窗补录。本轮 B 站指标刷新遇到平台限流，存量指标历史仍可读取。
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

使用 `operator01` 的独立 Web 会话回读 6 条百家号和 7 条 B 站存量作品。随包 Agent 补验百家号真实采集，按原投稿 ID 和作品 ID 核对后台记录，读取 `read_amount`、`like_amount`、`collection_amount`、`comment_amount`。作品 22 的首次指标快照于 2026-12-08 16:43:26（北京时间）落库。

普通运营发起手动发布测试，发布任务 37、尝试 93 完成资源下载、原账号校验、打开编辑页和视频上传。百家号封面控件收到文件选择事件后未生成可验证预览，交接停在填表阶段。通过 Cloud 取消后，Agent 确认关窗，任务无提交授权、投稿 ID 或活跃 Profile 租约。Agent `36bb675` 把该等待限制在 15 秒并显示原因。

Playwriter 复现了百家号当前控件的静默尺寸拒绝。横版 720×404 和 719×406、竖版 414×551 和 411×552 均未生成本地预览。横版 720×405、竖版 414×552 可解码，两个封面处理请求均返回成功，`ret.url` 分别与对应槽位的预览一致。Cloud `668cb94`、`b62cfa3` 在发布备料和草稿槽位落盘前校验尺寸，页面显示所需像素。复刻为小模板扩展同等比例的画布，已有冻结尝试继续按其原规格核验。隔离 MySQL 确认拒绝较小的封面时原槽位的文件 ID、摘要和原件仍可读。

任务 38、尝试 94 恢复到前次测试草稿并停止，关窗后按确认的未投稿结果放弃任务。任务 39、尝试 95 在百家号首页菜单发生指针拦截。Agent `0495d3a` 给受保护草稿显示明确提示，并在菜单超时后通过已观察的入口打开原发布账号的视频编辑页。

任务 39、尝试 96 经新版打包 Agent 完成视频上传转码、横版封面处理及双封面本地解码，在竖版封面网络回执未获确认时安全停止并释放 Profile。随后用 Playwriter 在同一 Profile 复验原竖版文件，得到 `processproxy` 成功回执。

任务 39、尝试 97 验证原任务可安全替换已确认为未提交的旧视频，重新上传转码、匹配横版封面回执并解码竖版封面。竖版弹窗关闭后，目标槽位仍为空。独立复审用隔离页面证实后续成功回执可能对应不同图片，Agent `a7abd85` 恢复首个封面处理回执与对应槽位的一致性校验。两条真实手动发布任务均以未投稿且已关窗结案，真实手动交接仍待通过。

新版随包 Agent 刷新作品 22 的百家号指标成功，快照时间为 2026-12-08 17:44:53（北京时间）。B 站作品 21 在限流后复跑返回 `unavailable`，平台指标保留此前的历史样本。

### 2026-12-08 机器 Review 返工

- Agent `f4d8ab9d90644a5806acb6124fcfd2b6fbbc07a9`。任务 39 的截图与日志显示，竖版已完成上传缩略图解码，右侧裁剪预览仍为空，点击「确定」后槽位退回「选择封面」。平台确认按钮在裁剪结果就绪前即可点击，而确认实际发送异步生成的裁剪结果。Agent 现在等待 `#drawCoverTab-preview` 中本次上传生成的新裁剪图完成解码，再确认并按首个 `processproxy` 回执核对目标槽位的 URL 与图片哈希。留存封面经受控草稿复验，横竖槽位分别匹配各自首个回执，投稿请求为 0，测试窗口已关闭。
- Cloud `ab9ff9cf7ea91adf949060c477390151a5598720`。移除 `awaiting_human` 手动领取状态分支，保留原窗口「去处理」。隔离 MySQL 验证在途窗口阻止重复领取，确认未投稿并安全关窗结算失败后可手动领取。共用 Web 的计划审计去掉批次 ID 的 `#`，指标刷新用 Info Toast「任务已提交」，缺原投稿记录显示「缺少原投稿记录，无法自动采集」。
- Cloud `go test ./...`、`go build ./...`、`VITEST_MAX_FORKS=4 npm test`、`npm run build` 均退出 0。Go 80 个包通过，隔离 MySQL 专项 8 项通过，Web 181 个文件、1,352 项测试通过。Agent `bash scripts/test.sh` 通过 1,095 项，`PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser -v` 通过 116 项，包含竖版裁剪预览晚到及预约虚拟滚动。Workspace 文档、交付治理和配置三项脚本均退出 0。
- 本地 ARM64 DMG `起飞_0.1.0-local.7d3848453a_aarch64.dmg` 用 Desktop `7d38484`、Cloud Web `0.1.0+ab9ff9c` 和 Agent `f4d8ab9` 重打。DMG 校验、只读挂载、随包 Agent 摘要和应用签名验证通过。随包 Agent SHA-256 为 `15af24a854b7ab39b64c5cccbfe7dd87785d6951cb7452a46628db0ef5421cea`。
- 待人工使用新版桌面端验证百家号双封面完整手动交接、关窗补录，以及「等待人工」的原窗口续跑。

### 2026-12-08 任务 40 真机复核与原窗口续跑

- 任务 40、尝试 98 被百家号恢复的旧联调草稿拦住，Agent 在上传前主动关窗并结算未投稿。经授权仅清理原 Profile 中该条本地测试草稿，重新打开视频投稿页确认回到空白上传入口。尝试 99 上传转码成功，横竖封面均通过首个回执、目标槽位和图片复核。打开预约面板时遇到未匹配话题提示，超时后安全关窗并结算未投稿。
- Agent `5635da17c9dc6a460cf3fa4fbc00bce3f307f126` 与 Cloud `db1abc97f1a36f6d8ca9ed66030df20f495fc019` 复用「等待人工 → 去处理」。有头百家号手动发布遇到无法确认归属的旧草稿时保留原尝试，人工回到原窗口的空白上传页后重新校验账号并继续填表。原窗口续跑不发放自动提交许可，草稿未清理时继续等待。
- Agent 全量 1,096 项、隔离 Chromium 118 项、Cloud Go 80 个包、隔离 MySQL 10 项与 Web 1,352 项通过，Go 与 Web 构建退出 0。新版 DMG 已挂载运行，Cloud Web 为 `0.1.0+db1abc9`，Agent 为 `5635da1`。新版登录与任务 40 的原预约时间仍需复核，未再触发该任务。

### 2026-12-08 上传成功后保留手动发布窗口

- 任务 40、尝试 100 已上传视频并确认横竖封面。百家号当时最早只能选 23:59，冻结预约 23:50 不可选。旧版把填表异常当作准备失败，退出后关闭了原窗口。
- Agent `62a8996f406b0c881ead601ce5b63948ee1e47e8`。百家号和 B 站确认当前视频上传后，单个表单项无法填写或确认时继续尝试其他项目，保留已填内容和原窗口。按账号、停止信号和 Cloud 交接许可确认现场后，任务显示「结果待确认」，执行结果和日志列出需人工处理的项目。运营在原页核对并亲自提交，关窗后补录。自动发布继续校验投稿所需表单和平台回执。
- Agent 全量 1,097 项、隔离 Chromium 122 项通过。隔离回归包含百家号竖版槽位为空兼预约时间不可选、视频未确认时阻止交接，以及 B 站分区失效后继续填写标签。两平台异常场景的投稿请求均为 0。Cloud Go 测试和构建、Web 1,352 项测试与构建、Workspace 三项门禁均退出 0。新版真实账号交接和关窗补录仍待人工复核。
- 已重打本地 macOS ARM64 DMG `起飞_0.1.0-local.7d3848453a_aarch64.dmg`，使用 Desktop `7d38484`、Cloud Web `0.1.0+db1abc9` 和 Agent `62a8996`。只读挂载验证签名、组件版本和随包 Agent 字节码。随包 Agent SHA-256 为 `3a886915f8875e9fa628093e1658d24ba83cdb966a0e4aac222de1a266ecfc84`。

### 2026-12-09 手动发布关窗后释放窗口占用

- 任务 40、尝试 101 的本地记录已确认关闭原发布窗口，原尝试仍等待补录。旧的窗口占用查询把所有未结算尝试视为占用，导致账号窗口重开返回 `profile_operation_busy`。
- Agent `ff43d696de6485b4a6047f82ed333454c2cfb9bd` 按已确认关窗的证据释放本地窗口占用。关窗尚未确认时继续拦截账号操作，原尝试、结果哈希和 Cloud 补录流程保留。回归覆盖关窗前拒绝和关窗后取得账号操作锁，并以尝试 101 的只读副本验证存量记录。Agent 全量 1,097 项通过。
- 百家号的成功投稿响应带 `article_id`，B 站对应字段为 `aid`。隔离 Chromium 验证能在原编辑页观察模拟人工点击后的百家号成功响应并读取 ID。当前手动交接后已断开原提交监听，任务仍通过现有补录流程取得回执。自动记录人工提交回执需要新增原页面的只读观察及与原尝试绑定的回执上报。
- 本地 macOS ARM64 DMG 已重打并通过只读挂载、签名及随包代码校验。随包 Agent 为 `ff43d69`，二进制 SHA-256 为 `778f1b86c36fb3f15cd655dcea2d0a67c2c7b28918153958587b74caccb0531a`。

### 2026-12-09 手动投稿自动记录回执

- Local Agent `d806d6a2ba39919c5bb529c12bf4b5373a810f3b` 在交接原编辑页时开始只读观察发布响应。运营点击发布并自行关窗。Agent 按原页面、账号登录态和原视频核对百家号 `article_id` 或 B 站 `aid`，可信回执先落本机。回执缺失、视频被换或出现冲突时继续走人工补录。
- Cloud `11a7aa5df17ef091cdab532b5f479afa0b7d4ca4` 增加 `20261209_138_publication_manual_receipt.sql` 和 Cloud-Agent 契约 `2026.12.09.1`。同一原尝试的关窗和回执可分别上报，原交接包及哈希可重放。可信回执记录后，按实际提交方式进入待审核或已定时待公开。较旧 Cloud 仍可独立接收关窗确认，待部署新版后重送本地回执。
- Go 全量测试和构建、隔离 MySQL 手动发布专项 9 项、Agent 全量单测 1,099 项及隔离 Chromium 127 项通过。隔离回归覆盖回执丢失、关窗前后重报、冲突拒绝和实际预约时间到点核验。真实账号投稿仍待验收，部署新 Cloud 时须应用数据库迁移。
- 本地 ARM64 DMG 已重打，通过只读挂载、签名、版本及随包 Agent 代码校验。Desktop `7d38484`、Cloud Web `0.1.0+11a7aa5`、Agent `d806d6a`。随包 Agent SHA-256 为 `3941ad248b843a387f5fe4d75e93a2db94827c4ab7c8c89b7c3af3b2d3949ccf`。

### 2026-12-09 补录结果精简

Cloud `029a8fee7adb5cd9db18a027c36d658161e80a9d` 将已公开补录收敛为作品链接、发布时间和选填备注。Cloud 解析百家号作品 ID 和 B 站 BV 或 av 链接，已有投稿回执照常沿用。百家号历史记录缺回执时保存公开作品身份，投稿回执留空。仍在审核可填稿件链接或数字回执。未发布只保留选填备注。

人工补录 OpenAPI 修订为 `2026.12.09.1`，Agent 自动观测沿用原校验。隔离 MySQL 13 项、OpenAPI 契约 24 项通过，覆盖手动关窗后自动结算、原回执保留、历史补录以及事务和并发边界。受控 Chromium 通过三种补录结果、管理端补录和状态列几何检查。百家号与 B 站真实账号验收仍待人工完成。
