---
id: CHG-20261203-901
parent: none
status: DONE
depends_on: []
affected_repos: ["wt-media-workspace", "wt-media-cloud"]
risk: L
merge_commits: {"wt-media-workspace": "881d59d352bdc6d4cee4bf33fb6c15e8fd8a7fc1", "wt-media-cloud": "a2b810a398cb6e8aa8f2ab37bc28ad2d72dbe219"}
---

# CHG-20261203-901: WT 双 CHG 并行验收 A

## Change

在 Workspace 和 Cloud 各自的受管 Worktree 根目录创建 `wt-parallel-acceptance-a.txt`，用于验证 CHG-20261202-001 的双任务并行、中断与恢复。实现只涉及这两个测试文件。

## Done When

- [x] A 与 B 的原生 Codex CLI Session 同时运行。Git 状态、基线、Manifest、Session 和 writer 锁互相独立。
- [x] A 写入 Workspace 文件后被中断。原 UUID `01a239cc-ccf3-7b72-a75c-0cbd7af1653f` 恢复后回读对话和已有文件，再完成 Cloud 文件。
- [x] 在两个仓库分别检查测试文件和 Git Diff，独立提交，经 [Workspace #83](https://github.com/piqiu96/wt-media-workspace/pull/83)、[Cloud #61](https://github.com/piqiu96/wt-media-cloud/pull/61) 和各自 CI 合入。

归档合入后通过 WT 清理 A 的受管 Worktree，实测结果由父 CHG 的验收报告记录。
