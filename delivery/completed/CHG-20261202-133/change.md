---
id: CHG-20261202-133
parent: none
status: DONE
depends_on: []
affected_repos: ["wt-media-workspace"]
merge_commits: {"wt-media-workspace":"ea31eb60c91dd1df25aef4e9c736b63fb2c24ecb"}
risk: M
---

# CHG-20261202-133：Workspace 多仓工作区与 Codex 执行治理

## Change

落实治理路线图 P0-1 的调度部分及 P0-5 的相关 CLI 接入。由 Workspace 维护多仓工作树、任务路径授权、Codex 原生会话接力和本机并发协调。沿用 CHG 元数据、硬依赖和交付门禁，机器回执保存在主 Workspace 的 `.wt/`。

2026-12-02，首轮增量在获准的 Workspace 本地 `main` 提交。随后确认正式交付统一走 GitHub PR，四个本地提交随本 CHG 的 Workspace 功能分支交审。CHG-20261126-130、CHG-20261129-132 保持现有工作方式，真实 TASK-WT-PILOT-01 仅作只读核对。

## Done When

- `start` 一次准备完整工作树。`chg status` 和归档后的 `chg remove` 支持按仓操作。`chg pr` 必须指定交付仓，可预览、创建待审 PR 或复用同一开放 PR。以隔离 Git 远端和 PR 替身核对范围、SHA、失败、重复执行及后续推送。复验全系统 M0，正式交付在 GitHub 核对最新提交、CI 和人工审查后合入。

- 主仓和 linked worktree 共用路径解析。导航、快照、状态、验证和场景命令使用已授权的任务路径，缺席和越界在实际执行和计划中均报错。
- 按各仓已确认的 `origin/main` SHA 建树，主仓分支保持原状。验证第二仓失败、重复调用、进程被杀后的恢复、分支与路径冲突、HEAD 漂移和整组清理预检。
- 新建和恢复 Codex CLI 显式设置任务根、沙箱和伙伴目录，首个 `thread.started` 保存 UUID。验证续发、退出回执、按 UUID 接力和 App 写入占用。
- 默认两个执行槽，同 CHG 串行，第三个执行有明确结果。验证归档依赖、单 CHG 恢复、未知退出码和共享环境串行。
- 通过现有门禁与临时多仓故障回归，核对真实试点，记录正式入口双任务验收的实测结果与阻塞，提交统一 Review。

## Verification

