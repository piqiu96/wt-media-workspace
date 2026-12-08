---
id: CHG-20261208-005
parent: delivery/milestones/M-operations-loop.md#百家号视频自动预约
status: VERIFYING
depends_on: ["CHG-20261208-002"]
affected_repos: ["wt-media-cloud", "wt-media-agent", "wt-media-workspace"]
risk: H
---

# CHG-20261208-005：百家号视频自动预约提交

## Change

补齐 [CHG-20261208-002](../CHG-20261208-002/change.md) 拆出的百家号自动预约。沿用 [发布管理工程设计](../../../docs/engineering/specs/publishing.md#31-批次执行节奏与平台定时发布) 的 `scheduled_publish_at`、Agent 平台能力声明、预约回执与到点公开核验。Cloud 继续管理任务状态和租约，Agent 负责上传、填写、请求核验和提交。复用现有接口、表结构及发布界面。

启用前取得经授权的百家号视频预约证据。记录提交地址、编码、预约模式字段及值、时间字段的类型/精度/时区、与表单时间的对应关系，以及能区分预约受理与立即投稿的响应证据。仅保留脱敏结构和必要的时间样例。真实账号与投稿验证由人工执行。

## Done When

- [x] Agent 接入经证实的请求编码和预约字段，仅允许与冻结时间一致的预约 POST 通过。缺失、重复、无效或偏离的字段以及即时投稿请求在发出前阻断。
- [x] 已核实的预约回执结算为 `scheduled` 并复用到点核验，响应丢失或含义不明进入现有不确定状态。
- [x] 更新 Agent 自动预约平台能力声明，跑通 Agent 全量单测、隔离浏览器回归和 Cloud 既有平台能力过滤专项。验证正确时间、错误时间、遗漏时间、立即投稿、受理响应丢失和手动预约兜底。
- [x] 回写实现提交和隔离测试证据。自动化已过，待人工真机复核 Agent 自动提交。已记录手动提交样本到点公开的真实回执与跳转。

## 执行记录

2026-12-08 激活。基于既有预约表单读回、最终 POST 校验入口和到点核验实现。

2026-12-08 已取得人工确认提交的脱敏预约样本。

- 视频编辑页 `type=videoV2` 在创作声明填妥后打开「定时发文」弹窗。日期、小时、分钟控件分别为 `select-date`、`select-hour`、`select-minute`。最终「定时发布」按钮位于弹窗内，页面主按钮仍显示「发布」。平台提示预约窗口为当前时间后 1 小时至 7 天。
- 最终请求为 `POST https://baijiahao.baidu.com/pcui/article/publish?type=video`，Content-Type 为 `application/x-www-form-urlencoded`。请求含唯一 `timer_time`，值为字符串 `"1796719800"`，对应页面 `2026-12-08 16:50:00 +08:00`。该样本的预约信号是表单中的 Unix 秒级 `timer_time`，未观察到独立的预约模式字段。
- 平台返回 HTTP 200、`errno=0`，`ret.article_id` 与 `ret.nid` 为字符串，`ret.timer_time` 为数字 `1796719800`，与请求及页面选择一致。作品管理显示「审核中」和「预计 2026-12-08 16:50 发布」，预览链接的 `id` 可用于核对投稿记录。`ret.publish_time=1796716333` 对应页面列表的提交时间 `2026-12-08 15:52:13 +08:00`。
- 投稿 `1883993626108782816` 在审核通过后，原稿详情 `auditinfodetail` 返回 HTTP 200、`errno=0`、匹配的原稿 ID 和预览链接、`status=pre_publish`、`is_published=1`、`timer_time=1796719800`。此时预览返回 HTTP 200。到点后平台返回 `status=publish`、`publish_at=2026-12-08 16:50:44`（北京时间），预览 HTTP 302 跳转的作品 ID 与稿件详情 `nid` 一致。样本由运营在平台后台提交。Agent `6ae6141` 的待公开判定及 Cloud 保留 `scheduled`、定期核验至公开的结算行为由隔离回归验证。

启动基线全部退出 0。以下结果覆盖现有行为，待协议接入后按 Done When 复验。

- Agent `bash scripts/test.sh`，1,090 项通过。
- Agent `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser -p 'test_baidu_publisher_browser.py'`，50 项通过，包含预约字段校验、前置拦截及编辑器人工交接。
- Cloud `WT_MEDIA_CLOUD_HOME="$PWD" WT_MEDIA_TEST_LIVE_DB=1 go test -count=1 -v ./internal/modules/publish/repository -run '^TestLiveScheduledClaimsHonorPlatformCapability$'`，回环隔离 MySQL 平台能力过滤专项通过。
- Workspace `python3 scripts/docs/check.py` 与 `python3 scripts/verify/verify_delivery_governance.py` 通过。

### 2026-12-08 打包桌面走查

早期安装包 `0.1.0-local.7d3848453a`、前端 `0.1.0+c17672e`、Agent `6ae6141` 已走查发布任务的「已定时待公开」筛选。

### 实现与回归

- Agent `f5daeeb` 接通预约弹窗、`timer_time` 请求及回执校验、能力声明和手动交接。`36bb675` 补充预约后话题确认弹窗与封面预览超时保护。Cloud `9e1ac78` 去掉页面原有的临时执行限制，保留 Cloud 下发的执行与手动发布权限。
- Agent 全量 1,093 项、隔离 Chromium 113 项，Cloud 80 个 Go 包及 `go build -p 4 ./...`、5 项隔离 MySQL 定时发布专项、24 项契约校验、Web 1,350 项及普通和桌面前端构建均通过。本轮真机只读验证了人工提交样本的接收、待公开与公开跳转。
- Cloud `222317f` 允许未领取且无在途尝试的独立百家号预约走手动发布，继续以任务行锁和版本校验协调与自动领取的竞争。隔离 MySQL 覆盖三方能力协商、预约回执与手动兜底，共 11 个相关用例通过。
- Agent `825728e` 在本次提交首次观察到停止后拦截后续 POST，并要求预约回执提供原投稿 `article_id`。百家号指标分页覆盖第六页精确匹配，读取预算计入领取及窗口准备时间。最终 Agent 全量 1,095 项、百家号隔离 Chromium 54 项通过。

最终 macOS ARM64 安装包使用 Desktop 源 `7d38484`、前端 `0.1.0+b62cfa3`、Agent `a7abd85`。普通运营通过桌面端查看本机服务、BitBrowser 和执行凭证状态。已实测发布账号在投稿前的身份、视频上传、封面和关窗保护。真实平台自动预约 POST 仍无产品侧成功证据。

### 2026-12-08 机器 Review 返工

- Agent `f4d8ab9d90644a5806acb6124fcfd2b6fbbc07a9`。百家号本地上传缩略图先于异步裁剪结果就绪。过早确认竖版会发送空裁剪或旧视频帧，无法确认目标槽位。等待本次上传的右侧裁剪预览解码后再确认，保留首个 `processproxy` 回执 URL 与目标槽位匹配及图片哈希复核。日期选择兼容补零月份，时分选项在可见虚拟列表内有界滚动，继续检查停止信号及投稿 `timer_time`。
- Cloud `ab9ff9cf7ea91adf949060c477390151a5598720`。收紧手动领取状态分支，保留未领取且无在途尝试的独立百家号预约兜底。隔离 MySQL 验证该兜底和 `awaiting_human` 原窗口保护。
- 隔离 Chromium 全量 116 项通过，覆盖双封面裁剪时序、`01月05日 23点55分` 及预约请求和回执拦截。Agent 全量 1,095 项、Cloud Go 全量与构建、Web 全量 1,352 项与构建、Workspace 三项门禁均退出 0。受控真实草稿仅验证横竖槽位各自匹配首个回执、分钟虚拟列表及关窗，投稿请求为 0。真实预约受理与到点公开继续待人工验收。
- 本轮使用 Cloud Web 与 Agent 修复提交重新打包，macOS ARM64 DMG 的挂载和随包组件核验见 [CHG-20261208-002](../CHG-20261208-002/change.md#2026-12-08-机器-review-返工)。

### 2026-12-08 预约窗口前置话题提示

任务 40、尝试 99 通过真实上传及双封面校验后，「定时发布」入口在显示预约面板前弹出了未匹配话题提示。Agent `5635da17c9dc6a460cf3fa4fbc00bce3f307f126` 在填表阶段处理该提示，保留原文并继续选择预约时间，投稿路由仍处于拦截状态。隔离 Chromium 新增覆盖并纳入 118 项全量回归。尝试 99 未投稿，真实预约提交仍待人工验收。

任务 40、尝试 100 成功打开预约面板并通过横竖封面复核。北京时间 22:59 时，平台限制至少提前 1 小时预约，截图显示当天 23 点只剩 `59分`，原定 `23:50` 无法选择。Agent 没有发送投稿，已确认关窗并回报失败。Agent `ea96643bb4593ce5990e88f30b97730a779ae746` 在下载开窗前和开始上传前检查预约余量，平台不提供冻结时间时回报可操作的原因。原冻结时间与投稿校验继续生效。Agent 全量 1,097 项、预约专项隔离 Chromium 9 项通过。

### 2026-12-08 预约时刻不可选时交接手动发布

Agent `62a8996f406b0c881ead601ce5b63948ee1e47e8` 将一小时的前置拦截限定在自动预约。手动发布先上传视频并尝试填写其他字段，原预约时间临近或平台不提供目标选项时保留原账号窗口，让运营核对并选择可用时刻。自动预约继续校验冻结时间和实际 `timer_time`。Agent 全量 1,097 项、隔离 Chromium 122 项通过，覆盖手动交接和自动预约的不同处理。任务 40、尝试 100 已结算未投稿，本轮未重新执行该任务。

本地 ARM64 DMG 的来源和签名核验记录见 [CHG-20261208-002](../CHG-20261208-002/change.md#2026-12-08-上传成功后保留手动发布窗口)。

### 2026-12-09 人工修改预约后按平台回执核验

新版手动回执按本次实际提交请求和百家号响应中的 `timer_time` 核对预约时间。Cloud 记录平台确认的实际时间，保留原尝试输入，按实际时间调度到点核验。Agent `d806d6a2ba39919c5bb529c12bf4b5373a810f3b`，Cloud `11a7aa5df17ef091cdab532b5f479afa0b7d4ca4`。隔离 MySQL 验证实际预约时间可到点领取核验，真实账号验收见 [CHG-20261208-002](../CHG-20261208-002/change.md#2026-12-09-手动投稿自动记录回执)。

### 2026-12-09 补录精简后的回执回归

Cloud `029a8fee7adb5cd9db18a027c36d658161e80a9d` 的补录改动通过隔离 MySQL `TestLiveManualReceiptAfterClosure`，覆盖关窗后自动结算及实际预约回执。原尝试核验记录见 [CHG-20261208-002](../CHG-20261208-002/change.md#2026-12-09-补录结果精简)。
