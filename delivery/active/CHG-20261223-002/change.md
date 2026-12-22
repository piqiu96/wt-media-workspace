---
id: CHG-20261223-002
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud", "wt-media-agent", "wt-media-desktop"]
risk: M
---

# CHG-20261223-002：四仓契约 v2 升级与 Desktop 旧有头互动现场清理

## Change
### 1. 目标与硬边界
- **交付结果**：锁定 Cloud API / Cloud-Agent API 协议 v2 与 Local Agent 契约变更（解决 **P0-11 契约部分、P0-5 字段**），同步移除 Desktop `interaction_run.rs` 与本地回环 `/api/v1/interaction-run/*` 契约并刷新锁文件。**注意：本单至 CHG-007 统一发版，中途合 main 不部署。**
- **文件白名单**：
  - `wt-media-cloud/contracts/cloud-api/v1/{interaction-task,comment,comment-template,work,media-accounts}.openapi.yaml`
  - `wt-media-cloud/contracts/cloud-agent-api/v1/{interaction,work-metrics}.openapi.yaml`、`cloud-error-codes/v1/interaction.yaml`
  - `wt-media-agent/contracts/local-agent-api/v1/local-agent.openapi.yaml`、`local-error-codes/v1/interaction-run.yaml`
  - `wt-media-desktop/src-tauri/src/{commands/interaction_run.rs,commands/mod.rs,main.rs}`、`wt-media-desktop/contracts.lock.json`
  - `wt-media-workspace/config/contract-map.yaml`
- **明确不改**：暂不动业务代码实现（归 CHG-003~007）；严禁改动 `work/replication.js`、`shared/ui/BusinessStatus.vue`、`publish/repository/recovery.go` 及 `desktop/src-tauri/src/commands/{account,profile,publication_run}.rs`。
- **兼容策略**：`无兼容`（Cloud-Agent Claim 加 `protocol: "interaction.v2"` 版本门禁，旧 Agent 一律返回空）
- **DELETE LIST（`grep` 归零）**：`wt-media-agent/contracts/local-error-codes/v1/interaction-run.yaml`、`wt-media-desktop/src-tauri/src/commands/interaction_run.rs`；归零关键词（限 agent contracts 与 desktop 仓）：`/api/v1/interaction-run`、`local_interaction_scene`、`local_interaction_resume`、`interaction-run.yaml`
- **关联基线**：`docs/engineering/specs/spec-06-interaction.md`、`docs/engineering/specs/spec-05-works.md`

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：
  - `cloud-agent-api/v1/interaction.openapi.yaml`：Claim 请求必带 `protocol: "interaction.v2"`；Claim 返回加 `mode(execute|verify)`、`retry_generation`、`lease_until`、`exec_media_account_id`、`target_platform_comment_id`、`replace_existing`（换顶标记）；Report 加 `failure_type`(5类)、`still_auditing`、`already_pinned` 协议态、`window_stage(direct|browser)`（供 R3 无头刷新原地升级/释放同一条 `profile_use` 的 `window_slot`）与 `platform_extra`（回传 `uk`/`fav_folder_id`）；彻底移除 `/open`、`scene_closed`、`next`/`successor` 交接字段。
  - `cloud-agent-api/v1/work-metrics.openapi.yaml`：50 条批量回报支持 `platform_thread_id` 与精准下架码 `work_deleted`。
  - `cloud-api/v1/`：`interaction-task` 补双 Tab(`task_kind`)、暂停/恢复/终止剩余未决、按号重试/批量重试、人工三选一(`confirm_applied/retry/terminate`)、预计耗时预估与排队上限错误码、作品日志；`comment` 补批量置顶 3 筛选(`work_unpinned/commenter_scope/audit_status`)与评论人 `author_platform_uid`；`comment-template` 升级 3 类用途(`pin_guide/interact_comment/quick_reply`)、`lines[]` 与 AI 扩写接口；`work` 补 `POST /work/sync-switch`、快捷卡与互动态投影；`media-accounts` 补批量打标/去标与一键标受限接口。
- **UI 参考标杆 / 实现骨架**：无

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 1 (`wt-media-cloud`)：更新 `contracts/cloud-api/v1/` 与 `contracts/cloud-agent-api/v1/` 全部契约文件与修订号。
- [ ] Task 2 (`wt-media-agent`)：从 `local-agent.openapi.yaml` 移除 `/api/v1/interaction-run/*`，删除 `interaction-run.yaml`，跑 `.venv/bin/python -m unittest tests/test_contract_docs.py`。
- [ ] Task 3 (`wt-media-desktop` & `wt-media-workspace`)：删除 `commands/interaction_run.rs` 及 `mod.rs`/`main.rs` 注册项，同步 `contracts.lock.json` 与 `config/contract-map.yaml`；验证：`cd wt-media-desktop/src-tauri && cargo test` 与 `python3 scripts/verify/verify_m0_config.py`。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码）
- **doc-delta**：无
