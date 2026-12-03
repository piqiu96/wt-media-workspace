---
id: CHG-20261202-001
parent: none
status: DONE
depends_on: []
affected_repos: ["wt-media-workspace"]
risk: H
merge_commits: {"wt-media-workspace": "28bcc2fff938b76a114d7f7e3e51f0fcfb5c056b"}
---

# CHG-20261202-001: WT CHG 机制正确性修复与双任务验收

## Change

在现有 WT CHG 实现上完成必要的正确性修复，并通过单 CHG 完整交付与双 CHG 并行实测，确认当前 Codex + Worktree 工作方式可靠可用。优先修复启动时远端基线未主动刷新、依赖合入只检查本地 main 等已发现问题；同时核验多仓 Worktree、Session、执行锁、PR、恢复和清理路径。只修复实测或代码证据确认的问题，不重建调度平台，不扩大为全量架构重构。

本 CHG 仅修改 wt-media-workspace 的 WT 管理工具和对应测试。跨仓路径隔离通过临时 Git 测试仓库和受控的真实 Codex 双任务测试验证，不修改 Cloud、Agent、Desktop 业务代码。

## Done When

- [x] `wt chg start` 在创建 Worktree 前，对所有受影响仓库刷新 `origin/main`，并将每个仓库实际使用的基线 SHA 固定到 Worktree Manifest；网络或认证失败时清晰停止，不静默使用过期引用。
- [x] CHG 硬依赖检查以远端 `origin/main` 为准，确认归档记录中的合入 commit 已存在且是对应远端 main 的祖先；不以本地 main 单独作为通过依据。
- [x] 现有多仓 Worktree 创建、路径映射、恢复、状态检查和清理的正常路径通过测试；发现的明确缺陷得到最小修复。低概率异常允许保留现场并输出可操作错误信息，不新增复杂自动恢复状态机。
- [x] 单 CHG 在现有机制下完成 start、Codex Session、编码/测试、Review/Fix、PR、合入、归档和 Worktree 清理的完整演练；每个阶段有真实结果。
- [x] 两个独立测试 CHG 可以同时使用各自 Workspace + Cloud Worktree 和独立 Codex CLI Session；代码、Git HEAD、Session、执行锁互不覆盖。
- [x] 双任务测试中至少一个 Session 在执行后中断，并能在检查 Git 状态和执行结果后恢复原 Session；不丢失已写入代码。
- [x] 现有自动化测试通过；新增测试针对本 CHG 修复的真实缺陷，不为低概率场景堆砌测试或抽象。
- [x] 变更通过独立 Review，形成 PR 并合入 Workspace main；完成记录和必要证据更新。

## 验收证据

- [PR #79] 刷新远端基线并按 `origin/main` 验证硬依赖。合入提交为 `45e7ec7557f4b7a803955f34c8fc1235de4933cd`。测试覆盖过期远端跟踪引用、仅本地合入和 Fetch 失败。
- [PR #80] 修复 Worktree 清理中的 Python 缓存处理。合入提交为 `78d0e01168d5b9160b23d0ec5ccf2d7ba0be3160`。[单 CHG 验收](evidence/single-chg-acceptance.md)记录父 CHG 的实际编码、测试、Review、合入和原生 Session 操作。
- [PR #87] 的合入提交包含前述修复和[双 CHG 验收](evidence/parallel-chg-acceptance.md)。核对了 A/B 在 Workspace 与 Cloud 的提交和 CI、各自完成记录、清理后的 Manifest 和保留的 Session 回执。原始 Git 快照、回执和文件 SHA-256 确认 A 在中断后以原 UUID 恢复，B 继续执行。三个父 CHG PR 的独立 Review 均对应最终提交，且 `Workspace checks` 均成功。
- 单 CHG 的完整生命周期按测试 B（`CHG-20261203-902`）单独核对。两仓 Worktree 由 WT 创建，原生 Session 完成两仓写入，提交通过 diff 检查、CI 和独立 Review。两次 Review 均无发现，修正流程另由父 CHG 的 PR #79 和 #80 验证。B 的两仓 PR 各自合入，完成记录经 Workspace PR #86 合入，清理日志和 Manifest 确认两棵 Worktree 已移除。[Workspace PR #84 Review] · [Cloud PR #62 Review] · [Workspace PR #86]
- 本父 CHG 的 Worktree 清理在最终完成 PR 合入后从主 Workspace 执行。

[PR #79]: https://github.com/piqiu96/wt-media-workspace/pull/79
[PR #80]: https://github.com/piqiu96/wt-media-workspace/pull/80
[PR #87]: https://github.com/piqiu96/wt-media-workspace/pull/87
[Workspace PR #84 Review]: https://github.com/piqiu96/wt-media-workspace/pull/84#issuecomment-7365931628
[Cloud PR #62 Review]: https://github.com/piqiu96/wt-media-cloud/pull/62#issuecomment-7365954863
[Workspace PR #86]: https://github.com/piqiu96/wt-media-workspace/pull/86

## Constraints

- 保留现有 `scripts/wt.py`、`scripts/chg/`、`scripts/lib/` 结构；除非具体修改证明有必要，不做目录迁移。
- 暂不实现 Batch Scheduler、三任务以上调度、Quick Task 完整生命周期或 Merge-CHG 管理器。
- 暂不治理 Skill、全量文档和视觉规范；仅更新本 CHG 直接相关的说明。
- 不修改真实 Active CHG-20261126-130、CHG-20261129-132 的状态、Worktree 或运行环境。
- 不自动删除残留锁、dirty Worktree 或无法确认归属的 Git 数据；输出日志和人工处理建议即可。
- 不将 Codex 的文字回复作为验收证据；使用 Git 状态、测试退出码、Session 记录和 PR 状态。
