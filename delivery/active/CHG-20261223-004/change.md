---
id: CHG-20261223-004
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: ["CHG-20261223-002"]
affected_repos: ["wt-media-agent"]
risk: H
---

# CHG-20261223-004：Agent 统一执行引擎落地、双平台 R1 协议修复、矩阵补齐与 54345 防 429

## Change
### 1. 目标与硬边界
- **交付结果**：按 `infra-platform-runtime.md` 在 `platforms/core/execution.py` 落地**统一执行引擎 `ExecutionEngine`**，互动、评论同步、作品指标三类能力的 R1 / R3 选择与降级只走引擎；修复百度 3 处现网协议 Bug 并接入前台矩阵 R1，补齐 B 站 `mode=2` / `-102` / 点赞收藏预查 / 默认收藏夹 ID / 50 条批量指标与精准删稿，同时落地比特浏览器全局令牌桶 + 环境缓存（解决 **P1-9 及评审包 §4**）。
- **文件白名单**：`wt-media-agent/src/wt_media_agent/platforms/baidu/{api.py,interaction.py,metrics.py,rules.py,manifest.py}`、`wt-media-agent/src/wt_media_agent/platforms/bilibili/{api.py,interaction.py,metrics.py,rules.py,manifest.py}`、`wt-media-agent/src/wt_media_agent/platforms/core/{execution.py,contracts.py,api_client.py,errors.py,__init__.py}`、`wt-media-agent/src/wt_media_agent/drivers/browser/bitbrowser/{client.py,throttle.py(可选新增)}`、`wt-media-agent/src/wt_media_agent/runner/work_metrics.py`、`wt-media-agent/src/wt_media_agent/bootstrap/app.py`（仅引擎与指标采集器装配）及对应 `tests/`；`platforms/bilibili/publisher.py` **只允许在模式选择处加 1 行** `# TODO(execution-engine): 发布链路迁移至 ExecutionEngine，见 ROADMAP Backlog`，不改任何逻辑。
- **明确不改**：暂不动 `runner/interaction.py` 与 `storage/interaction.py`（归 CHG-005）；**发布链路不接入引擎**（`platforms/*/publisher.py`、`direct_publisher.py`、`runner/publication*` 逻辑不改）；严禁跨平台导入或在 `platforms/` 下直连 Cloud、直接 import `storage/`。
- **兼容策略**：`无兼容`
- **DELETE LIST（`grep` 归零）**：百度旧 `COMMENT_TOP_PATH = "/pcui/comment/top"`、百度置顶状态旧读法 `is_top` / `is_pinned`；B 站 `wbi/main` 中 `"mode": 3`；`platforms/core/execution.py` 中旧 `run_api_first`；`platforms/baidu/`、`platforms/bilibili/` 下（`publisher.py`、`direct_publisher.py` 除外）`profile_operations`、`ProfileReadSession`、`scan_profiles`、`open_profile`、`read_request_environment`、`session_cache` 归零。
- **关联基线**：`docs/engineering/specs/infra-platform-runtime.md` §2、§4；`docs/engineering/specs/spec-06-interaction.md` §5；`docs/engineering/specs/spec-05-works.md` §3.1

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：
  - **百度**：① 置顶改 `/pcui/comment/authorFavor`（`favor_type=1/0`）；② 创作者写接口补 `POST /pcui/home/dealtoken` 获取并刷新 JWT `token` 头；③ 置顶态改读 `favor=="1"` / `author_favor=="1"`；④ 新增前台矩阵 R1（`ext.baidu.com/api/comment/v1/comment/addreply`、`delreply`、`like/receive` 带 `sv_`、`mbd.baidu.com/newspage/api/favourite` 带 `sv_`，严禁发取消参数），回执带 `uk`；⑤ 新增自可见核对（`ext.baidu.com/api/comment/v2/comment/list` 查 `is_self:"1"`）与 `window.jsonData` 点赞/收藏预查；⑥ 批量指标 `pageSize=50` 带 `thread_id`，删稿认 `auditinfodetail data:null` / `window.jsonData=null`。
  - **B 站**：① `wbi/main` 必传 `mode=2`，评论行透出 `author_platform_uid=mid`；② 新增点赞预查 `/x/web-interface/archive/has/like`、收藏预查 `/x/v2/fav/video/favoured`、默认收藏夹拉取 `/x/v3/fav/folder/created/list-all`；③ `code=-102` 映射为 `account_banned` 不可恢复熔断异常；④ 批量指标 `ps=50`，删稿/私密认 `/x/web-interface/view` `-404/62002/62004`。
  - **置顶探测**：两平台探测评论过审接口顺手返回作品当前是否已有置顶（供 `already_pinned` 判断；当 `replace_existing=True` 时已有置顶仍照常执行替换置顶），并支持同作者号多作品合并批量探测。
  - **传输与防 429**：`DirectHttpTransport` 仅对 GET 只读/预查加 1~2 次退避重试（抗 `curl 97`），写操作禁重试；`BitBrowserClient._post` 挂全局令牌桶 + 按 profile 缓存请求环境（改代理清缓存），仅读接口遇 429 退避重试。