2026-12-02，正式交付通过 [PR #75](https://github.com/piqiu96/wt-media-workspace/pull/75) 合入 Workspace `main`。最终结论、四仓核对和命令验收见 [验收报告](evidence/final-report.md)。以下保留各阶段实测结果。

| 项目 | 结果 |
| --- | --- |
| 路径与场景 | 临时四仓覆盖主 Workspace 与 linked worktree 定位、快照、计划及实际命令。未授权仓、缺席仓、篡改任务路径、错分支与基线之外的 HEAD 均拒绝。已登记但尚未建树的新 CHG 需要先准备工作树，既有流程可显式使用 `--existing-checkout`。 |
| 建树与清理 | 第二仓失败后保留建树意图，重试按固定基线补齐。杀掉父进程时 Git 子进程仍持有写锁，退出后按实况对账。验证有归属凭据的 `initializing` 残留可恢复缺失目录或 tracked 文件。清理回归保护进行中和有写入者的任务、Git 锁、dirty、ignored、未合入与未知文件，并覆盖目录已删但 Git 注册仍在的恢复。清理只移除工作树，保留分支与回执。 |
| 会话和并发 | 进程替身覆盖 UUID 早期落盘、原 UUID 恢复、原生错误与退出码、App 租约、续发排队、同 CHG 拒绝、第三槽拒绝、父进程丢失后的未知退出码和指定 CHG 恢复。首个 UUID 未落盘时，`session recover` 核对原生日志头的工作目录。共享本机环境的命令锁与归属冲突已测试。 |
| 真实非生产双任务 | 使用正式 WT 实现、Codex CLI 0.172.0 和临时 Git 仓。沙箱内首轮因本机 App Server 初始化权限中断。获批重试后，两条独立 UUID 均在首个 `thread.started` 落盘，首轮回合超时。恢复分别使用各自原 UUID，随后并行回合均收到答复并退出 0。独立核对四个标记文件逐字节正确，两个临时主仓均无标记。原生会话和本机机器回执保留。 |
| 真实试点只读核对 | `TASK-WT-PILOT-01` 的 Workspace `4006daba4a`、Cloud `722d1684db` 均在 `task/wt-pilot-01`，toplevel 与各自主仓 common-dir 一致。两份未跟踪标记一致，原 CLI 接回回执为退出 0。 |
| Workspace 门禁 | `wt chg verify CHG-20261202-133 --existing-checkout` 退出 0。单测 229 项，210 通过、19 跳过。Delivery、AI Workspace、Skill 源、Product/Master、Workspace 范围的 M0 配置、文档、control 入口均通过。 |
| 主仓全系统 M0 静态核对 | `verify_m0_config.py --main-repositories` 退出 1。Workspace `cloud_api` 登记为 `2026.11.29.1`，Cloud `publication-plan.openapi.yaml` 最新修订为 `2026.12.01.1`。用主 Workspace 的原脚本复现同一失败，属于既有跨仓 Contract 差异。 |

未测正式 App UI 双任务、真实运行服务集成/E2E、整机断电、OS 重启、并行研发直至业务完成和外部副作用幂等。正式 App 写入协调覆盖 WT 租约，App 直接打开其他写入线程由操作者协调。

### 本地 main 增量验收（2026-12-02）

`e6ccf40` 提交 `chg remove`，`da62617` 提交 `chg pr`。本轮使用本地 `main`，生产仓库没有推送或创建 PR。

| 检查 | 实测结果 |
| --- | --- |
| 双仓预运行 | 从 `da62617` 取正式 WT 入口，在临时 Workspace 和 Cloud 执行 `chg start --plan`、`chg start`、真实 `session start`、`chg resume`、真实 `session resume` 和 `chg verify`，各步退出 0。两次 Codex 回合使用同一原生 UUID。确认 Git 远端为本地 bare 仓，GitHub PR 响应由测试替身提供。 |
| PR 预览与执行 | 临时 Workspace HEAD `fd06a928435681c3df237fa20cf0e83c5b924736`，Cloud HEAD `96e689d85b056c66ffeb711a0567a3d8f9b7ab0f`。空差异预览逐仓跳过，有差异预览给出两个 HEAD，前后远端引用及 PR 记录一致。Cloud 分支未推送时退出 1，两仓均未创建 PR。 |
| 跨仓失败与重试 | 注入第二仓创建失败，Workspace 生成一个模拟 Draft PR，命令退出 1。重试复用该 PR，补建 Cloud PR，逐仓回读两个 HEAD 匹配，退出 0。再执行一次复用两条记录。 |
| 独立审查 | 审查复现了本地撤回后漏报旧远端 HEAD，以及复用时漏报已关闭 PR。两项均先补失败用例，再修复并复审通过。预运行中，远端 HEAD 滞后、回执 SHA 不符、复用前 PR 关闭均按预期退出 1。 |
| 主工作区门禁 | 在 `da62617` 上运行 `wt chg verify CHG-20261202-133 --existing-checkout` 退出 1。235 项单测中 232 通过、2 失败、1 跳过。两项失败均来自 `test_verify_m0_config`，单独执行 `verify_m0_config.py --main-repositories` 复现同一版本差异。Delivery、AI Workspace、Product/Master、Skill、文档和 control 入口分别复核通过。 |
| Workspace 单仓门禁 | 用同一 `da62617` 在临时 clone 的 linked worktree 运行相同 `chg verify` 命令，退出 0。231 项单测中 212 通过、19 跳过，全部后续 Workspace 门禁通过。临时目录只含 Workspace，AI Workspace 报告三个运行仓缺席及其入口未检查，共 6 条提示。 |

上述轮次结束时保留 `VERIFYING`。随后 `afc536e` 同步 Cloud API 修订并将参数缩短为 `--main-repos`。Cloud 推荐请求、文案风格响应与共享 Vue 消费方一致。提供方契约 2 项、共享前端 29 项、Workspace M0 回归 5 项均通过。

## References

- `docs/engineering/specs/wt-engineering-delivery-governance.md`
- `docs/engineering/specs/repository-governance-roadmap.md`
