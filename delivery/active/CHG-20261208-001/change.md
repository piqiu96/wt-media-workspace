---
id: CHG-20261208-001
parent: delivery/milestones/M-operations-loop.md#发布重构
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace", "wt-media-desktop"]
risk: M
---

# CHG-20261208-001：发布批次与计划精简重构（软预占、零套娃配置与渐进计划）

## Change

依据最新定稿的 [PRD 第六章：发布管理](../../../docs/product/modules/publishing.md) 与 [发布管理工程设计](../../../docs/engineering/specs/publishing.md)，对 `wt-media-cloud`（Go 后端 + MySQL Migration + OpenAPI 契约 + 共用 Vue）的发布批次与发布计划完成精简重构，不改变 Agent/Desktop 协议。

### 范围清单

1. **两级成片占用（软预占 + 硬占用）**：
   - 新增前向迁移建立 `publication_batch_reservation` 软预占表及 `UNIQUE(platform, composite_output_id)` 索引；
   - 未启动批次保存/编辑事务内同步增删软预占行，删除未启动批次立刻释放；`GET /api/v1/publication/output` 左连软预占与硬占用返回 `occupancy_status`（`none / soft_reserved / hard_occupied`）及预占批次摘要；
   - 批次点击「发布」（`POST /publication-batch/{id}/start`）在单事务内删自身软预占、建 `publication_task` 升级硬占用；删成片做常规引用查询校验是否存在软/硬占用或作品引用（不额外铺悲观锁）。
2. **发布计划渐进配置与团队协作**：
   - 移除 `plan_configuration_frozen` 全计划冻结、10% 失败率自动跨批推进状态机与前端 `planPreparation.js` 中「同平台批次必须连续排列」校验；
   - 未启动批次随时可编辑/增删/调序，允许进行中计划新增批次挂入 `plan_id` 实现「追加补量批次」；
   - 复用 `publication_batch.operator_id` 支持团队计划按批次指派负责人（普通运营默认本人，高级运营可在 `PlanWorkbench.vue` 指派团队成员），严守本人执行权限红线；
   - 列表待执行行操作提供「去执行」，保留顶部 4 卡、全宽只读抽屉、`PlanRecord` 审计与返回保滚动。
3. **发布批次交互瘦身（零套娃主表直显）**：
   - 第 1 步资源配对：保留盘点、类目优先级拖拽、`reconcileAllocation`（重配保已编内容）、在线视频预览、局部筛选与双状态分离；将「系统推荐」正名为目标区旁轻量「按库存均摊」小入口（计划批次隐藏），保留唯一主按钮「自动配对」；
   - 第 2 步内容配置：平台默认值静默带入；拆掉旧 `BatchSelectedPreparation.vue` 弹窗内二次预览套娃，改为表格顶部 3 个独立轻量按钮（批量 AI 生成文案 / 批量配封面 / 批量配置定时），复用现有 SSE 接口将结果直接流式回显在主表行内（默认仅补空白），运营在主表审阅、单行微调（人工改完默认已确认）并点「一键全部确认」；
   - 前端平台筛选下拉消费 `platform-rules`，隐藏未开放的小红书；全页按钮词典严格对齐 [interaction-feedback.md](../../../docs/standards/frontend/interaction-feedback.md)（如批次启动用「发布」、新增页用「保存 / 保存并发布」）。

## Done When

- [x] `publication_batch_reservation` 迁移、两级占用与删成片引用校验通过 Go 单测及隔离 MySQL 回归；
- [x] 发布计划渐进配置、跨平台穿插排期、计划内追加补批、团队按批指派负责人通过后端单测与权限校验；
- [x] 共用 Vue 批次/计划重构完成（含按库存均摊、零套娃顶部 3 按钮主表直显、一键全部确认、隐藏小红书与标准按钮词典）；
- [x] Cloud `go test ./...`、契约校验、Web 全量单测（`npm test`）与 `npm run build` 全部通过；
- [x] 本地无头浏览器对批次/计划关键路径走查通过，验收证据写入本单，状态推进至 `VERIFYING` 待人工 Review（不合并 `main`）。


- 自动化已过，待人工真机复核。用授权的百家号、B 站账号核对本人跨批排队、实际发布结果和返回计划详情后的上下文恢复。

## 验证证据

2026 年 12 月 8 日在 `feat/operations-loop` 验证。

