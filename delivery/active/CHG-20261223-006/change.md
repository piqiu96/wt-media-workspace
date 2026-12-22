---
id: CHG-20261223-006
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: ["CHG-20261223-003"]
affected_repos: ["wt-media-cloud"]
risk: M
---

# CHG-20261223-006：Cloud 外围业务改造（评论/模板组/账号标签与受限/作品稀疏3档）

## Change
### 1. 目标与硬边界
- **交付结果**：完成评论同步闭环与批量置顶 3 筛选、评论模板组与一键 AI 扩写、账号批量打标与一键受限、作品稀疏 3 档与同步开关，并删除两处进页自动抓（解决 **P0-7/10 与 P1-12~15**）。
- **文件白名单**：`wt-media-cloud/internal/modules/interaction/{sync.go,result_projection.go,comments_*,template_*}`、`wt-media-cloud/internal/shared/syncstate/`、`wt-media-cloud/internal/modules/work/{handler.go,metrics_handler.go,model/*,repository/{work.go,metrics.go,schedule.go,trend.go},service/{work.go,metrics.go,interaction_projection.go}}`、`wt-media-cloud/internal/modules/mediaaccount/`。
- **明确不改**：严禁触碰 CHG-003 执行内核（`interaction/{task*,claim_request.go}`）、`publish/repository/recovery.go`、`work/replication*`、`web/src/` 前端文件。
- **兼容策略**：`无兼容`
- **DELETE LIST（`grep` 归零）**：`work/repository/work.go` 与 `interaction/comments_repository.go` 中 `TriggerPageEnter` 调用点、`work/repository/schedule.go` 旧 6 档加密（30m/1h/3h/6h）、`interaction/sync.go` 注释「评论同步不设 next_due_at」。
- **关联基线**：`docs/engineering/specs/spec-05-works.md` §3、`docs/engineering/specs/spec-06-interaction.md` §2、§3.7、`docs/engineering/specs/spec-01-social-accounts.md` §2.2

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：
  - **同步闭环**：`syncstate` 新增 `TriggerEvent(due=now+delay)`（绕过 5m 手动冷却与 15m 发稿冷却，`next_due_at=LEAST(原值,新值)`，`mergeWorkIDs` 超 200 条**保留最新**）；`sync.go` 评论同步开启 `allowDueIdle=true` 走稀疏 3 档、每次仅拉**到期作品 + requested 作品**（不盲拉最近 100 条）、不再置 `next_due_at=nil`、全量标删排除 `audit_status='auditing'`（超 24h 转 `rejected`，公开出现翻 `approved`）、回填评论人 `author_platform_uid` 与我方 `commenter_media_account_id`；`result_projection.go` 写入发评号归属、`audit_status='auditing'` 并调用 `TriggerEvent` 安排延时补拉。
  - **评论管理**：`GET /comment` 补批量置顶 3 筛选（`work_unpinned`、`commenter_scope` 我方账号/标签组、`audit_status`）；**删评联动与评论次数返还（`comment_refunded=1`）仅由本系统删评动作触发**；评论次数上限按互动明细（成功 + 排队中 − `comment_refunded`）计数。
  - **评论模板组**：原地复用 `comment_template`（`pin_guide/interact_comment/quick_reply`），支持多行 `lines[]` 返回、管理员归属返回真实团队名，复用现网 `generateJSON` 补一键 `AI 生成/扩写` 接口。
  - **账号增强**：新增列表批量打标/去标、一键标受限（写 `platform_login_status='restricted'`）接口；`check/result` 检查通过时经 interaction Service 清除可恢复熔断 `fuse_type`（`account_banned` 不清）并调 `syncstate.ResumeAccount` 恢复采集，不自动重试失败明细；更新 `media_accounts.platform_extra_json` 必用 `JSON_SET` 原子写防并发覆盖。
  - **作品管理**：移除两处 `TriggerPageEnter`（仅详情遇未采集静默补 1 次）；`schedule.go` 改稀疏 3 档（`0~24h` 4h / `1~7d` 每天 1~2 次 / `7~14d` 3 标签全延长或 `sync_resume_until` 有效）；新增 `POST /work/sync-switch`（恢复续采 7 天）；回填百度 `platform_thread_id`；快捷卡统计支持 `未置顶 / 高潜爆款 / 需处理（不含已下架，含账号异常汇总）`；趋势去掉 `1h`。
- **UI 参考标杆 / 实现骨架**：无

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 1 (`wt-media-cloud`)：改造 `syncstate`（`TriggerEvent` + 截断保留最新）、`work`（去 `TriggerPageEnter`、稀疏 3 档、`sync-switch`、快捷卡与互动态投影）及 `mediaaccount`（批量打标、一键受限、`JSON_SET` 写扩展）。
- [ ] Task 2 (`wt-media-cloud`)：改造 `interaction/{sync.go,result_projection.go,comments_*,template_*}`（评论稀疏 3 档、审核中不误删、批量置顶 3 筛选、模板组 + AI 扩写）；实跑 `go test ./internal/shared/syncstate/... ./internal/modules/work/... ./internal/modules/mediaaccount/... ./internal/modules/interaction/...`。
- [ ] Task 3（**联调冒烟门禁，CHG-007 阶段 2 前置**）：与 CHG-003/004/005 合并后，按 `delivery/milestones/M-works-interaction-v1.md#2-联调冒烟门禁` 实跑通过全部 **11 项场景**（重点验证场景 7 审核中不误删、场景 8 删评并发 0 死锁、场景 11 `TriggerEvent` 不受冷却）。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码 + 11 项冒烟证据）
- **doc-delta**：无