- **UI 参考标杆**：无
- **实现骨架（统一执行引擎，原样执行）**：
  ```text
  分层：runner 只调度 -> platforms/core.ExecutionEngine 选模式与降级 -> platforms/<平台> 原子动作（只写一次，不感知传输）
  engine.run(platform, capability, action, target, ctx):
    modes = manifest.default_modes[capability]          # manifest 真正生效
    with ctx.profile_lock(profile):                     # 依赖由 bootstrap 注入 ctx，引擎不 import storage/
      try:   return adapter.<action>(ctx.direct_api(会话缓存 + 账号代理), target)        # R1
      except AuthRefreshable(写请求未发出) 且 BROWSER_API ∈ modes:
             page = ctx.open_headless(经 54345 令牌桶，升级同一条 profile_use 窗口槽)
             r = adapter.<action>(ctx.page_api(page), target); ctx.refresh_session(page); return r  # R3
      # ResultUncertain / 风控 / AccountBanned / WorkUnavailable：原样上抛，引擎绝不重试
  ```
  - 平台包职责只剩两件：按动作提供原子调用（`like / favorite / comment / delete / pin / read_comments / verify_self_comment / probe_audit / collect_metrics` 等）+ 错误打标签（`auth_refreshable / result_uncertain / account_banned / work_unavailable`）。
  - 百度、B 站指标采集器保持 `collectors` 调用签名不变，内部改为调用引擎。

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 0 (`wt-media-agent`)：落地 `ExecutionEngine` 与 bootstrap 注入的执行上下文，替换 `run_api_first`；百度与 B 站指标采集删掉自带的拿锁 / 读环境 / 读会话缓存 / 扫窗 / 开窗 / 回退，统一改调引擎（`runner/work_metrics.py` 只保留调度）；`platforms/bilibili/publisher.py` 留 1 行 `TODO(execution-engine)`；加单测锁住「写请求发出后绝不降级」与「manifest 未声明的模式不会被尝试」。
- [ ] Task 1 (`wt-media-agent`)：升级 `DirectHttpTransport` 只读重试与 `BitBrowserClient._post` 全局令牌桶 + 请求环境缓存。
- [ ] Task 2 (`wt-media-agent`)：修复百度 3 处协议 Bug、接入前台矩阵 R1、自可见核对、50 条指标含 `thread_id` 与精准删稿；删净旧 `/pcui/comment/top` 与 `is_top/is_pinned`。
- [ ] Task 3 (`wt-media-agent`)：补齐 B 站 `mode=2`、`mid`、预查、默认收藏夹 ID、`-102` 封停码、50 条指标与精准删稿；加单测锁住点赞/收藏绝不发取消参数；实跑 `.venv/bin/python -m unittest discover -s tests -p "test_*baidu*.py"` 及 B 站/bitbrowser 单测。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码）
- **doc-delta**：无
