<!-- governance: class=stable default_load=task -->

# WT Media 多仓研发交付与发布治理方案 V1

## 1. 目标与边界

本方案定义 WT Media 四仓（Workspace、Cloud、Agent、Desktop）的研发工作区、CHG、并行执行、集成验收和 Release 协作方式。目标是让一个 Workspace 主控入口可以可靠地管理单任务、多仓 CHG、多 CHG 并行和无人值守执行，同时保留 Codex App 人工交互方式。

本方案是目标设计，不代表所有命令和自动化能力已经实现。实施状态以代码、测试和后续 CHG 为准。

### 1.1 核心原则

1. Workspace 是唯一研发控制入口；用户默认只在 Workspace 主控 Session 讨论和调度。
2. 一个业务变更只有一个 CHG 身份；跨仓变更不拆成多个互相独立的 CHG。
3. 一个 CHG 按实际受影响仓库创建多个 Git Worktree；一个仓库一个 Worktree。
4. Quick Task 同样使用 Worktree，但不强制创建 CHG。
5. Codex App 多 Thread 与 Codex CLI Batch 共用同一套 CHG、Worktree、路径映射和状态事实。
6. 单个 CHG 可以独立完成全流程并合入 main；只有确实需要多变更组合验收时才创建 Merge-CHG。
7. Release 只从稳定 main 基线产生；Release 分支是候选快照，产品 Tag 是不可逆的发布冻结点。
8. 确定性操作由工程脚本完成；Skill 负责工作方法、判断和调用，不承载进程调度或 Git 状态机。

## 2. 仓库角色与主控方式

| 仓库 | 职责 |
|---|---|
| wt-media-workspace | 跨仓产品事实、架构、Contract 治理、Decision、Delivery、Skills 源、WT 工具和发布编排 |
| wt-media-cloud | Go 后端、HTTP API、数据、Cloud Runtime，以及 Web/Desktop 共用 Vue 源码与原型 |
| wt-media-agent | Python 本地执行、浏览器自动化、Profile、Cookie、本地文件和执行服务 |
| wt-media-desktop | Tauri/Rust Runtime、系统桥、Sidecar 生命周期、安装包与客户端交付 |

Workspace 是唯一主控 Session 的默认目录。Cloud、Agent、Desktop 不要求各自启动独立主控 Session。Workspace Session 通过 CHG Worktree 映射直接访问关联仓库；未来可按需要启动子 Agent 或独立 CLI 执行进程，但它们不是每个仓库的固定 Session。

## 3. 任务分类

### 3.1 Quick Task（轻量任务）

适用：小范围文案、明确的局部 Bug、单模块小改动、简单重构、无架构或 Contract 影响的任务。

规则：
- 不创建 delivery/active/CHG-*，不分配 CHG 编号。
- 必须创建独立 Task Worktree，禁止多个任务共用同一工作目录。
- 记录任务标题、目标、受影响仓库、Worktree、提交 SHA、测试结果和最终 PR/合入结果。
- 按风险执行必要测试；不要求创建 plan/checkpoint/evidence 等 CHG 文档。
- 如果范围扩大为跨仓、公共 Contract、架构、数据迁移、复杂业务流程或需要独立验收，升级为 CHG。

### 3.2 CHG（标准交付单元）

以下情况应创建 CHG：
- 中大型功能或需要产品/交互确认的变更；
- 跨仓修改；
- API、数据模型、事件或共享 Contract 变更；
- 架构、基础设施、权限或执行安全边界变更；
- 多阶段开发、需要跨执行器接力或独立验收的缺陷；
- 需要明确范围、风险、依赖和验收证据的专项修复。

一个 CHG 可以影响一个或多个仓库，但只有一个正式 change.md、一个状态和一套 Done When。跨仓仓库状态作为该 CHG 的局部执行信息，不另建互相独立的 CHG。

### 3.3 不引入 Initiative

