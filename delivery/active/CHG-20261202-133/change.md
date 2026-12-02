---
id: CHG-20261202-133
parent: none
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-workspace"]
risk: M
---

# CHG-20261202-133：Workspace 多仓工作区与 Codex 执行治理

## Change

落实治理路线图 P0-1 的调度部分及 P0-5 的相关 CLI 接入。由 Workspace 维护多仓工作树、任务路径授权、Codex 原生会话接力和本机并发协调。沿用 CHG 元数据、硬依赖和交付门禁，机器回执保存在主 Workspace 的 `.wt/`。

本次在已创建的专用 Workspace 分支实施至统一 Review。2026-12-02，用户批准提交并合入 Workspace 本地 `main`。CHG-20261126-130、CHG-20261129-132 保持现有工作方式，真实 TASK-WT-PILOT-01 仅作只读核对。运行仓业务、Skill 命名、文档删除、视觉统一、Merge-CHG、发布和推送另行处理。

## Done When

- 本轮增量按用户确认直接在 Workspace 本地 `main` 提交。受管 CHG 可只读预览、逐仓创建 Draft PR、复用已存在的 PR。以临时双仓和 PR 接口替身预运行，核对 SHA、跨仓失败与重试，并单独复核主仓全系统 M0。

- 主仓和 linked worktree 共用路径解析。导航、快照、状态、验证和场景命令使用已授权的任务路径，缺席和越界在实际执行和计划中均报错。
- 按各仓已确认的 `origin/main` SHA 建树，主仓分支保持原状。验证第二仓失败、重复调用、进程被杀后的恢复、分支与路径冲突、HEAD 漂移和整组清理预检。
- 新建和恢复 Codex CLI 显式设置任务根、沙箱和伙伴目录，首个 `thread.started` 保存 UUID。验证续发、退出回执、按 UUID 接力和 App 写入占用。
- 默认两个执行槽，同 CHG 串行，第三个执行有明确结果。验证归档依赖、单 CHG 恢复、未知退出码和共享环境串行。
- 通过现有门禁与临时多仓故障回归，核对真实试点，记录正式入口双任务验收的实测结果与阻塞，提交统一 Review。

## Verification

2026-12-02，治理分支验收到 `VERIFYING`。以下为本轮实测结果。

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

## References

- `docs/engineering/specs/wt-engineering-delivery-governance.md`
- `docs/engineering/specs/repository-governance-roadmap.md`
