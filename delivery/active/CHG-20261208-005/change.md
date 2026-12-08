---
id: CHG-20261208-005
parent: delivery/milestones/M-operations-loop.md#百家号视频自动预约
status: IMPLEMENTING
depends_on: ["CHG-20261208-002"]
affected_repos: ["wt-media-agent", "wt-media-workspace"]
risk: H
---

# CHG-20261208-005：百家号视频自动预约提交

## Change

补齐 [CHG-20261208-002](../CHG-20261208-002/change.md) 拆出的百家号自动预约。沿用 [发布管理工程设计](../../../docs/engineering/specs/publishing.md#31-批次执行节奏与平台定时发布) 的 `scheduled_publish_at`、Agent 平台能力声明、预约回执与到点公开核验。Cloud 继续管理任务状态和租约，Agent 负责上传、填写、请求核验和提交。复用现有接口、表结构及发布界面。

启用前取得经授权的百家号视频预约证据。记录提交地址、编码、预约模式字段及值、时间字段的类型/精度/时区、与表单时间的对应关系，以及能区分预约受理与立即投稿的响应证据。仅保留脱敏结构和必要的时间样例。真实账号与投稿验证由人工执行。

## Done When

- [ ] Agent 接入经证实的请求编码和预约字段，仅允许与冻结时间一致的预约 POST 通过。缺失、重复、无效或偏离的字段以及即时投稿请求在发出前阻断。
- [ ] 已核实的预约回执结算为 `scheduled` 并复用到点核验，响应丢失或含义不明进入现有不确定状态。
- [ ] 更新 Agent 自动预约平台能力声明，跑通 Agent 全量单测、隔离浏览器回归和 Cloud 既有平台能力过滤专项。验证正确时间、错误时间、遗漏时间、立即投稿、受理响应丢失和手动预约兜底。
- [ ] 回写实现提交和隔离测试证据，真实平台预约与到点公开保留为人工真机复核项。

## 执行记录

2026-12-08 激活。现有 Agent 已提供预约表单读回、最终 POST 校验入口和缺少协议时的前置拦截。隔离夹具中的 `fixture_mode` 与 `fixture_time` 是测试字段。生产接入待授权、脱敏的百家号视频预约样本。

- 请求样本包含提交 URL、HTTP 方法、Content-Type、预约模式字段和值、时间字段原值及单位/时区，以及页面选择的预约时间。
- 响应样本包含预约受理和即时投稿的区分依据，以及受理后可供到点核验的回执字段。仅采集必要字段，去除 Cookie、令牌、账号、媒体标识与正文等信息。

启动基线全部退出 0。以下结果覆盖现有行为，待协议接入后按 Done When 复验。

- Agent `bash scripts/test.sh`，1,090 项通过。
- Agent `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser -p 'test_baidu_publisher_browser.py'`，50 项通过，包含预约字段校验、前置拦截及编辑器人工交接。
- Cloud `WT_MEDIA_CLOUD_HOME="$PWD" WT_MEDIA_TEST_LIVE_DB=1 go test -count=1 -v ./internal/modules/publish/repository -run '^TestLiveScheduledClaimsHonorPlatformCapability$'`，回环隔离 MySQL 平台能力过滤专项通过。
- Workspace `python3 scripts/docs/check.py` 与 `python3 scripts/verify/verify_delivery_governance.py` 通过。