当前阶段不新增 Initiative/专项父级编号体系。独立专项若包含实际交付，直接使用 parent: none 的 CHG；纯讨论、研究或方案分析不强制创建 CHG。

## 4. Worktree 目录与仓库映射

### 4.1 统一位置

四个主仓库的共同父目录为项目根，例如 wt-media/。所有隔离工作区放在共同父目录下的 .worktrees/，不放进任何 Git 仓库内部。

目标结构：

```text
wt-media/
├── wt-media-workspace/
├── wt-media-cloud/
├── wt-media-agent/
├── wt-media-desktop/
└── .worktrees/
    ├── TASK-<id>/
    │   └── wt-media-cloud/
    ├── CHG-<id>/
    │   ├── wt-media-workspace/
    │   ├── wt-media-cloud/
    │   └── wt-media-agent/
    └── MERGE-<id>/
        ├── wt-media-workspace/
        ├── wt-media-cloud/
        ├── wt-media-agent/
        └── wt-media-desktop/
```

仅为实际受影响的仓库创建 Worktree。Workspace 主工作目录仍是 Codex App/CLI 的主控入口；任务执行时使用对应 CHG 的 Workspace Worktree 作为执行根，通过该 CHG 的仓库映射访问其他仓库。

### 4.2 路径解析

当前 repository-map.yaml 的相对路径以 Workspace 主仓为基准，不能在 Worktree 场景下直接把当前 Workspace Worktree 当成主仓根解析，否则可能得到错误路径。

Worktree Manager 必须：
- 识别 Workspace 主仓及共同项目根；
- 使用稳定仓库身份映射到各自 Git common-dir；
- 创建 Worktree 后写出该 CHG 专属的仓库路径映射；
- 执行器只能使用该映射中的绝对路径；
- 不依赖当前 shell cwd 猜测关联仓库；
- 启动前校验每个路径确实属于预期 Git 仓库、分支和 Worktree。

### 4.3 Git 分支

- 默认从各仓库最新、已确认同步的 origin/main 创建 chg/<CHG-ID> 分支。
- 不在共享主工作目录上频繁 git switch。
- 不允许丢弃未提交改动；创建/切换前必须检查 dirty state。
- 同一 Git 仓库的同一分支不能同时被两个 Worktree checkout；每个 CHG 使用自己的分支。
- Worktree 删除前必须确认变更已提交、已备份或用户明确授权丢弃。

已落地的 CHG CLI 用法以根 `README.md` 为准。任务路径回执仅在拓扑、Git 身份和授权范围一致时可用。建树意图先于 Git 操作保存。若进程在第二仓之前中断，下次启动核对已创建的树并按固定基线补齐。清理需要 `origin/main` 上的 DONE 归档及逐仓祖先校验，保留本地分支以便单独审阅。

## 5. CHG 生命周期

正式状态沿用现有状态词：DISCUSSION / PLANNED / IMPLEMENTING / VERIFYING / DONE / SUPERSEDED。

建议生命周期：

1. DISCUSSION：需求讨论和范围澄清，尚未批准实施。
2. PLANNED：目标、范围、受影响仓库、依赖和 Done When 已确认。
3. IMPLEMENTING：已创建工作区，进行设计、编码和单仓测试。
4. VERIFYING：代码完成，进入独立 Review、修复、浏览器走查、集成/E2E 和验收。
5. DONE：所有要求的验收、PR/合入、文档回写和交付记录完成。
6. SUPERSEDED：被明确替代，必须记录替代项，不等同于普通完成。

创建 CHG 时由工具生成编号、目录和模板；用户负责确认业务范围和验收，不应手工创建目录或维护编号。

CHG 必需字段沿用现有最小元数据：id、parent、status、depends_on、affected_repos、risk。正文保留 Change 和 Done When。plan.md、checkpoint.md、evidence/ 按复杂度和风险选用，不强制每个 CHG 都创建。

## 6. 单个 CHG 的完整交付

默认独立交付路径：

