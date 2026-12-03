---
id: CHG-20261203-901
parent: none
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud"]
risk: L
---

# CHG-20261203-901: WT 双 CHG 并行验收 A

## Change

在 Workspace 和 Cloud 各自的受管 Worktree 根目录创建 `wt-parallel-acceptance-a.txt`，用于验证 [CHG-20261202-001](../CHG-20261202-001/change.md) 的双任务并行、中断与恢复。实现只涉及这两个测试文件。

## Done When

- [ ] A 与 B 的原生 Codex CLI Session 同时运行。Git 状态、基线、Manifest、Session 和 writer 锁互相独立。
- [ ] A 写入 Workspace 文件后被中断。原 UUID 恢复后回读对话和已有文件，再完成 Cloud 文件。
- [ ] 在两个仓库分别检查测试文件和 Git Diff，独立提交，经独立 PR 和 CI 合入，归档后清理 A 的受管 Worktree。
