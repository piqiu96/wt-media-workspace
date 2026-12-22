---
id: CHG-20261223-003
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: ["CHG-20261223-002"]
affected_repos: ["wt-media-cloud"]
risk: H
---

# CHG-20261223-003：Cloud 互动执行内核重写与前向迁移

## Change
### 1. 目标与硬边界
- **交付结果**：完成全量前向迁移与 Cloud 互动执行内核重写（领取/上报/租约/熔断/8态+7态汇总/生成期加锁查重/置顶依赖推进/R1 `window_slot=0`），一次性解决 **P0-1/2/3/8/9/12/13 与 P1-1~7/10**。**（防返工顺序：建议在 `CHG-20261223-007` 阶段 1 视觉签收后再开工；`CHG-004` 可提前并行）**
- **文件白名单**：`wt-media-cloud/migrations/`（新增 1 份迁移）、`wt-media-cloud/internal/modules/interaction/{model,repository,service,handler}/`（新分层内核）、`wt-media-cloud/internal/modules/interaction/{task*,claim_request.go,open_scene.go,target.go,audit.go,execution_live_test.go}`、`wt-media-cloud/internal/modules/publish/repository/{interaction_profile.go,profile_admission.go}`、`wt-media-cloud/internal/modules/publish/service/interaction_profile.go`、`wt-media-cloud/internal/jobs/`、`wt-media-cloud/internal/scheduler/`、`wt-media-cloud/internal/bootstrap/`、`wt-media-cloud/internal/config/`。
- **明确不改**：严禁触碰 `internal/modules/publish/repository/recovery.go`、`web/src/modules/work/replication.js`、`web/src/shared/ui/BusinessStatus.vue`、`interaction/{sync.go,comments_*,template_*}`（归 CHG-006）。
- **兼容策略**：`无兼容`（迁移 SQL 归一化 `cancelled/abandoned->terminated`、`awaiting_human->failed`、`running->uncertain`，释旧 `interaction/comment_sync` 的 `publication_profile_use` 并清 `profile_use_id/lease_token` 与 `interaction_claim_request`；回填 `interaction_account_state`）
- **DELETE LIST（`grep` 限 `internal/modules/interaction/` 归零）**：`open_scene.go`、旧 `execution_live_test.go`；归零关键词：`grantHandoff`、`recoverHandoff`、`successor_item_id`、`scene_closed`、`statusHuman`、`awaiting_human`、`cancelled`、`abandoned`
- **关联基线**：`docs/engineering/specs/spec-06-interaction.md` §2~§4、§6；`docs/engineering/specs/spec-04-publishing.md` §2.4

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：新建 `interaction_account_state`、`interaction_task_category`；`interaction_task`（去 `interval_seconds`，补 `summary_dirty` 与各状态计数）/`interaction_task_item`（补 `operator_id/team_id/platform/priority/exec_media_account_id/exec_platform_uid/action_mask/comment_count/comment_refunded/lease_until/retry_generation/deadline_at`，删 `successor_item_id`，补 `(work_id, item_kind, status)` 等 6 类索引）/`work_comment`/`work`/`media_accounts`/`comment_template`（先删旧 CHECK 再改数据再加新 CHECK）全量补列建索引；改 `publication_profile_use` CHECK 放行 `kind='interaction' AND window_slot=0` 且 `active_main_id/active_profile_id` 含 `OR kind='interaction'`（`active_window_slot` 保持 `>0`，支持 R3 无头刷新原地升级/降回同一行 `window_slot`）。
- **UI 参考标杆**：无
- **实现骨架（严禁偏离）**：
  - **Claim（单条 SQL，不做 savepoint 循环，不锁主单；建任务必 `INSERT IGNORE` 账号状态行，建任务与 Claim 均排除受限 `restricted` 账号）**：
    `SELECT i.id, i.status, s.exec_media_account_id FROM interaction_task_item i JOIN interaction_account_state s ON s.exec_media_account_id=i.exec_media_account_id JOIN interaction_task t ON t.id=i.task_id WHERE i.operator_id=? AND i.platform IN ? AND ((i.status='queued' AND (i.not_before IS NULL OR i.not_before<=NOW(6)) AND COALESCE(i.sub_reason,'')<>'waiting_parent') OR (i.status='uncertain' AND i.sub_reason='verifying' AND i.verify_after<=NOW(6))) AND t.is_paused=0 AND s.fuse_type IS NULL AND s.lease_item_id IS NULL AND (s.next_available_at IS NULL OR s.next_available_at<=NOW(6)) ORDER BY i.priority, COALESCE(i.not_before, i.verify_after), i.id LIMIT 1 FOR UPDATE OF i, s SKIP LOCKED` → 置顶锁 `work` 行校验无 running 置顶（透传 `replace_existing`） → `ReserveInteractionProfile(window_slot=0)` → 更 `s.lease_item_id/lease_until` 与 `i.status='running'/lease_until`（原 `queued` 派 `mode=execute`，原 `uncertain` 派 `mode=verify`） → 无锁条件 `UPDATE interaction_task SET status='running' WHERE id=? AND status='queued'`。
  - **租约清扫（30s）**：过期 `running`（`window_slot=0`）一律转 `uncertain(sub_reason='verifying', verify_after=now)`（绝不回 `queued`），释 `profile_use`、清 `s.lease_item_id`、标 `summary_dirty=1`。
  - **Report & 全局锁序**：严格按 `明细→账号状态→作品→评论→profile_use→主单` 拿锁；`running` 上报续租并按 `window_stage` 原地升级/释放 `window_slot`；完结写 `s.next_available_at=now+抖动间隔`、释 `lease_item_id`；`failure_type` 熔断只写 `s.fuse_type`；父评论完同事务写置顶 `target_comment_id/target_platform_comment_id` + `waiting_audit/not_before=+10s/deadline_at=+15m`；本系统删评成功给原评论明细标 `comment_refunded=1`，并只改对方待执置顶/回复明细 + 标 `summary_dirty=1`；本事务内用 `GROUP BY` 按 `spec-06 §3.6` 真值表汇总本任务（「已有置顶，跳过」为中性不降级，重开清 `finished_at`）。
  - **异步后台（1~2s）与操作边界**：① 扫描熔断账号按 `task_id` 升序将 `queued` 明细转 `failed` 并标 `summary_dirty=1`（**每批处理前重读 `fuse_type`，已解除即停手**）；② 按 `id` 升序重算 `summary_dirty=1` 主单；③ 终止/过期清扫仅动 `pending/queued`（过期额外排除 `waiting_parent/waiting_audit`），`终止剩余未决` 仅动 `failed` 与 `uncertain(needs_decision)`，单条 `撤销排队` 仅动 `queued`。

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 1 (`wt-media-cloud`)：编写并实跑 1 份前向迁移 SQL（含全表变更、索引、旧锁释放、状态归一化、`publication_profile_use` 约束与生成列更新、`comment_template` CHECK 变更与 `interaction_account_state` 回填）。
- [ ] Task 2 (`wt-media-cloud`)：改造 `publish/repository/{interaction_profile.go,profile_admission.go}` 支持 R1 `window_slot=0` 与同 Profile 互斥。
- [ ] Task 3 (`wt-media-cloud`)：新写替换 `interaction/{task_agent.go,claim_request.go}` 与 `task.go` 汇总/暂停/终止/人工三选一(`retry_generation+1` + 冷静期)/生成期锁作品防重；挂载租约清扫、异步熔断清队、脏汇总与过期清扫 Job；实跑 `go test ./internal/modules/interaction/... ./internal/modules/publish/...` 及 10 路并发 Claim 无死锁单测。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码）
- **doc-delta**：无
