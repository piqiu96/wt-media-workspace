# CHG-20261202-001 单 CHG 验收

验收日期为 2026-12-03（Asia/Shanghai）。验收对象是当前受管 Workspace Worktree。交付记录状态为 `IMPLEMENTING`，开始时无 `checkpoint.md`。

## Git 与 Worktree

- [PR #79](https://github.com/piqiu96/wt-media-workspace/pull/79) 于 `2026-12-02T18:30:58Z` 合入。GitHub `Workspace checks` 成功。评论记录了两轮独立 Review、要求修正的测试和 Plan 预检缺口，并有针对最终提交的 Codex Review 完成回执。
- 验收起点的 Worktree 干净，`HEAD` 为 `2e502842dd7af0102af712b8bee14d15c997fc7a`。本地 `main`、本地 `origin/main` 和 `git ls-remote` 读取的远端 `main` 同为 `45e7ec7557f4b7a803955f34c8fc1235de4933cd`。`HEAD` 是该合入提交的第二父提交。`rev-list` 输出 `0 1`，文件树差异为空。远端 CHG 分支已不存在。
- 主 Workspace 的 `.wt/worktrees/CHG-20261202-001.json` 为 `ready`。它固定基线 `d38f08c0a5a570ac5147512016592eb4b4861350`，将 `wt-media-workspace` 映射到同级 `.worktrees/CHG-20261202-001/wt-media-workspace`。主映射中的 Workspace、Cloud、Agent 和 Desktop 路径均存在。Manifest 里只有 Workspace 一行，符合 `affected_repos`。请求 Cloud 路径被拒绝。
- 多仓建树、路径隔离、恢复、状态和清理使用 Workspace + Cloud 临时 Git 仓库验证。相关测试包括 `test_pr_delivery_rehearsal`、`test_cloud_only_scope_and_partial_cleanup` 和 `test_cleanup_preflight_protects_group_until_all_checks_pass`。其中 Git 操作真实执行，PR 接口用测试替身。当前 CHG 的 PR 合入和 CI 则以 GitHub 实际记录为准。

## 命令与结果

本表的 `wt` 指 `python3 scripts/wt.py`，`<ID>` 指 `CHG-20261202-001`。

| 命令 | 退出码 | 实测结果 |
| --- | ---: | --- |
| `git ls-remote origin refs/heads/main refs/heads/chg/CHG-20261202-001` | 0 | 核对远端 main 与已删除的远端 CHG 分支。沙箱内的首次尝试因网络不可达返回 128。 |
| `git rev-list --left-right --count HEAD...origin/main` | 0 | `0 1`。 |
| `git merge-base --is-ancestor HEAD origin/main` | 0 | 当前 HEAD 已合入。 |
| `git diff --exit-code HEAD origin/main` | 0 | 文件树一致。 |
| `gh pr view 79 --json number,state,headRefOid,baseRefName,mergeCommit,mergedAt,reviewDecision,reviews,statusCheckRollup,url,body`、`gh pr view 79 --comments` | 0 | `MERGED`、CI 成功、Review 与最终提交可追溯。沙箱内首次 JSON 查询因网络不可达返回 1。 |
| `wt chg resume <ID>` | 1 → 0 | 首次沙箱无法打开共享 Writer 锁。授权重试后更新 `.ai/CURRENT_CONTEXT.md`。 |
| `wt chg start <ID> --plan` | 0 | 核验现有 Worktree 和固定基线。 |
| `wt chg start <ID>` | 0 | 复用现有受管 Worktree，未建新树。 |
| `wt chg status <ID>` | 0 | `IMPLEMENTING`，当前 Worktree 路径及 HEAD 匹配。 |
| `wt chg status <ID> --repo cloud` | 1 | Cloud 超出 CHG 范围。 |
| `wt chg verify <ID>`（修复前） | 1 → 0 | 沙箱拒绝打开 Writer 锁。授权重试后运行 236 项测试，其中 19 项跳过，全部治理门禁通过。 |
| `wt chg verify <ID>`（初版修复、Review 修正后各一次） | 0、0 | 各收集 237 项测试，218 项通过，19 项按条件跳过。全部治理门禁通过。 |
| `wt chg pr <ID> --repo workspace --plan`（干净初始状态） | 0 | `skip (no diff)`。 |
| `wt chg remove <ID> --plan`（主 Workspace） | 1 | 验收持锁时报告 `a writer is active`。Writer 空闲时报告 `still active`。 |
| `python3 -B -m unittest discover -s tests -p test_wt_cli.py -k test_managed_verify_does_not_leave_python_bytecode` | 1 | 修复前重现验收成功后生成 `tests/__pycache__`。 |
| `python3 -B -m unittest discover -s tests -p test_wt_cli.py -k test_workspace_verify_does_not_leave_python_bytecode` | 1 | 独立 Review 后复现自定义目录名的既有 Worktree 仍会生成缓存。 |
| `python3 -B -m unittest discover -s tests -p test_wt_cli.py` | 0 | 缓存修复后的 CLI 定向验收，20 项通过。 |
| `python3 -B -m unittest discover -s tests -p test_wt_cli.py -k test_workspace_verify_does_not_leave_python_bytecode`（补强后） | 0 | 两种布局均在目标 Worktree 生成测试标记，且未生成字节码缓存。 |
| `git diff --check` | 0 | 补丁空白检查通过。 |

## 原生 Codex CLI Session

使用 `codex-cli 0.172.0`。Session ID 为 `01a23811-6bf4-7693-8b92-803454300a4b`。会话命令使用当前 CHG 的受管 Writer 锁。以下回执位于主 Workspace 的 `.wt/attempts/CHG-20261202-001/`。

| 操作 | 退出码 | 实测结果 | 回执 |
| --- | ---: | --- | --- |
| `wt session start <ID> --prompt …` | 0 | 绑定原生 UUID。收到 `thread.started`、`turn.completed`，子进程退出 0。 | `01796236994885992000-85f23658d3c24a62ae66ee8230481bd7.json` |
| `wt session resume <ID> --checked --prompt …` | 0 | 同一 UUID，回合完成，回读首轮标记一致。 | `01796238182536374000-7956caca91874d24a35ad9451037ca9c.json` |
| 再次 `session resume`，尝试经 PTY 按 Ctrl-C | 0 | 回合已完成。该尝试没有形成中断证据。 | `01796238208730274000-acb57e71942048e586a37531eb384315.json` |
| 再次 `session resume`，测试脚本在读到 `Codex thread` 后向该测试进程组发送 `SIGINT` | 130 | WT 子进程返回 `-2`。结构化日志止于 `thread.started`，回执显示 `turn=unknown`、`exit=unknown`。 | `01796256142823555000-f5d708935907454a924f9646367f9cf2.json` |
| `wt session status <ID>`（中断后） | 0 | UUID 保留，`writer=idle`。Git HEAD 和未提交 diff 指纹保持一致。 |
| `wt session resume <ID> --checked --prompt …`（中断后） | 0 | 原 UUID 恢复，回读首轮标记一致，`turn=completed`，子进程退出 0。 | `01796256191099566000-561274badb28406293e612e86e2b4285.json` |

原生 Codex rollout 的 `session_meta` 中 ID 与上述 UUID 一致，`cwd` 与受管 Worktree 路径一致。中断前后及恢复后的 `git diff --no-ext-diff --binary | git hash-object --stdin` 指纹为 `c0365869510abdcf09fcdcfcc06c9efcac1b507e`。验证进行了单个原生 Session 的多轮操作。常规测试套件包含使用替身的并发覆盖。真实双 CHG 并行验收留待后续。

## 初版修复与未完成项

- 验收子进程会在 Workspace Worktree 写入 Python 字节码缓存，清理门禁会把它们视为本地文件。修复将禁写字节码限制在 Workspace 验证子进程，依据逻辑仓库身份选用，同样覆盖自定义目录名的既有 Worktree。`dev` 子进程沿用原环境。
- 修正入口文档中已过时的本地 `main` 依赖说明，补齐已有的归档步骤。PR #79 的 Fetch 和依赖验证实现保持原样。
- 本轮补丁已接受独立 Review，并修正目录名判断、环境作用域以及测试误判风险。
- 提交前再次执行 `wt chg verify <ID>`，退出 `0`，218 项通过、19 项跳过。当前 Worktree 的 56 个被 Git 忽略的 `.pyc` 已移到本机临时备份，逐文件核对 SHA-256 一致。Worktree 中的 `.pyc` 计数为 0，`.ai/CURRENT_CONTEXT.md` 与锁文件保留。
- 当前 CHG 的真实归档和 Worktree 删除将等待 `Done When` 满足。最终交付 PR 合入后，经 Workspace PR 提交 `DONE` 归档与 Ledger 更新，同步 `main`，人工核对本地文件，再在主 Workspace 运行 `chg remove --plan`。本轮通过受控测试验证归档与清理门禁，当前 Worktree 继续保留。

## PR #80 清理修订

- Workspace 为 `__pycache__/`、`*.py[cod]` 和 `*$py.class` 设置 Git Ignore。验证子进程继承调用方环境。
- WT 清理预检和删除前复检均保留 ignored 文件检查，仅放行匹配 Python 产物模式的 ignored 普通文件。临时 Worktree 测试覆盖实际删除，以及对其他 ignored 文件、缓存目录里的未知文件、`.env`、符号链接、未提交改动和普通未跟踪文件的保护。
- `python3 -B -m unittest discover -s tests` 退出 `0`，共运行 237 项，218 项通过、19 项按条件跳过。文档、Delivery、Product/Master Plan、AI Workspace、Skills 和 Workspace 配置检查均退出 `0`。
