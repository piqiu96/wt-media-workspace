---
id: CHG-20261212-001
parent: delivery/milestones/M-platform-runtime.md#2-本阶段-chg-切片三阶段有序推进
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud", "wt-media-agent"]
risk: H
---

# CHG-20261212-001：账号级指标/评论同步重构、发稿控频与风控熔断、B站 BROWSER_UI 减负与反过度防御精简

## Change

落实经用户确认的四块改造，并在工程规范 [code-quality.md](../../../docs/standards/coding/code-quality.md) 中确立「反过度防御红线」：

1. **作品指标同步重构（Cloud + Agent + Web）**：
   - B 站指标数据源由匿名公开接口切换为创作者后台 `member.bilibili.com/x/web/archives`（走账号住宅代理 + Cookie，彻底修复 B 站刷新未绑定 Profile 泄露本机 IP 的问题），百家号维持 `/pcui/article/lists`，统一按账号整页（20 条/页）拉取。
   - TTL 与保底策略收敛至 Cloud `sconf.toml` 并由 Cloud 硬拦截：进作品页 `1h` TTL 自动触发过期账号排队；手动批量刷新 `5m` 冷却（前端弹窗提示同账号近期作品将一并更新 → 作品行内展示 `同步中…`，不加常驻顶条或按钮转圈）；后台保底 `6h ± 1h` 随机打散。
   - 单作品详情页手动刷新走直接同步拉取即时返回（不进异步队列）。
2. **评论管理与同步重构（Cloud + Agent + Web）**：
   - 彻底取消 7 天每 4 小时后台轮询；仅在进评论页（`15m` TTL）或手动同步（`3m` 冷却）时按账号拉第 1 页。
   - 批量同步兜底：先按账号拉第 1 页命中直接落库，仅对用户选中且不在第 1 页的旧作品按 `work_id` 串行补拉；单作品抽屉内手动点抓取走直接同步按 `work_id` 即时拉取。
   - 独立「评论管理」页改为按作品聚合列表 + 点击开右侧抽屉按需处理回复/置顶/删除；楼中楼维持平铺存 `work_comment`（`extra_json.parent_comment_id`）。
   - 数据库极简：删除 `comment_sync` 表；新增 `account_sync_state`（主键 `(media_account_id, sync_kind)`，含临时 `requested_work_ids_json` 用完即清）；`work` 表新增 `last_commented_at` 及索引。
3. **发布控频、日上限与风控熔断联动（Cloud + Agent）**：
   - B 站自动发稿默认切换为 `DIRECT_API`（`sconf.toml` / 配置保留随时切回 `BROWSER_UI` 的能力），百家号保持默认 `BROWSER_UI`。
   - 按账号维度控制发稿间隔（B 站 `20m ± 5m`、百家号 `15m ± 5m`）与单号日上限（初始 `5`），全部配置化在 `sconf.toml`。
   - 风控熔断联动：发布或同步命中 B 站 `603 / 137001 / 掉登录 / 验证码` 或百家号 `安全验证 / 20040001 / 封禁` 时，立即暂停该账号剩余排队发稿并暂停其 `account_sync_state`（指标与评论同步），待人工在有头比特窗口恢复并核验后解除。
4. **B 站 `BROWSER_UI` 减负与反过度防御精简（Agent + 规范）**：
   - 浏览器层拦截纯噪声域名（`data.bilibili.com`、`activity.hdslb.com`、`message.bilibili.com`、`cm.bilibili.com`、`api.bilibili.com/x/kv-frontend/`）；投稿页就绪超时放宽至 `180s` 并在微前端加载失败跳回 `/platform/` 时自动刷新重试 1 次。
   - 精简 `platforms/bilibili/dom/publish_page.py` 中的过度防御（移除封面 WebCrypto SHA-256 与 `<canvas>` 逐像素哈希、移除提交前 DOM 全字段二次反查 `_assert_form` 与 HTTP POST 全字段 `route.abort()` 三重拦截、收缩 `**/*` 路由范围且不再 abort 平台草稿保存），保留核心底线（账号 UID 核对、单次提交防重投、登录/验证码熔断、基础文件格式校验）。

### 按序执行任务

- [x] **Task 1 (`wt-media-workspace`)** — 更新 `docs/standards/coding/code-quality.md` 加入反过度防御红线，创建本 CHG。
- [x] **Task 2 (`wt-media-cloud`)** — 数据库迁移（删 `comment_sync`、建 `account_sync_state`、`work.last_commented_at`）、`sconf.toml` 配置、指标与评论账号级同步/TTL/失败退避/单作品直拉、发稿账号间隔/日上限/风控熔断联动。
- [x] **Task 3 (`wt-media-agent`)** — B 站创作者后台 `/x/web/archives` 账号整页指标、账号级评论同步与 `requested_work_ids` 补拉、单作品即时拉取接口、B 站默认 `DIRECT_API`、`BROWSER_UI` 噪声过滤/超时自愈与过度防御精简。
- [x] **Task 4 (`wt-media-cloud/web`)** — `WorkPage.vue` 批量刷新确认与行内同步状态 + 单作品即时刷新；`CommentsPage.vue` 重构为作品聚合列表 + 右侧抽屉按需处理与单作品即时抓取。
- [x] **Task 5 (验证)** — Go 全量单测、Web 前端单测（186 files / 1426 tests）、Agent Python 全量单测（1162 tests）全部通过，本地已应用迁移并完成 Cloud + Local Agent 真实环境联调验收。

## Done When

- [x] `comment_sync` 已彻底下线，仅存 `account_sync_state` 统一管理 `metrics|comments` 同步状态、失败退避与熔断暂停。
- [x] B 站指标走 `/x/web/archives` + 账号住宅代理，评论后台定时轮询已移除，发稿按账号控间隔/日上限 5/风控联动熔断全部可配置生效。
- [x] B 站 `BROWSER_UI` 噪声减负与过度防御精简落地，相关测试全绿。
- [x] `go test`、`npm test`、Python `unittest` 全量通过并完成本地环境迁移验收。

## Verification Record (2026-12-12)

- **Cloud Go**: `go test ./internal/... ./cmd/...` 全量通过，`go run ./cmd/config-check` 输出 `configuration valid`，`go build ./cmd/server` 编译通过。
- **Web Frontend**: `npm test` 通过 **186 / 186** 测试文件、**1426 / 1426** 用例。
- **Agent Python**: `python -m unittest discover` 通过 **1162 / 1162** 用例。
- **本地迁移与实机联调**:
  - `go run ./cmd/migrate` 成功应用 `20261212_141` 与 `20261212_142_account_sync_state_and_work_comment_agg`（总计 143/143）。
  - 重启 Cloud (`:8188`) 与 Local Agent (`:8765`) 后实测：
    - B 站账号 18、31 与百家号账号 21 按账号整页指标同步成功（`source=bilibili_creator_backend` / `baidu_creator_backend`，作品 21/26/35/36 实时写入最新播放与增量）且评论同步成功；
    - 批量刷新/评论同步重复触发由 Cloud 硬拦截返回 `cooldown_account_ids`；
    - 单作品即时同步（`POST /api/v1/work/35/metrics/refresh` 4.4s、`POST /api/v1/comment/works/35/sync-now` 6.4s）经 `DirectBroker` 同步返回 200；
    - 故障账号（百家号 19 `ProfileOperationBusy`）在 `TriggerPageEnter` 命中失败退避，列表轮询不再重复入队。
