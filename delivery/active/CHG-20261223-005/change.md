---
id: CHG-20261223-005
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: ["CHG-20261223-003", "CHG-20261223-004"]
affected_repos: ["wt-media-agent"]
risk: H
---

# CHG-20261223-005：Agent 5+5 并发互动执行器重写与自可见核对

## Change
### 1. 目标与硬边界
- **交付结果**：重写 Agent 互动执行器与本地日志存储，落地按账号分派的 5+5 并发池、当场 5s 自可见核对、只读 `mode=verify`、`retry_generation` 防重屏障、心跳续租与本地 `local_env` 熔断（解决 **P0-4/5/6 与 P1-11**）。
- **文件白名单**：`wt-media-agent/src/wt_media_agent/runner/{interaction/,interaction.py,interaction_steps.py,interaction_human.py,comment_sync.py(新增，从 interaction.py 拆出评论同步循环)}`、`wt-media-agent/src/wt_media_agent/storage/{interaction.py,interaction_journal.py(可选拆新文件)}`、`wt-media-agent/src/wt_media_agent/clients/cloud/interaction.py`、`wt-media-agent/src/wt_media_agent/local_api/{interaction_run.py,server.py}`、`wt-media-agent/src/wt_media_agent/bootstrap/` 及对应 `tests/`。
- **明确不改**：严禁改动 `platforms/` 协议细节与 `ExecutionEngine`（已归 CHG-004）、`runner/publication*`、`local_api/publication_*`、`local_api/profile_operation.py`。
- **分层硬约束**：runner 只做调度（领单 → 写前登记 → `engine.run(...)` → 上报），**不得出现任何 R1 / R3 分支、拿 profile 锁、开窗或会话缓存读写**；互动与评论同步的所有平台调用都经过 `ExecutionEngine`。
- **兼容策略**：`无兼容`（Claim 强制传 `protocol: "interaction.v2"`；彻底移除旧有头现场与同窗交接）
- **DELETE LIST（`grep` 归零）**：`runner/interaction_human.py`、`local_api/interaction_run.py`；归零关键词（限 agent 仓）：`_park_human`、`_offer_next`、`handoff`、`interaction_human`、`interaction_run`、单槽 `'claim'` 键（改为 `claim:{platform}:{n}`）；`runner/interaction.py` 与 `runner/comment_sync.py` 中 `_run_api_first`、`_try_direct_api`、`_open_headless_api`、`from_environment`、`from_page`、`open_profile`、`session_cache`、`profile_operations` 归零。
- **关联基线**：`docs/engineering/specs/spec-06-interaction.md` §3~§6；`docs/engineering/specs/infra-platform-runtime.md` §2、§4

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：适配 Cloud-Agent API v2（`protocol="interaction.v2"`、`mode=execute|verify`、`retry_generation`、`lease_until`、`exec_media_account_id`、`target_platform_comment_id`、`replace_existing`、`window_stage`、`failure_type`、`still_auditing`、`already_pinned`、`platform_extra`）；放开 `interaction_steps.py` 百度 `like/favorite` 与 B 站 `favorite`，移除 `original_account=True` 写死。
- **UI 参考标杆**：无
- **实现骨架（原样执行，严禁偏离）**：
  ```text
  pool = {baidu: 5 workers, bilibili: 5 workers}；每个 worker 只用自己的日志槽 claim:{platform}:{n}
  claim(protocol=v2) -> 写前登记 intent(step, started_at) -> engine.run(action=like|favorite|comment|pin|...)
    |- 成功 -> running 上报（顺便续租 lease_until）
    |- ResultUncertain -> sleep 5s -> engine.run(action=verify_self_comment) -> completed / uncertain(needs_decision)
    `- 其他错误 -> 按 failure_type 上报（认证失效时的 R1 -> R3 刷新由引擎内部完成，runner 不感知）
  mode=verify -> 只调 engine.run(action=verify_self_comment)，不发任何写请求；retry_generation 没变大 -> 继续回报 uncertain
  置顶探测 -> engine.run(action=probe_audit)；评论同步 -> runner/comment_sync.py 调 engine.run(action=read_comments)
  ```
  - **核对 4 项匹配条件（缺一不可）**：发评号 uid 相同 + 内容完全一致 + `ctime >= intent_started_at - 30s` + `comment_id` 不在本系统已知集合；命中 0 条或 $\ge 2$ 条均转人工。
  - **本机异常（`local_env`）**：先判断是否为本机断网/大面积代理故障，确认属本机问题时由 Agent 本地停止领取并上报 Agent 状态（**不再上报账号类失败，防误熔断账号**），不改 Cloud 主单；恢复后自动继续。恢复逻辑逐条处理，严禁「卡一条停全部」。

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 1 (`wt-media-agent`)：移除 `interaction_human.py`、`local_api/interaction_run.py` 及路由注册；改造 `storage/interaction.py` 按 `claim:{platform}:{n}` 分槽并存 `intent.started_at` 与 `retry_generation`。
- [ ] Task 2 (`wt-media-agent`)：新写替换 `runner/interaction.py`（5+5 并发池、当场 5s 核对、`mode=verify`、心跳续租、置顶只读探测合并与 `still_auditing/already_pinned`、`local_env` 本地熔断）并更新 `clients/cloud/interaction.py` 与 `interaction_steps.py`；跑 `.venv/bin/python -m unittest discover -s tests -p "test_*interaction*.py"`。
- [ ] Task 3（**联调冒烟门禁，CHG-007 阶段 2 前置**）：与 CHG-003/004/006 合并后，实跑 `delivery/milestones/M-works-interaction-v1.md#2-联调冒烟门禁` 全部 **11 项场景**（10 路 3000 明细 0 死锁、发稿抢槽优先、写瞬间 kill Agent 0 重复评论、写断连 5s 核对防错认、人工重试代数+冷静期、双置顶并发、审核中同步不误删、删评与 Report 并发 0 死锁、`-102` 熔断、旧 Agent 拦截、延时补拉不受冷却）。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码 + 11 项冒烟证据）
- **doc-delta**：无
