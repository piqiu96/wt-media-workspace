---
id: CHG-20261208-004
parent: delivery/milestones/M-operations-loop.md#爆款复刻
status: VERIFYING
depends_on: ["CHG-20261208-001", "CHG-20261208-002"]
affected_repos: ["wt-media-cloud", "wt-media-workspace", "wt-media-desktop"]
risk: M
---

# CHG-20261208-004：爆款复刻任务（双模式一次配齐与跨模块编排）

## Change

依据 [PRD 第七章 §7.3 复刻任务](../../../docs/product/modules/works.md#73-复刻任务作品管理--复刻任务) 与 [作品管理工程设计 §4](../../../docs/engineering/specs/works.md#4-复刻任务跨模块编排状态机)，在 `wt-media-cloud` 建设 `作品管理 / 复刻任务`（后端扩展 `internal/modules/work/` 跨模块编排 + 共用 Vue 正式页面）。

### 范围清单

1. **数据库与编排状态机**：
   - 新建 `work_replication_task`（主控单）与 `work_replication_item`（明细行，映射账号 ↔ 合成任务 ↔ 成片 ↔ 发布任务）；
   - 实现阶段前缀对称状态机：`pending → material_preparing / material_failed → composing / compose_partial → publish_ready → publishing → completed / partial_completed / failed / cancelled`；
   - 跨模块严格通过 `discovery / production / publish` Service 编排：内部爆款优先复用原素材（过期重抓/支持补传）、外部链接抓取入素材 → 批量合成去重 → 自动调用 AI 微调文案与封面渲染并组装带「软预占」的关联发布批次 → 停在 `publish_ready`；
   - 实现缺量单独重试失败明细行、「降量发布」（剔除失败行保留原目标数）及关联发布批次终态聚合（`completed / partial_completed / failed` + 进行中 `has_exception` 角标）。
2. **共用 Vue 正式页面**：
   - `作品管理 / 作品列表` 与详情接入「发起复刻」（自动带出原爆款素材/类目/标题与封面风格，同平台自动排除原发布账号）；
   - 新增 `作品管理 / 复刻任务` 列表与详情页：支持「新增」外部链接复刻、穿透计数（`目标 / 合成 / 公开`）、详情内直接预览成片/AI 标题/封面缩略图并一键「发布」或点「编辑」跳关联发布批次，发布中点「去处理」跳关联发布批次/任务（返回保留位置）。

## Done When

- [x] `work_replication_task / item` 迁移、双模式创建、状态机推进、缺量重试/降量发布及终态收敛通过 Go 单测及隔离 MySQL 跨模块集成测试；
- [x] 共用 Vue `复刻任务` 列表/详情与作品入口完成，按钮词典严格对齐前端规范；
- [x] Cloud `go test ./...`、Web 全量单测（`npm test`）、`npm run build` 及本地无头浏览器走查全部通过；
- [x] 验证证据回写本单后推进至 `VERIFYING` 待人工 Review（不合并 `main`）。

## 验证记录

- Cloud 与 Desktop 共用 `/work-replication`。从爆款作品打开时带入来源、类目与参考标题，并在同平台排除原账号。Desktop 仓同步更新 Cloud API 消费锁，Cloud-Agent 与 Local Agent 契约沿用原版本。
- Work 逐行保留成功的发布候选及封面引用。单行重试跳过其他失败行，降量保留原 `target_count`。身份查询暂时失败、合成重试结果不明或发布批次创建结果不明时，保留原操作和请求键。发布确认锁定已审阅的批次版本，关联批次编辑后同步预览。受保护封面由已授权的详情读取生成临时链接，按图片内容版本刷新，临时授权更新不打断进行中的图片请求，失败后可用最新授权加载。
- 隔离 MySQL 验证了迁移 136/137 及重复执行、Work 租约和请求重放、素材导入去重、合成按行重试、发布软预占及切换正式占用、封面引用交接、账号身份变动拒绝、旧版本发布确认拒绝，以及预约与缺少作品记录的任务不计入公开数。
- `go test ./...`、`go build ./...`、24 项契约测试和 OpenAPI 3.1 校验通过。Web 全量 1,350 项、默认与双端生产构建，以及 6 条受控 Chromium 流程通过。Chromium 使用正式 Cloud 路由记录和模拟接口，覆盖两个创建入口、原账号排除、请求丢失重放、失败行重试、降量、人工放行、关联导航、补传素材、封面授权续期和原位更换。
- Workspace `make check` 通过，`make test` 运行 198 项，1 项跳过。隔离数据库和浏览器分别验证后端事务、页面交互与回读。真实账号的素材抓取、AI 和平台公开链路留待人工真机复核。
- 本地 `feat/operations-loop` 提交：Cloud `f7fd7e242a1b74ccf2508fb11db58017d21ba234` 与 `c17672e691d1b1f6e3a7f10aff31d23d401dbad0`，Desktop `7d38484`。

### 2026-12-08 打包桌面走查

新版 macOS DMG 可打开复刻任务列表及外部链接创建表单，空表提交停在字段校验。真实素材抓取、合成、发布交接和公开回读尚待验收。 安装包 `0.1.0-local.7d3848453a`，前端 `0.1.0+c17672e`，Agent 源 `6ae6141`。

回环隔离 MySQL 复跑 `TestLiveReplicationDraftAndWorkerFence` 和 `TestReplicationBatchLiveReservationRaceAndStart`，覆盖旧执行者写入拒绝、复刻草稿与批次软预占并发切换。

用 `operator01` 的真实本地策略、账号和模板，创建外部模式草稿 1。通过 Cloud 读回 `pending`、任务名称、单个目标和版本，取消后读回 `cancelled`。该草稿使用测试链接，素材下载、合成和发布保留在受控测试覆盖范围。

### 2026-12-09 审查返工与 UI 门禁

- 复刻编辑在版本冲突后回读整份草稿。选模板、保存、启动和渲染使用同一份封面比例规则。降量发布按详情中的有效候选判断，保留原目标。到发布批次处理后，返回恢复复刻筛选、分页和滚动位置。
- 作品筛选使用已开放平台配置，列表默认每页 10 条。刷新结果分别显示实际入队和跳过数量，详情用共享标签表单及自适应趋势图。复刻上传表单和操作区对齐共用组件。
- `WT_MEDIA_TEST_LIVE_DB=1` 隔离测试通过同平台占用竞争、账号换绑拒绝、封面校验和锁定草稿。旧发布竞态测试的封面改用平台真实最小尺寸。作品及复刻受控 Chromium 走查使用隔离接口，含窄屏趋势和上传弹窗，截图保存到 `/tmp/wt-walkthrough/`。
- Cloud `0ae343d` 的复刻浏览器 11 项退出 0。Agent `bd80f23` 收紧百家号作品下架判定，仅采用身份精确匹配的明确删除结果。Desktop `76a9c7b` 将 Cloud API 消费锁对齐 `v1@2026.12.09.1`，`bash scripts/test.sh` 退出 0。