需求澄清 → 原型/交互确认（如适用）→ 架构与任务拆解 → 创建 Worktree → 编码 → 单元测试 → 开发自测 → 独立 PR Review → Fix → 浏览器走查 → E2E → 人工验收（需要时）→ 各受影响仓库 PR 合入 main → CHG DONE。

跨仓 CHG：
- 一个 CHG ID；
- 每个受影响仓库一个独立 Worktree；
- 每个仓库可以有独立 commit 和 PR；
- PR 仍引用同一个 CHG ID；
- `wt chg start` 一次准备登记的全部工作树。`wt chg status` 可查看整组或指定仓。`wt chg pr <CHG> --repo <仓> --plan` 预览选中交付仓的分支与 SHA。推送该分支后去掉 `--plan`，WT 核对远端并创建待审 PR 或返回已有开放 PR。后续提交推送至同一分支，在 GitHub 核对最新提交、CI 和审查后合并，同步本地 main。
- CHG 只有在所有受影响仓库均满足合入和验收要求后才 DONE。

同一 CHG 默认由 Workspace 主控 Session 统一操作多个 Worktree。若启用子 Agent/多个写入执行器，必须明确文件/模块责任和锁；同一文件或共享 Contract 同时只能有一个写入责任方。

## 7. 多 CHG 并行与依赖

不同 CHG 可并行，但需满足：
- 各自独立 Worktree；
- 不共享可写目录；
- 同一仓库不同 CHG 使用不同分支；
- 对共享 Contract、基础设施、数据库迁移和公共组件进行冲突/所有权检查；
- 依赖图无环；
- 达到并发上限；
- 主控能够观察每个任务状态。

依赖区分：
- 硬依赖：必须等前置 CHG 合入 main 后，后续 CHG 才能进入依赖实现/集成。
- 软依赖：允许先做不依赖前置变更的部分；集成和验收必须等待前置变更，并同步最新 main 后重测。

前置 CHG 完成后，依赖任务同步最新 main，执行冲突检查和受影响测试。不能仅以 Git merge 成功判定集成正确。

## 8. Merge-CHG（可选集成批次）

Merge-CHG 不是所有 CHG 的必经节点。

适用：
- 多个 CHG 大规模并行；
- 多批 Review 后需要组合验收；
- 单个 CHG 分别通过，但最终业务链路必须组合测试；
- 多个变更共享一套 E2E 环境。

不适用：
- 单个 CHG 可以独立完成完整流程；
- 多个变更互不依赖且可独立验收/发布；
- 为了形式统一而强制建立集成批次。

Merge-CHG 使用独立集成目录，每个受影响仓库各自创建集成 Worktree/分支。创建时固定成员 CHG ID、仓库、源分支和精确 commit SHA。成员变化必须显式更新集成记录并重新验证。

### 8.1 集成修复

E2E 发现问题后允许直接在 Merge-CHG 集成 Worktree 修复，不强制返回原 CHG Worktree。
- 组合问题作为 Integration Fix，独立提交、独立 Review 和验证。
- 如果确认是某个 CHG 的独立缺陷，可记录来源 CHG 和修复关系；是否回写原 CHG 取决于其后续复用/单独交付需要，不机械要求。
- 集成修复必须进入最终集成 PR，并记录复现、根因、修改和回归证据。
- 集成失败不能直接修改 main。

### 8.2 集成合入

集成通过后，各仓库按各自 Git PR 合入 main。若跨仓需要原子一致性，必须明确合入顺序、兼容窗口和失败回滚策略；不能假设多个 Git 仓库可以原子合并。

## 9. Codex App 方案 A

适用于人工监督和交互式研发。

- Codex App 主项目选择 wt-media-workspace。
- 主控 Session 留在 Workspace，不切换到 Cloud/Agent/Desktop。
- 先由 WT 工具准备 CHG 的多仓 Worktree 和路径映射。
- 每个 CHG 在 Codex App 建立独立 Thread，并将 Thread 工作目录指向该 CHG 的 Workspace Worktree。
- 同一 Thread 可通过 CHG 映射访问其他关联仓库。
- 人工在对应 Thread 持续发指令；关闭 App 后找回原 Thread 和原 Worktree 继续。
- 主 Thread 不天然具备跨独立 Thread 的消息总线和实时状态读取能力；批量控制不能仅靠 Prompt 假设实现。

