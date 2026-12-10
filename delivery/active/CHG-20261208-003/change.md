---
id: CHG-20261208-003
parent: delivery/milestones/M-operations-loop.md#互动管理
status: VERIFYING
depends_on: ["CHG-20261208-002"]
affected_repos: ["wt-media-cloud", "wt-media-agent", "wt-media-desktop", "wt-media-workspace"]
risk: H
---

# CHG-20261208-003：互动管理 0→1（评论管理、评论模板与异步互动任务）

## Change

依据 [PRD 第八章：互动管理](../../../docs/product/modules/interaction.md) 与 [互动管理工程设计](../../../docs/engineering/specs/interaction.md)，建设独立的互动管理模块，实现跨账号评论聚合处理、评论模板两层归属、作品评论速览弹窗及本机 Agent 异步互动任务队列（V1 聚焦百度与 B 站）。

### 范围清单

1. **数据库与 Cloud `internal/modules/interaction/`**：
   - 新建 `work_comment`（瘦表 + `extra_json`）、`interaction_task`（主单）、`interaction_task_item`（明细行，含结构化 `actions_json` 与 `step_results_json`）、`comment_template`（团队公共 + 个人私有）；
   - 实现评论同步入库（近 7 天新作品 + 爆款/重点作品自动拉取，支持手动拉取）并在同事务调用 `work` Service 全量重算 `comment_count / unread_comment_count / has_pinned_comment / pinned_comment_summary`（置顶在平台被删/取消时自动清空）；
   - 实现结构化步骤校验（`target_from_step < step`、原发布账号本人单次 `like / favorite` 强制校验）、与发布任务共用 BitBrowser 物理 Profile 排他锁（发布任务优先）。
2. **共用 Vue 页面（直接落正式页，替换 `ComingSoon.vue` 占位）**：
   - `互动管理 / 评论管理`：标准 AdminUI 列表 + 顶部筛选（支持 `work_id` 跳转锁定）、单条/批量回复/置顶/取消置顶/删除、AI 回复草稿及内置「评论模板」抽屉（含一键复制团队公共模板为个人模板）；
   - `互动管理 / 互动任务`：主单列表（`成功/总数` 与 `部分完成` 终态）及详情明细页（支持对单条失败明细按步断点重试）；
   - `作品管理` 补齐「评论速览弹窗」（置顶 + 最新 5~10 条评论 + 快捷跳转评论管理）与「发首评/置顶」入口。
3. **Local Agent 与 Desktop**：
   - Agent 实现百度/B 站评论同步拉取与组合步骤执行器（动态读取当前绑定 Profile、同 Profile 连续明细复用同一浏览器窗口、按 `step_results_json` 跳过已完成步防重复发评论）；同步 Desktop 契约锁。

## Done When

- [x] 互动表迁移、Service/Handler、共用 Profile 排他锁与作品投影全量重算通过 Go 单测及隔离 MySQL 回归。
- [x] 分步校验、`target_from_step`、B 站原发布账号单次点赞、同窗口复用及原窗口人工续跑通过 Agent 单测和隔离浏览器回归。百家号点赞及两平台收藏需验证控件和回执后开放。
- [x] 正式 Vue 评论管理、互动任务、评论模板与作品速览通过 Web 单测、构建和本地无头 UI 走查。
- [x] 自动化已过，待人工真机复核。核实两平台评论和回复分页、原作者身份关联、写操作控件及回执，以及桌面原窗口的登录续跑。线上领取默认关闭，按已核实的平台启用。

## 验证与本地提交

- Cloud/Web `94755cd6a20fd99f21da33ad0a0c8c3e900579ab`。Cloud 79 个 Go 包通过，`go build ./...` 通过。隔离 MySQL 验证迁移全链新建重放、评论模板和权限、评论同步与投影、发布优先、丢失领取回执和同窗口交接、原窗口继续以及不确定明细旁路重试。Web 1,344 项、构建及评论、任务、作品速览和原窗口续跑的受控 Chromium 走查通过。
- Agent `2fd7ac985e8783b61ba1031fc98a6ea6cf517373`。全量 1,090 项、隔离浏览器 109 项通过。Agent 与 Cloud 在开窗及提交前独立核验授权，已授权场景保留占用至可信关窗。
- Desktop `0da3d16dce57a6445221029984ea5a38ac20e8ed`。565 项通过，6 项忽略。Cloud 业务、Cloud-Agent、Local Agent OpenAPI 及消费者锁对齐 `2026.12.08.3`，既有 24 项契约回归和六份 OpenAPI 校验通过。
- 回退前先停用互动领取，待 Agent 以原租约结算并确认无活跃互动或同步窗口占用。Cloud-Agent 契约说明记录了排空查询。CHG-003 仅用隔离数据与夹具验证。

### 2026-12-08 打包桌面走查

新版 macOS DMG 实机保存并回读普通运营私有评论模板，另经 Cloud 列表确认持久化后清理该测试模板。互动任务表单验证必填项，高级运营可打开已有作品的评论速览并返回原列表。原窗口续跑和真实平台写操作尚待验收。 安装包 `0.1.0-local.7d3848453a`，前端 `0.1.0+c17672e`，Agent 源 `6ae6141`。

使用 `operator01` 的独立 Web 会话补验存量百家号和 B 站作品的评论速览接口，两平台均成功返回。仍待验证真实平台评论同步与原窗口续跑。

回环隔离 MySQL 复跑 `TestLiveCommentListSyncPreviewAndBatch`、`TestLiveInteractionProfileHandoffAndSyncProjection` 均通过，覆盖评论同步的任务租约、评论归属、原 Profile 交接及作品投影。

用普通运营账号对存量作品 21、22 请求真实评论同步。仅回环配置临时启用两平台领取后，Cloud 发放评论同步租约，Agent 报告失败并关窗；该次走查未写入评论快照。随后恢复默认平台配置。原平台评论读取、回复和写入仍需有效回执验证。

### 2026-12-09 互动表单走查返工

Cloud `029a8fee7adb5cd9db18a027c36d658161e80a9d` 统一互动表单纵向标签与数字输入，区分明细卡片、步骤和评论模板操作。受控 Chromium 验证新增与编辑抽屉、按钮样式、间隔保存及刷新回读，退出 0。互动平台开关保持空配置。

### 2026-12-09 审查返工与 UI 门禁

- 评论同步分页只报告实际读到的范围。部分结果保留已知回复状态并重试，完整结果允许校正旧状态。待领取明细首批均受阻时延后复查，让后续可执行明细继续推进。
- 评论模板抽屉的筛选栏使用纵向标签，回复工具放在内容标签行。评论和互动任务放宽状态列，详情提示使用简短文案。
- Cloud 互动包隔离 MySQL 测试和 Agent 19 项平台浏览器夹具测试退出 0。评论、模板和任务的受控 Chromium 走查使用隔离接口，截图保存到 `/tmp/wt-walkthrough/`。
- Cloud `0ae343d` 将待确认的原评论操作按账号留在当前客户端，刷新后可用现有弹窗显式重试。原请求键和请求内容保持成对，避免再次入队。评论浏览器 7 项退出 0，覆盖刷新恢复、用户隔离和存储失败时拦截提交。Agent `bd80f23` 运行 `bash scripts/test.sh` 通过 1,100 项。
