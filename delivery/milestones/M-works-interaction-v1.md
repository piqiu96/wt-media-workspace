# M-works-interaction-v1：作品管理 + 互动任务（第 1 批）

> **阶段状态**：`IN_PROGRESS` ｜ **发版策略**：`CHG-20261223-002 ~ 007` 统一一次发版，中途可合入 `main` 但禁止部署线上；`CHG-20261223-001` 独立无依赖可先合。
> **关联基线**：[prd-06-interaction.md](../../docs/product/modules/prd-06-interaction.md)、[prd-05-works.md](../../docs/product/modules/prd-05-works.md)、[prd-04-publishing.md](../../docs/product/modules/prd-04-publishing.md)、[prd-01-account.md](../../docs/product/modules/prd-01-account.md)、[spec-06-interaction.md](../../docs/engineering/specs/spec-06-interaction.md)、[spec-05-works.md](../../docs/engineering/specs/spec-05-works.md)、[spec-01-social-accounts.md](../../docs/engineering/specs/spec-01-social-accounts.md)。

## 1. 切片看板与依赖顺序

> **防返工推荐顺序（方案 A）**：`CHG-002` 契约定稿后，先做 `CHG-007 阶段 1`（前端 Mock 视觉过审）并行 `CHG-004`（Agent 平台协议修补）；页面与交互拍板后再动 `CHG-003`（Cloud 执行内核），避免页面改动引发后端返工。

```mermaid
flowchart LR
    C1["CHG-20261223-001 清旧原型"]
    C2["CHG-20261223-002 契约v2 + Desktop清理"] --> C7a["CHG-20261223-007 阶段1 前端Mock过审"]
    C2 --> C4["CHG-20261223-004 Agent统一执行引擎+协议修补"]
    C7a --> C3["CHG-20261223-003 Cloud内核重写+迁移"]
    C3 --> C5["CHG-20261223-005 Agent执行器重写"]
    C4 --> C5
    C3 --> C6["CHG-20261223-006 Cloud外围改造"]
    C5 --> G{"11项联调冒烟门禁"}
    C6 --> G
    C7a --> C7b["CHG-20261223-007 阶段2 切真接口+删Mock"]
    G --> C7b
```

| 切片 ID | 仓库 | 风险 | 状态 | 解决评审项 |
| :--- | :--- | :---: | :---: | :--- |
| [CHG-20261223-001](../active/CHG-20261223-001/change.md) | `cloud/web` | L | IMPLEMENTING | 前置清旧原型 + 活画廊收口 |
| [CHG-20261223-002](../active/CHG-20261223-002/change.md) | `workspace / cloud / agent / desktop` | M | IMPLEMENTING | P0-11（契约）、P0-5（字段）、文档 P0-2（`replace_existing`） |
| [CHG-20261223-003](../active/CHG-20261223-003/change.md) | `cloud` (Go) | **H** | IMPLEMENTING | P0-1/2/3/8/9/12/13，文档 P0-1/2，P1-1~7/10 |
| [CHG-20261223-004](../active/CHG-20261223-004/change.md) | `agent` (`platforms/`、`bitbrowser/`) | **H** | IMPLEMENTING | P1-9，统一执行引擎 `ExecutionEngine` + 双平台协议修复与矩阵 R1（发布链路不接入，留 Backlog TODO） |
| [CHG-20261223-005](../active/CHG-20261223-005/change.md) | `agent` (`runner/`、`storage/`) | **H** | IMPLEMENTING | P0-4/5/6，P1-11 |
| [CHG-20261223-006](../active/CHG-20261223-006/change.md) | `cloud` (Go) | M | IMPLEMENTING | P0-7/10，P1-12~15 |
| [CHG-20261223-007](../active/CHG-20261223-007/change.md) | `cloud/web` | M | IMPLEMENTING | P1-16/17，视觉门禁与全页闭环 |

## 2. 联调冒烟门禁

> `CHG-20261223-003/004/005/006` 合并后、`CHG-20261223-007` 阶段 2 之前必须 100% 实跑通过：

| # | 冒烟场景 | 硬通过标准 |
| :---: | :--- | :--- |
| 1 | 10 路并发领取同 1 个 3000 明细批量任务持续 10 分钟 | 0 死锁（`SHOW ENGINE INNODB STATUS`），同号永不同时执行且间隔 ≥ 5s |
| 2 | 互动 10 路跑满时提交发稿任务 | 发稿拿到窗口槽且优先执行（R1 `window_slot=0` 不挤槽） |
| 3 | 写请求发出瞬间 kill Agent | 租约过期转 `uncertain(verifying)` → `mode=verify`，平台 **0 重复评论** |
| 4 | 模拟写断连（代理断开） | 5s 当场核对给正确结论；同号同作品第 2 条不误认第 1 条 |
| 5 | 人工重试 `uncertain` 明细 | 冷静期内禁重试；过冷静期 `retry_generation + 1` 后才重跑 |
| 6 | 两任务置顶同作品同时到点 | 仅 1 个成功，另 1 个转 `terminated`（`already_pinned_skip`，中性不降级） |
| 7 | 矩阵评论审核中时作者号全量同步 | 评论不被标删，置顶不作废，过审后正常置顶 |
| 8 | 删评联动与另一任务 Report 并发 | 0 死锁，对方主单 2s 内经 `summary_dirty` 完成重算 |
| 9 | 账号触发 B 站 `-102` | 跨任务熔断，异步任务将 `queued` 转 `failed` 且 `summary_dirty` 刷新，弹窗禁重登 |
| 10 | 旧版 Agent（不带 `interaction.v2`）领取 | 返回空结果，前端提示升级客户端 |
| 11 | 发评完成后等待延时补拉 | `TriggerEvent` 触发补拉，不受 5 分钟手动冷却与发稿冷却拦截 |