## 10. Codex CLI 方案 B

适用于批量无人值守。

Workspace 主控通过 WT 调度器启动多个独立 Codex CLI 执行进程。每个 CHG 一个执行 Session，执行根为该 CHG 的 Workspace Worktree，并通过受控目录授权访问该 CHG 的其他仓库 Worktree。

执行器映射至少保存：
- CHG ID、Session ID、执行器类型；
- 工作目录和关联仓库路径；
- PID/进程状态；
- 当前阶段、最近事件和退出码；
- 最后确认的 Git HEAD；
- 最近门禁结果和待恢复动作。

CLI 执行需要使用非交互模式、JSON 事件输出和 Session resume。调度器负责启动、状态收集、消息投递、恢复和有限重试。不能假设单次 codex exec 会自动无限推进全流程。

恢复：
- 电脑/App 关闭不删除 Worktree；
- 进程仍运行则重新附着/观察；
- 进程退出则检查 Session、Git、执行事件和外部副作用，再恢复原 Session 或启动新执行；
- 恢复前核对 Worktree 路径、Git HEAD、dirty state、锁和最近阶段；
- 不确定的外部操作必须先核实结果，不能盲目重放。

首版每个回合显式发起，默认两槽，满额时拒绝并提示重试。CLI 与 App 使用同一原生 UUID。App 接管由 WT 写入租约协调，交还时需先结束回合并让 App 释放线程。直接在 App 发起的非受管写入属于人工协调范围。共享本机集成服务按环境归属串行使用。

## 11. .wt 本地运行状态

Workspace 仓库根下建立 .wt/，作为本机 WT Runtime 状态目录，并加入 .gitignore。它不替代 delivery，不提交个人机器路径、PID、Session ID 或锁文件。

建议结构：

```text
.wt/
├── config/       # 本机运行配置
├── sessions/     # CHG ↔ Codex Session 映射
├── worktrees/    # CHG/Task/Merge 仓库 Worktree 映射
├── batches/      # 批量执行状态
├── locks/        # 进程/仓库/文件域锁
├── logs/         # 调度器与执行器日志
└── state/        # 可恢复运行状态
```

Codex 原生对话历史不复制到 .wt；.wt 只保存 Session ID 和定位信息。CLI Session 是否可直接在 Codex App 中发现/打开，需要以当前 App 版本实测，不能把 CLI resume 能力等同于 App 自动导入能力。

## 12. Skill、CLI 与 Runtime 的职责

- Skill：判断任务类型、澄清需求、规划阶段、选择流程、定义验收、指导 Review/Fix；不实现锁、进程、Worktree 和状态持久化。
- scripts/wt.py：统一 CLI 入口，保持轻量。
- scripts/wt/：WT 工程子系统模块，负责 CHG、Task、Worktree、Execution、Scheduler、Merge 和 Release 命令。
- Runtime：Git Worktree、Codex CLI、进程、锁、状态和日志。
- scripts/release/ 与真实 GitHub Actions 发布流水线先保持现有职责；WT Release 命令调用/编排现有能力，不为目录统一而贸然搬迁真实 CI 脚本。

目标命令（均为目标接口，未实现前不得声称可用）：

```bash
wt status
wt task start
wt task finish
wt chg create
wt chg start CHG-...
wt chg resume CHG-...
wt chg verify CHG-...
wt chg status CHG-... [--repo cloud]
wt chg pr CHG-... --repo cloud [--plan]
wt chg remove CHG-... [--repo cloud] [--plan]
wt worktree list
wt batch start
wt batch status
wt batch report
wt batch resume CHG-...
wt merge create
wt merge verify MERGE-...
wt release prepare
wt release verify
wt release tag
```

