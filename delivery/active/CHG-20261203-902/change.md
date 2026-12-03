---
id: CHG-20261203-902
parent: none
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud"]
risk: L
---

# CHG-20261203-902: WT 双 CHG 并行验收 B

## Change

在 Workspace 和 Cloud 各自的受管 Worktree 根目录创建 `wt-parallel-acceptance-b.txt`，用于验证 [CHG-20261202-001](../CHG-20261202-001/change.md) 的双任务并行和执行隔离。实现只涉及这两个测试文件。

## Done When

- [ ] B 与 A 的原生 Codex CLI Session 同时运行。Git 状态、基线、Manifest、Session 和 writer 锁互相独立。
- [ ] A 中断期间，B 保持独立 writer，继续完成 Workspace 和 Cloud 的测试文件。
- [ ] 在两个仓库分别检查测试文件和 Git Diff，独立提交，经独立 PR 和 CI 合入，归档后清理 B 的受管 Worktree。
