---
id: CHG-20261202-001
parent: none
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-workspace"]
risk: H
---

# CHG-20261202-001: WT CHG 机制正确性修复与双任务验收

## Change

在现有 WT CHG 实现上完成必要的正确性修复，并通过单 CHG 完整交付与双 CHG 并行实测，确认当前 Codex + Worktree 工作方式可靠可用。优先修复启动时远端基线未主动刷新、依赖合入只检查本地 main 等已发现问题；同时核验多仓 Worktree、Session、执行锁、PR、恢复和清理路径。只修复实测或代码证据确认的问题，不重建调度平台，不扩大为全量架构重构。

本 CHG 仅修改 wt-media-workspace 的 WT 管理工具和对应测试。跨仓路径隔离通过临时 Git 测试仓库和受控的真实 Codex 双任务测试验证，不修改 Cloud、Agent、Desktop 业务代码。

## Done When

- [ ] `wt chg start` 在创建 Worktree 前，对所有受影响仓库刷新 `origin/main`，并将每个仓库实际使用的基线 SHA 固定到 Worktree Manifest；网络或认证失败时清晰停止，不静默使用过期引用。
- [ ] CHG 硬依赖检查以远端 `origin/main` 为准，确认归档记录中的合入 commit 已存在且是对应远端 main 的祖先；不以本地 main 单独作为通过依据。
- [ ] 现有多仓 Worktree 创建、路径映射、恢复、状态检查和清理的正常路径通过测试；发现的明确缺陷得到最小修复。低概率异常允许保留现场并输出可操作错误信息，不新增复杂自动恢复状态机。
- [ ] 单 CHG 在现有机制下完成 start、Codex Session、编码/测试、Review/Fix、PR、合入、归档和 Worktree 清理的完整演练；每个阶段有真实结果。
- [ ] 两个独立测试 CHG 可以同时使用各自 Workspace + Cloud Worktree 和独立 Codex CLI Session；代码、Git HEAD、Session、执行锁互不覆盖。
- [ ] 双任务测试中至少一个 Session 在执行后中断，并能在检查 Git 状态和执行结果后恢复原 Session；不丢失已写入代码。
- [ ] 现有自动化测试通过；新增测试针对本 CHG 修复的真实缺陷，不为低概率场景堆砌测试或抽象。
- [ ] 变更通过独立 Review，形成 PR 并合入 Workspace main；完成记录和必要证据更新。

## Constraints

- 保留现有 `scripts/wt.py`、`scripts/chg/`、`scripts/lib/` 结构；除非具体修改证明有必要，不做目录迁移。
- 暂不实现 Batch Scheduler、三任务以上调度、Quick Task 完整生命周期或 Merge-CHG 管理器。
- 暂不治理 Skill、全量文档和视觉规范；仅更新本 CHG 直接相关的说明。
- 不修改真实 Active CHG-20261126-130、CHG-20261129-132 的状态、Worktree 或运行环境。
- 不自动删除残留锁、dirty Worktree 或无法确认归属的 Git 数据；输出日志和人工处理建议即可。
- 不将 Codex 的文字回复作为验收证据；使用 Git 状态、测试退出码、Session 记录和 PR 状态。