目录建议：

```text
scripts/
├── wt.py
└── wt/
    ├── cli.py
    ├── chg/
    ├── task/
    ├── worktree/
    ├── execution/
    ├── scheduler/
    ├── merge/
    └── release/
```

先迁移和收敛现有 scripts/chg/、scripts/lib/change_metadata.py 与测试；保持兼容入口，验证通过后再删除重复实现。不得一次性创建所有空模块。

## 13. Release 治理

Release 与开发交付分离：
- 所有正式代码修复先进入 main；小修复可使用 Quick Task Worktree，不强制创建 CHG；复杂/跨仓修复创建 CHG。
- Release 分支从最新、已确认的 main 创建，不创建 Release Worktree。
- Release 分支是候选快照，不是长期开发分支。
- 候选阶段不创建产品 Tag；可验证候选和最终 Manifest。
- 候选发现缺陷：在独立隔离工作区修复，提交并合入 main；废弃旧候选分支，从最新 main 创建新的 Release 分支，重新验证。
- Tag 是发布冻结点。创建前检查 Workspace 发布分支 SHA、Manifest、Cloud/Agent/Desktop 组件 Tag 和来源 SHA。
- Tag 创建后不可移动、不可覆盖。失败时使用新 RC 序号或新版本号。
- Tag 触发真实 release.yml 流水线；CI 按 Manifest 固定组件 Tag 检出四仓，执行 Build → Verify → Package → Publish。
- 生产部署按真实部署流程执行，制品校验、Cloud 部署、客户端安装和真实业务验收分别记录。
- 不从 CHG 或 Merge-CHG 工作区直接发布；不把 RC 包改名为正式包。

当前发布实现见 [Workspace 发布工具](../../../scripts/release/README.md)及其 `submit_tag.py`、`manifest.py`、`publish.sh`、`submit_component_tag.py` 与 `.github/workflows/release.yml`。当前 submit_tag.py 在 stable --push 时从 main HEAD 创建 release/<tag> 并创建产品 Tag；release.yml 由 Tag 触发。候选阶段与 Tag 冻结的拆分需要后续实现调整，不能只改文档宣称已具备。

## 14. 执行安全与恢复边界

- 默认每个 CHG 一个写入执行器；同一文件/模块的并行写入必须明确分区或加锁。
- 不允许两个进程同时控制同一个 Worktree。
- 不允许自动清理 dirty Worktree。
- 外部副作用（生产部署、真实平台发布、删除数据、凭据操作）需要独立授权和回读确认。
- 自动重试设最大次数；区分瞬时失败、代码失败、环境失败和需要业务裁决的失败。
- 进程退出不等于任务完成；以实际 Git、测试报告、PR、CI 和验收证据为准。
- 主控 Session 可以继续与用户对话；独立 Thread/CLI Session 需要由 App 或调度器显式管理，不假设 Session 之间自动通信。

## 15. 验收标准

本治理机制达到可用状态至少满足：

1. 四仓主目录与共同父目录能被可靠识别。
2. 一个跨仓 CHG 自动创建正确的多仓 Worktree。
3. 两个 CHG 同时执行时互不切换、覆盖或共享可写目录。
4. 一个 Workspace 主控 Session 能通过映射修改多个关联仓库。
5. Codex App Thread 能在对应 Workspace Worktree 中持续工作。
6. CLI 可启动独立 Session，记录 ID、事件和退出码，并能恢复。
7. 关闭 App/终止进程/重启电脑后，能安全恢复任务。
8. Quick Task 不创建 CHG 但有 Worktree 和最小交付记录。
9. 单 CHG 可独立完整交付；多 CHG 可选择 Merge-CHG。
10. Merge-CHG 固定成员 SHA，支持集成修复和组合 E2E。
11. Release 候选不提前创建 Tag；Tag 创建后不可变。
12. 所有目标命令有单元测试、Git 临时仓库集成测试和失败恢复测试。