| 范围 | 命令与结果 |
| :--- | :--- |
| Cloud | `go test ./...` 通过 78 个包，`go build ./...` 退出码 0。 |
| 隔离 MySQL | `WT_MEDIA_CLOUD_HOME="$PWD" WT_MEDIA_TEST_LIVE_DB=1 go test -count=1 -v ./internal/modules/publish/repository` 通过 162 项顶层用例。补齐批次 `DELETE` 接口后，以 `-run 'Test.*(Reservation\|DeletingUnpublishedBatch)'` 复跑 4 项预占和删除用例，通过。成片清理引用来源由 `TestRetiredOutputReferencesIdentifyDeletionBlocker` 覆盖。 |
| OpenAPI 与消费者锁 | `python scripts/verify/test_publication_plan_contract.py` 在独立虚拟环境通过 23 项。Workspace `python3 scripts/verify/verify_m0_config.py` 退出码 0。 |
| Web | `npm test -- --maxWorkers=4` 单独复跑，175 个测试文件、1,313 项均通过。并行构建时桌面导入检查曾超过 5 秒。`npm run build` 退出码 0。 |
| 受控浏览器 | `node scripts/test-publication-batch-wizard-browser.mjs` 通过 9 组场景。`node scripts/test-publication-plan-editor-browser.mjs` 通过补量、指派、排期、固定批次和配置保护。`node scripts/test-publication-list-geometry-browser.mjs` 通过批次与计划列表走查。三条脚本均退出 0。 |
| Desktop | `bash scripts/test.sh` 退出码 0。Rust 561 项通过、6 项标记忽略，脚本与打包回归通过。 |
| Workspace | `python3 scripts/docs/check.py`、`python3 scripts/verify/verify_delivery_governance.py` 均退出 0。 |

## 本地提交

- Cloud 与共用 Web `30435c7a60586d4c79e5d81952b529340643ff33`
- Desktop 消费者锁 `c1c3f49214ea70ba99df6174a1631bb12b5c7675`
- Workspace 契约索引 `65ee022fedac15e5657feb9e94ed63b1d72ede0c`

### 2026-12-08 打包桌面走查

新版 macOS DMG 实机走查普通运营、高级运营。普通运营的计划草稿保存后可从续编提示恢复名称，批次向导显示空库存且自动配对保持零候选。高级运营对现有两批计划应用搜索后进入详情，返回保留搜索与结果；真实账号跨批领取与投稿留待验证。 安装包 `0.1.0-local.7d3848453a`，前端 `0.1.0+c17672e`，Agent 源 `6ae6141`。

使用 `operator01` 的独立 Web 会话补验本地真实数据。Cloud 可读回 3 个计划、6 个关联批次，以及 13 个带原投稿 ID 与公开作品 ID 的历史已发布任务。三角洲类目的百家号 2 个合格账号从 5 条可用成片配出 2 条候选，B 站 1 个合格账号从 3 条可用成片配出 1 条候选。配对预演前后本地批次数均为 8。该账号已有有效桌面会话，原会话保留。

### 2026-12-09 计划和批次走查返工

Cloud `029a8fee7adb5cd9db18a027c36d658161e80a9d` 精简计划和批次界面。计划通过校验后直接保存，普通批次可返回资源配置，旧草稿可继续编辑，复刻批次保留固定配对限制。计划和批次数字框使用纯输入样式。

`go test ./...` 通过 80 个包，`go build ./...` 退出 0。`VITEST_MAX_FORKS=4 npm test` 通过 181 个文件、1,353 项，`npm run build` 和 `npm run build:desktop` 均退出 0。受控 Chromium 验证计划直接保存、旧草稿恢复、批次往返、复刻配对限制和列表列宽。构建结束后单独复跑角色走查通过。Workspace Skills 同步与校验、文档校验、交付治理、M0 配置五项门禁均退出 0。

### 2026-12-09 审查返工与 UI 门禁

- 复制已结束计划沿用原目标。原计划两条的回归场景排除了排在首位的临时补量批次，原批次预占和正式任务占用均继续生效。独立启动在持有计划锁后取首次启动时间，避免漏掉启动前刚保存的原批次。
- 发布计划去掉重复进展列，在详情内展示结束说明。批次将异常数量并入状态，取消及终止原因归入批次信息。三个步骤统一日期控件、设置栏、底栏和弹窗校验位置。
- 隔离 MySQL 计划专项 5 项退出 0。发布计划编辑、批次向导、批次明细和列表几何走查退出 0，截图保存到 `/tmp/wt-walkthrough/`。
- 本轮共用 Cloud `0ae343d`。`go test ./...` 和 `go build ./...` 退出 0。`VITEST_MAX_FORKS=4 npm test -- --maxWorkers=4` 通过 182 个文件、1,364 项，含发布、互动和作品零豁免的 `uiStandards.test.js`。`npm run build` 与 `npm run build:desktop` 退出 0。
- `auditPageUI` 覆盖裁切、遮挡、表单对齐、按钮密度和关闭弹层后的提示残留。三大模块的受控浏览器体检零告警、零豁免，截图清单为 `/tmp/wt-walkthrough/index.md`。Workspace 的全仓技能同步与比对、文档、交付治理及 M0 配置门禁退出 0。
