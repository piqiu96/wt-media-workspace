# CHG-20261202-001 双 CHG 并行验收

实测日期为 2026-12-03，时间均为 UTC（北京时间加 8 小时）。使用真实 Git Worktree、Codex CLI `0.172.0` 和 `python3 -B scripts/wt.py`（下文简称 `wt`）。父 CHG 保持 `IMPLEMENTING`。测试 A 和 B 的风险均为 L，各只写一个文本文件到各自的 Workspace 和 Cloud。

## 注册和 Worktree

Workspace 注册 PR [#81](https://github.com/piqiu96/wt-media-workspace/pull/81) 和 [#82](https://github.com/piqiu96/wt-media-workspace/pull/82) 的 `Workspace checks` 均通过，分别于 `02:41:17` 和 `02:41:23` 合入，合入 SHA 为 `83e26545796d1ca9f3cf4eadb9e8d2382c33d186` 和 `9268fa90dc097d258bcf3d7c431436cfc716a044`。两条 Active 记录与 Ledger 一致。A、B 各自的 `wt chg start <ID> --plan`、`wt chg start <ID>` 和 `wt chg status <ID>` 均退出 0。共享仓库提示存在，文件和分支归属按 CHG 隔离。

| 任务 | 仓库 | 绝对路径 | 分支 |
| --- | --- | --- | --- |
| A | Workspace | `/Users/aqiuye/Develop/workspace/wt-media/.worktrees/CHG-20261203-901/wt-media-workspace` | `chg/CHG-20261203-901` |
| A | Cloud | `/Users/aqiuye/Develop/workspace/wt-media/.worktrees/CHG-20261203-901/wt-media-cloud` | `chg/CHG-20261203-901` |
| B | Workspace | `/Users/aqiuye/Develop/workspace/wt-media/.worktrees/CHG-20261203-902/wt-media-workspace` | `chg/CHG-20261203-902` |
| B | Cloud | `/Users/aqiuye/Develop/workspace/wt-media/.worktrees/CHG-20261203-902/wt-media-cloud` | `chg/CHG-20261203-902` |

两个 Manifest 位于主 Workspace 的 `.wt/worktrees/CHG-20261203-901.json` 和 `.wt/worktrees/CHG-20261203-902.json`。创建后均为 `ready`，且各自只映射上表的两棵树。用 `git worktree list` 核对注册和分支。两份 Manifest 的 Workspace 基线均为 `9268fa90dc097d258bcf3d7c431436cfc716a044`，Cloud 基线均为 `722d1684db7c78fd232ef08946d1f62b89acb12b`。四棵树的初始 `HEAD` 与各自的 Manifest 及 `origin/main` 一致。并行回合开始前到结束后，两个主检出均在 `main`，HEAD 与上述基线一致，`git status` 干净且两个测试文件均不存在。

## Session、隔离和恢复

| 回合 | 原生 Session UUID | Codex PID | WT PID | 结果 |
| --- | --- | ---: | ---: | --- |
| A `wt session start` | `01a239cc-ccf3-7b72-a75c-0cbd7af1653f` | 33818 | 33364 | Workspace 文件落盘后收到 `SIGTERM`。Codex 退出 `-15`，WT 退出 `1`，回执为 `turn=unknown`。 |
| B `wt session start` | `01a239cc-ccf3-7703-bc01-f34bdd0b17ae` | 33819 | 33365 | 同一 PID 完成两仓文件，`turn=completed`，Codex 和 WT 均退出 `0`。 |
| A `wt session resume --checked` | `01a239cc-ccf3-7b72-a75c-0cbd7af1653f` | 35600 | 35373 | 读回原文件和会话口令，完成 Cloud 文件，`turn=completed`，Codex 和 WT 均退出 `0`。 |

- `02:47:28.699248` 启动 A 的 WT 进程，`02:47:28.700811` 启动 B。`02:48:03` 至 `02:48:06` 两个状态均为 `writer=WT process`。`02:48:06` 以 `ps` 核对原生 Codex PID 及其父进程，以 `lsof -d cwd` 核对两个原生进程的实际 CWD，均为上表各自的 Workspace 路径。两份 Session 回执的路径逐项匹配各自 Manifest，UUID 不同。
- `02:48:06.558838` 两个 Workspace 状态分别只显示 `?? wt-parallel-acceptance-a.txt` 和 `?? wt-parallel-acceptance-b.txt`，两个 Cloud 状态干净。并行期间和结束后的快照均核对 A 的映射目录没有 B 文件，B 的映射目录没有 A 文件，两个主检出没有任何测试文件。四个 HEAD 保持基线，只有预期的未跟踪文件。
- `02:48:06.559171` 仅向 A 的原生 PID `33818` 发送 `SIGTERM`。`02:48:09` A writer 为 `idle`。`02:48:11` B writer 仍由 WT 持有，原生 PID 仍为 `33819`，随后在同一回合完成 Cloud 文件。A 恢复前核对了原 UUID、未清理的执行回执、两仓 HEAD 和 Git 状态。A 已写 Workspace 文件的 SHA-256 在中断前、中断后和恢复后都是 `8f35a554c803b386110ede5e883d6220b26eb5f4a6fb7caea777aa5c3db810f7`。
- `02:48:11.920951` 使用 `wt session resume CHG-20261203-901 --checked --prompt …` 启动 A 恢复。恢复提示要求从上一轮找回口令，只给出占位符，没有重发口令。A 只在 Cloud 新文件中写入首轮口令，实际字节与首轮设定一致。到 `02:50:02.519169` 收集到 A 恢复与 B 的退出码 `0`。到 `02:50:08.597294` 两个 writer 均空闲，四个文件已逐字节核对。
- 独立检查了四个文件的唯一一行文本和末尾换行，四份 `git diff --cached --check` 与提交后 `git diff HEAD^ HEAD --check` 均通过。四个提交各新增一个文件，提交后的四个 Worktree 均干净。

原始观测为 `/private/tmp/wt-20261203-parallel-observed/observations.jsonl`。关联的 WT 尝试回执位于主 Workspace 的 `.wt/attempts/<CHG-ID>/`。

| 回合 | 回执文件 |
| --- | --- |
| A 首轮 | `01796266052032522000-59a424816c4a41a5b5ebebe8eef7260f.json` |
| A 恢复 | `01796266095080532000-c40d5b7f055f46468b8125039839d6e6.json` |
| B 首轮 | `01796266052032781000-20c977b0c9c147629540a11acb936ca7.json` |

## 独立提交和 PR

| 任务 | 仓库 | 分支提交 SHA | PR | CI | 合入 SHA / 时间 |
| --- | --- | --- | --- | --- | --- |
| A | Workspace | `89f03cc500290ce2e08468d382083fc8100c374e` | [#83](https://github.com/piqiu96/wt-media-workspace/pull/83) | [Workspace checks PASS](https://github.com/piqiu96/wt-media-workspace/actions/runs/47022967877/job/143968958728) | `881d59d352bdc6d4cee4bf33fb6c15e8fd8a7fc1` / `03:13:57` |
| A | Cloud | `0e87ffeeaaaf173dbe2380ae264ab3c5390b47dd` | [#61](https://github.com/piqiu96/wt-media-cloud/pull/61) | [verify PASS](https://github.com/piqiu96/wt-media-cloud/actions/runs/47022992672/job/143969039627) | `a2b810a398cb6e8aa8f2ab37bc28ad2d72dbe219` / `03:14:06` |
| B | Workspace | `550febd4b1e05828cf9f907b958a4d33ebb0ada2` | [#84](https://github.com/piqiu96/wt-media-workspace/pull/84) | [Workspace checks PASS](https://github.com/piqiu96/wt-media-workspace/actions/runs/47023014657/job/143969111870) | `81a5e70d889fc567096f05d6af7a61005f11f5c4` / `03:14:15` |
| B | Cloud | `bd4ee94ef6e9ed721e84b5ba6ddc15bb6039a3ef` | [#62](https://github.com/piqiu96/wt-media-cloud/pull/62) | [verify PASS](https://github.com/piqiu96/wt-media-cloud/actions/runs/47023038596/job/143969190515) | `dd0d4dcffe97dcc104db0cfa5b3fda1d51efb2f7` / `03:14:25` |

四个 `wt chg pr` 预检和实际创建命令均成功。每个 PR 的 GitHub HEAD 等于表内分支提交，远端 diff 只含对应的一个测试文件。四个 PR 均为 `MERGED`。两个主检出分别通过 `git pull --ff-only origin main` 同步，状态干净，仍在 `main`。四个分支提交均由 `git merge-base --is-ancestor` 确认为对应 `origin/main` 的祖先。GitHub 合入后，两份测试文件作为此次验收的交付物进入两仓 `main`。

## 归档和清理

- A 由 Workspace [#85](https://github.com/piqiu96/wt-media-workspace/pull/85) 归档，CI 通过，`03:32:19` 合入 `4a27d989ef0a1b810e5db89677924baae9a18ab0`。首次创建请求连接被重置，按分支查询确认 GitHub 已创建该 PR。
- B 由 Workspace [#86](https://github.com/piqiu96/wt-media-workspace/pull/86) 归档，CI 通过，`03:32:25` 合入 `28bc6e4b7690098bd0b562e5fac5c421330ce643`。两条 `DONE` 归档、本地与 `origin/main` 的文件一致性、Active 目录及 Ledger 移出均已核对。
- 两个 Workspace Worktree 各有一份被忽略的生成快照 `.ai/CURRENT_CONTEXT.md`。核对了对应 CHG，将两份快照移至本机验收日志目录并验证 SHA-256 一致。`wt chg remove <ID> --plan` 对两组均退出 `0`。正式清理对两组均退出 `0`，A 完成于 `03:35:13`，B 完成于 `03:35:18`。
- 两个组目录都已消失。`git worktree list` 在两仓均没有 A/B 注册。两个 Manifest 的 `phase` 和四个仓库的 `cleanup` 均为 `removed`。`wt session status` 仍显示原 UUID、writer 空闲和最后一次完成的回执。已确认 A 的两份回执、B 的一份回执、两个 Session 绑定及两个 Manifest 均保留。

未验证范围为从一个 Session 使用另一个 CHG 的绝对路径访问文件时的操作系统读取权限。本次隔离检查基于实际进程 CWD、WT 映射、Git 状态和文件位置。
