# WT Media 多仓研发交付与发布治理方案

> 状态：方案待评审  
> 适用范围：wt-media-workspace、wt-media-cloud、wt-media-agent、wt-media-desktop  
> 主控入口：wt-media-workspace  
> 本文性质：目标工作机制与实施依据；未实现的命令、目录和能力均为设计，不代表当前已具备。

## 1. 目标与设计原则

本方案解决多仓持续迭代中的任务隔离、跨仓协作、并行执行、集成验收、Codex 会话恢复和发布冻结问题。

目标不是建设新的 Agent 平台，而是在现有 Git、Codex App、Codex CLI、CHG、CI 和发布脚本之上，建立一套轻量、可恢复、可验证的研发控制机制。

核心原则：

1. **一个业务变更，一个 CHG。** 跨 Workspace、Cloud、Agent、Desktop 的同一需求不拆成互相独立的 CHG。
2. **Workspace 是唯一主控入口。** 用户在 Workspace 的 Codex Session 中讨论、规划和发起任务；不要求为每个运行仓库另开主 Session。
3. **一个执行单元，一个隔离工作区。** Quick Task、CHG、Merge-CHG 各自使用独立 Worktree；每个受影响仓库在该执行单元下有自己的 Git Worktree。
4. **一个 CHG 可以修改多个仓库。** 同一个 Workspace 主控 Session 可按仓库映射进入多个关联 Worktree。
5. **代码状态与会话状态分离。** Git 保存代码和提交；Codex 保存对话；CHG 保存正式范围与验收；Workspace 的 `.wt/` 保存本机运行索引和调度状态。
6. **确定性操作交给脚本。** Worktree、路径解析、锁、进程、Session 索引、依赖调度、验证命令由工程脚本完成；Skill 负责指导 Agent 判断和调用，不承载核心状态机。
7. **先可靠，再无人值守。** 先让单 CHG 和多仓 Worktree 可靠，再支持 App 多 Thread，最后增加 CLI 批量调度。
8. **门禁以证据为准。** Agent 的文字回执不能替代 Git 状态、命令退出码、测试报告、PR 状态和人工验收。

## 2. 仓库职责与工作目录

### 2.1 四仓职责

| 仓库 | 职责 |
|---|---|
| wt-media-workspace | 系统级产品/架构/契约治理、CHG、Skill 源、研发控制工具、跨仓交付 |
| wt-media-cloud | Go 后端、HTTP API、数据、Cloud Runtime、唯一 Vue 业务前端与原型 |
| wt-media-agent | Python 本地执行、浏览器自动化、Profile、Cookie、本地文件及受控执行 |
| wt-media-desktop | Tauri/Rust Runtime、系统桥、Sidecar 生命周期、桌面打包 |

Workspace 是中控，不承载运行时代码；运行仓不反向依赖 Workspace 的运行时文件。

### 2.2 Worktree 物理位置

四个仓库的共同父级作为本机工程根目录。Worktree 统一放在该父级的 `.worktrees/`，不放进任何 Git 仓库内部：

```text
wt-media/
├── wt-media-workspace/          # 主工作目录；Codex 主入口
├── wt-media-cloud/              # 主工作目录
├── wt-media-agent/              # 主工作目录
├── wt-media-desktop/            # 主工作目录
└── .worktrees/
    ├── TASK-.../
    │   └── wt-media-cloud/
    ├── CHG-.../
    │   ├── wt-media-workspace/
    │   ├── wt-media-cloud/
    │   └── wt-media-agent/
    └── MERGE-.../
        ├── wt-media-workspace/
        ├── wt-media-cloud/
        ├── wt-media-agent/
        └── wt-media-desktop/
```

规则：

- Codex App / CLI 的主控工作目录始终选择 `wt-media-workspace`，不选择共同父目录。
- 仅为 CHG 的 `affected_repos` 创建对应仓库 Worktree；未受影响仓库不创建。
- 同一个 CHG 的多个仓库 Worktree 放在同一个 CHG 目录下，使用同一个 CHG ID 和相互关联的任务上下文。
- `.worktrees/` 是 Git Worktree 的工作树容器，不是复制仓库；每个子目录分别属于对应源仓库。
- 主工作目录保留为日常控制入口，不允许 CHG 执行器通过 `git switch` 在主工作目录上切换任务分支。
- Worktree 分支命名可统一为 `chg/<CHG-ID>`、`task/<TASK-ID>`、`merge/<MERGE-ID>`；不同 Git 仓库各自拥有同名分支，不代表它们是一个 Git 仓库。

### 2.3 路径映射

现有 `config/repository-map.yaml` 是主工作区仓库路径映射。Worktree 模式不能把主工作区相对路径直接当作 CHG Worktree 路径。

Worktree Manager 必须：

1. 从 Workspace 主仓库定位共同工程根目录；不能仅依赖当前 shell 的工作目录。
2. 读取唯一的 `config/repository-map.yaml`，解析四个主仓库的真实 Git common-dir 和路径。
3. 按 CHG ID 和仓库名计算/登记 Worktree 路径。
4. 在创建后通过 Git 验证 Worktree 实际绑定的仓库、分支和 HEAD。
5. 为每个执行单元生成本地 `workspace-map.json`，明确列出任务 ID、仓库、Worktree 绝对路径、分支、基线 SHA 和创建时间。
6. 所有 wt 命令和 Codex 执行器均读取同一映射，不得自行拼接或猜测仓库路径。

注意：Workspace Worktree 中的 `../wt-media-cloud` 在约定目录结构下可能恰好解析到同一 CHG 的 Cloud Worktree，但这只是路径布局带来的结果，不能作为唯一定位协议。正式实现必须通过 Worktree Map 验证，避免目录布局变化后静默指向主仓库。

## 3. 任务分类：Quick Task 与 CHG

不是所有工作都创建 CHG。管理成本应与风险、范围和交付复杂度匹配。

### 3.1 Quick Task（轻量任务）

适用：

- 明确的小 Bug、小范围样式/文案修正；
- 单仓、局部、低风险修改；
- 不改变公共 Contract、系统架构、数据模型或跨仓行为；
- 验收方式简单且可在短时间内完成。

机制：

- 不创建正式 CHG 编号和 `delivery/active/CHG-*/` 记录。
- 创建独立 Task Worktree，使用本地任务 ID（例如 TASK 时间戳/序号）。
- 记录最小任务描述、受影响仓库、基线 SHA、验证命令、最终提交 SHA 和结果。
- 完成后按仓库 PR/合入规则交付，或明确保留为未合入状态。
- 不要求建立 `plan.md`、`checkpoint.md`、`evidence/` 等 CHG 文档。

升级为 CHG 的条件：

- 执行中发现需要跨仓修改；
- 修改公共 API、Contract、数据结构或系统架构；
- 需求边界或验收场景显著扩大；
- 需要多个执行器长期接力或复杂 Review；
- 发现与其他变更有硬依赖；
- 变更风险超出 Quick Task 的简单验证能力。

升级时应保留已完成提交和证据，将任务关联到新 CHG；不得丢弃已完成工作或无说明地复制代码。

### 3.2 CHG（正式交付单元）

以下情况创建 CHG：

- 中大型业务功能或需要正式产品/交互验收的变更；
- 跨仓修改；
- 架构、Contract、数据迁移、公共组件或基础设施调整；
- 需要完整编码、测试、Review、浏览器走查、E2E 的变更；
- 多执行器协作或需要可恢复的长期交付；
- 需要正式记录验收、风险和依赖的修复。

创建入口应由命令自动生成编号和模板，用户不手工分配编号。独立治理事项可使用现有 `parent: none`，本阶段不新增 Initiative/专项编号体系。

### 3.3 风险与流程

沿用 CHG 现有 L/M/H 风险字段，但风险只决定验证深度，不决定是否允许跳过必要流程。

- L：定向测试、必要的本仓检查和 Review。
- M：本仓完整测试、相关集成测试、关键业务场景。
- H：跨仓验证、Contract 检查、浏览器走查、E2E、真实环境边界和正式证据。

不能把默认风险值当作任务风险评估；创建时需根据影响面确认。

## 4. CHG 数据模型与生命周期

### 4.1 单一事实来源

- `delivery/active/<CHG-ID>/change.md`：CHG 唯一正式状态和范围来源。
- `plan.md`：仅当技术方案复杂到 change.md 无法清晰表达时创建。
- `checkpoint.md`：仅用于长任务或跨执行器接力。
- `evidence/`：按风险和验收需要保存可追溯证据。
- `status/<repo>.md`：只有需要多个仓库独立并行执行/交接时才使用；不为单仓或单主控跨仓执行机械创建。
- `.wt/`：本机运行索引，不是 CHG 正式事实源。

继续使用现有状态词汇：`DISCUSSION / PLANNED / IMPLEMENTING / VERIFYING / DONE / SUPERSEDED`。不得另造一套同义状态。

### 4.2 生命周期

```text
DISCUSSION → PLANNED → IMPLEMENTING → VERIFYING → DONE
       └──────────────→ SUPERSEDED（被替代且明确记录替代项）
```

- DISCUSSION：方案/范围仍在讨论，不得启动正式实现。
- PLANNED：范围、受影响仓库、验收标准和依赖已确认，可启动。
- IMPLEMENTING：工作区已准备，正在编码和本仓验证。
- VERIFYING：编码完成，正在 Review、Fix、集成验证或验收。
- DONE：验收条件满足、必要 PR/合入证据齐全、正式事实已回写，才允许归档。
- SUPERSEDED：被明确替代；必须保留替代关系，不得用于普通暂停。

CHG 完成不是“Agent 已经回复完成”。每个 Done When 都必须对应可检查的结果和证据。

### 4.3 创建与启动

建议命令（目标接口，当前未实现）：

```bash
wt chg create
wt chg inspect CHG-...
wt chg start CHG-...
wt chg resume CHG-...
wt chg verify CHG-...
wt chg close CHG-...
```

创建时：

1. 自动生成唯一 CHG ID 和 change.md。
2. 明确 Change、范围/不做什么、Done When、风险、affected_repos、depends_on。
3. 引用已有产品、架构、Contract、Decision 和设计结论，不复制正文。
4. 确认是独立交付还是预期进入 Merge-CHG 集成批次；可在执行规划阶段调整。
5. 创建后状态为 PLANNED，用户未确认的讨论不能自动进入执行。

启动时：

1. 检查 CHG 状态、依赖和范围。
2. 检查所有受影响主仓的 Git 状态；未提交修改不得被自动覆盖或迁移。
3. fetch 远端并确认基线；不得在过期 main 上悄悄创建工作分支。
4. 为 affected_repos 创建 Worktree。
5. 写入 Worktree Map 和本地执行状态。
6. 生成 CHG 上下文入口。
7. 确认执行锁后才启动 Codex。

### 4.4 跨仓 CHG

同一业务需求涉及多个仓库时只创建一个 CHG：

- 一个 CHG ID；
- 一个统一目标、范围、依赖和验收标准；
- 每个受影响仓库一个独立 Worktree；
- 每个仓库的 Git 提交分别保留；
- Workspace 主控 Session 在一个会话中跨仓访问；
- 不要求每个仓库单独启动 Codex 主 Session；
- 同一个 CHG 的跨仓实施可按依赖串行，也可在边界明确时由子 Agent 并行；同一文件/共享 Contract 同一时间只能有一个写入责任方。

跨仓契约遵循提供方先明确、消费者再实现；若确实需要共同调整，先确定兼容策略和变更顺序。增加受影响仓库时，必须先更新 CHG 的 affected_repos、Worktree Map 和验证计划，再修改代码。

## 5. Worktree、执行锁与恢复

### 5.1 Worktree 生命周期

- 创建：从确认的远端基线创建任务分支和 Worktree。
- 检查：校验路径、Git common-dir、分支、HEAD、dirty 状态。
- 使用：仅在当前执行单元的 Worktree 内修改。
- 恢复：优先复用已有 Worktree，不因 Session 中断重新创建。
- 清理：仅在 CHG/Task 已完成且提交、PR、证据和状态确认后执行；清理前展示将删除的路径和未提交内容。
- 异常：Worktree 缺失时根据登记的仓库、分支和 SHA 重建；若存在未提交内容或无法确认来源，停止自动清理并要求人工处理。

### 5.2 执行锁

锁至少分两层：

- 执行单元锁：防止同一个 CHG 被多个写入执行器同时接管。
- 仓库/资源锁：保护共享 Contract、同一 Worktree、测试数据库、浏览器 Profile、固定端口、共享测试账号等资源。

锁记录持有者、任务 ID、Session ID、PID、创建时间、心跳/最后确认时间和过期策略。不能仅凭 PID 不存在就删除锁；应同时核对进程、Session 和 Worktree 状态。过期锁采用人工确认或可验证的恢复流程释放。

### 5.3 Codex App 与 CLI 共用机制

方案 A 和方案 B 使用同一 CHG、Worktree 和运行状态模型。

**A：Codex App 多 Thread**

- 用户在 `wt-media-workspace` 打开主控项目。
- 通过 wt 工具准备 CHG 多仓 Worktree。
- 在 App 中为任务创建独立 Thread，并将 Thread 的工作目录指向该 CHG 的 Workspace Worktree。
- Thread 通过该工作树中的映射访问同 CHG 的 Cloud/Agent/Desktop Worktree。
- 人工在对应 Thread 持续发指令、查看过程和接管。
- 主 Thread 可继续处理规划，但不能假设不同 Thread 自动互相通信或主 Thread 自动获得其他 Thread 的完整实时状态。

**B：Workspace 主控 + Codex CLI**

- 用户仍只在 Workspace 主控入口发起批量执行。
- Batch Scheduler 按依赖准备 Worktree，并为每个 CHG 启动独立 Codex CLI 执行进程。
- 每个进程使用独立工作目录、授权的关联目录、独立 Codex Session 和执行记录。
- Scheduler 收集 JSON 事件、进程状态、最终消息、退出码、Git HEAD 和验证报告。
- 后续通过原 Session 恢复执行；给某个 Session 追加指令需要明确的消息投递机制，不能把 `codex exec resume` 误认为跨 Session 消息总线。
- 不以不受限制的 YOLO/全权限模式作为默认安全策略；无人值守权限必须预先配置，生产副作用和关键人工决策仍有门禁。

Codex App 是否能直接发现/打开某个 CLI Session，必须在当前安装版本中做实测。CLI 原生 Session 可恢复，不等于 App 必然自动展示；不得把此能力作为未验证前提。

### 5.4 本地运行状态目录 .wt

Workspace 根目录下建立本地运行目录：

```text
wt-media-workspace/.wt/
├── config/       # 本机运行配置（不含密钥）
├── sessions/     # CHG/TASK 与 Codex Session 索引
├── worktrees/    # 各执行单元的多仓 Worktree Map
├── batches/      # Batch 与 Merge-CHG 运行状态
├── locks/        # 执行锁
├── logs/         # 调度器与进程日志
└── state/        # 可恢复的调度检查点
```

整个 `.wt/` 加入 Git 忽略。不得把 Session 对话全文复制到这里；Codex 原生 Session 存储仍是对话来源。`.wt/` 仅保存 Session ID、执行器、路径、PID、阶段、时间、最后确认 SHA、锁和结果索引。敏感凭据不得写入。

电脑关机或 Codex 关闭后，恢复顺序：

1. 读取正式 CHG 状态。
2. 读取 `.wt/` 执行索引。
3. 检查进程是否仍运行。
4. 检查 Codex Session 是否可恢复。
5. 检查 Worktree 是否存在、分支/HEAD/dirty 状态是否匹配。
6. 检查最后一个已完成门禁和未完成外部副作用。
7. 恢复原 Session；若 Session 不可用，创建新执行 Session，并从 CHG/checkpoint/日志接续，不伪造原对话历史。

## 6. 多 CHG 并行与依赖

### 6.1 并行原则

- 多个独立 CHG 可并行，每个 CHG 使用自己的多仓 Worktree。
- 同一 CHG 默认由 Workspace 主控 Session 负责；只有任务边界明确时才并行派发子 Agent。
- 不同 CHG 即使修改同一仓库，也因 Worktree 隔离而不直接覆盖文件；但共享 Contract、数据库迁移、公共组件、全局配置等仍需依赖或资源锁管理。
- 依赖关系使用 DAG 管理，不能只按创建时间顺序。
- 并发数受本机资源、测试环境容量和用户设定限制。

### 6.2 硬依赖与软依赖

- **硬依赖**：前置变更未合入 main 前，后续 CHG 不得开始依赖该变更的实施。
- **软依赖**：可先做不依赖前置结果的探索、设计、独立代码或测试准备；依赖接口的实现、集成和最终验收必须等待前置完成。
- 共享基础设施或 Contract 变更应先形成明确提供方提交，再推进消费者。

依赖校验需要确认前置 CHG 的 PR 已 MERGED，且记录的合入提交在相应仓库 main 历史中；不能只依赖本地 main 或归档目录是否存在。

### 6.3 同仓冲突

Worktree 解决物理文件覆盖，不自动解决语义冲突。调度器应在启动前基于 CHG 范围、受影响目录/文件、共享 Contract 和资源声明做冲突提示。冲突不明确时先串行或人工裁定，不引入庞大的人工 Conflict Matrix 表单。

## 7. 两种交付模式：独立 CHG 与 Merge-CHG

### 7.1 独立交付模式（默认）

适用于单个 CHG、工作量不大、业务链路可独立验收、无需大规模并行组合的情况。

```text
CHG Worktree
→ 编码与单元测试
→ 自测
→ 独立 Review
→ Fix 与复审
→ 浏览器走查
→ E2E（按风险和实际影响）
→ PR
→ 合入各受影响仓库 main
→ 更新 CHG 证据与状态
→ DONE/归档
```

跨仓 CHG 可以对应多个仓库 PR，但仍是一个逻辑 CHG。所有相关仓库的必要 PR 均合入并完成整体验收后，CHG 才能 DONE。

### 7.2 Merge-CHG 集成模式（按需）

适用于多个独立 CHG 并行开发、分批 Review、最终需要组合验收或统一合入的场景。不是所有 CHG 的必经节点。

Merge-CHG 是一个集成批次，不替代成员 CHG。每个参与成员必须记录：

- CHG ID；
- 每个仓库的精确源提交 SHA；
- 对应 PR/Review 状态；
- 集成分支和集成提交；
- 测试结果与失败记录。

由于四个组件是四个独立 Git 仓库，Merge-CHG 在共同父目录下创建一个批次目录，每个受影响仓库各自创建独立 Worktree 和集成分支。

流程：

1. 确认成员 CHG 已完成各自编码、必要单测和独立 Review。
2. 创建 Merge-CHG，锁定成员清单和源 SHA。
3. 在各仓库集成 Worktree 汇总对应成员提交；不直接污染主工作目录或 main。
4. 解决组合冲突，构建固定的四仓/多仓集成组合。
5. 执行集成测试、真实浏览器走查和完整 E2E。
6. 若发现组合问题，允许直接在 Merge-CHG 集成区做 Integration Fix；每个修复单独提交、Review 和记录。
7. 若缺陷明确属于某个成员 CHG 且需要该 CHG 单独复用/交付，再决定是否回写源 CHG；不强制所有集成修复回搬。
8. 所有门禁通过后，为每个受影响仓库创建最终集成 PR，按仓库分别合入 main。
9. 所有仓库合入和组合验收完成后，关闭 Merge-CHG，并更新成员 CHG 的集成/合入证据。

Merge-CHG 不是跨仓单一 Git PR；每个仓库仍然有自己的 PR 和合入提交。

### 7.3 集成失败和恢复

- 失败必须保留复现步骤、日志、测试报告、参与 SHA 和环境版本。
- Integration Fix 只在集成 Worktree 修改，不直接改成员 Worktree。
- 修复后重新运行失败测试和受影响回归；影响面不明确时扩大到完整 E2E。
- 更新集成成员提交或修复 SHA 时必须留下批次记录。
- 集成批次不得在成员源提交变化后静默继续使用旧测试结论。

## 8. Review、Fix、QA 与人工介入

研发阶段按统一流程推进：

```text
需求澄清
→ 原型/交互设计（需要时）
→ 架构与任务拆解
→ 编码
→ 单元测试
→ 开发自测
→ 独立 Review
→ Fix
→ 复审
→ 浏览器走查
→ E2E
→ 人工验收（需要业务判断时）
→ PR 合入
```

规则：

- Review 与实现应尽量由不同执行角色承担，不能让实现 Agent 自己宣布 Review 通过。
- Review 问题必须有严重级别、文件/行、理由和修复建议。
- Fixer 只处理已确认问题；修复后必须重新执行相关测试和复审。
- 浏览器走查必须使用真实运行页面和可追溯截图/记录，不能用静态代码检查代替。
- E2E 结果必须记录环境、版本组合、测试数据和真实退出结果。
- 人工关口只用于产品取舍、视觉判断、生产副作用授权和无法自动验证的业务验收，不把所有阶段都变成人工审批。
- 自动化重试必须有次数上限、失败分类和升级条件；遇到权限、真实账号、安全验证、生产数据和不确定外部副作用时停止自动操作并报告。

## 9. Release：从 main 到 Tag 的发布冻结机制

### 9.1 与开发交付分离

- 所有开发变更先通过独立 CHG 或 Merge-CHG 合入 main。
- Release 不从开发 CHG 或 Merge-CHG 分支直接发布。
- Release 分支不作为长期开发分支，不承接普通业务修复。
- 本方案沿用现有发布脚本和 GitHub Actions；不因本次 CHG 治理重写真实发布流水线。

### 9.2 当前真实发布链路（按现有代码）

当前 Workspace 实际机制包括：

- `scripts/release/submit_tag.py`：校验 Manifest、当前 Workspace 分支/提交、远端组件 Tag；正式版要求当前分支为 main；`--push` 时创建 `release/<产品Tag>` 分支并创建/推送产品 Tag。
- `releases/manifests/<产品Tag>.yaml`：固定产品版本、RC/stable 通道、环境、Cloud origin、Cloud/Agent/Desktop 组件 Tag 和构建目标。
- `.github/workflows/release.yml`：产品 Tag push 触发；按 Manifest 固定组件 Tag 检出四仓源码，构建、验证、打包并上传制品。
- `scripts/release/publish.sh`：校验 SHA256 和资产集合，创建 GitHub Release；RC 公开为 Pre-release，stable 在工作流后续步骤自动公开。
- 现场操作见 [Cloud 部署手册](https://github.com/piqiu96/wt-media-cloud/blob/main/deploy/DEPLOYMENT.md)，按本次制品和有效 profile 执行。

本方案不把 ADR 文本当作真实脚本行为的替代；后续修改以当前脚本、Manifest、Workflow 和服务器部署说明为准，并同步修正文档。

### 9.3 Release Branch 与 Tag 的时机

- Release Branch 是候选快照，不是发布冻结本身。
- 候选阶段可以验证和检查 Manifest，但不得创建产品 Tag。
- 发现缺陷时，在隔离的本地代码目录中修复；按范围决定 Quick Task 或 CHG。修复提交并合入 main。
- 废弃旧候选，从最新 main 重新创建 Release Branch，重新检查候选和 Manifest。
- **Tag 只在候选确认、四仓组件 Tag、Manifest、版本组合和发布输入全部确认后创建。Tag 是不可逆发布冻结点。**
- Tag 创建后不得移动或覆盖。失败时使用新的 RC 序号或新的版本号。
- 当前 `submit_tag.py` 的 stable 逻辑会从 main 创建 `release/<tag>` 并推送，再推产品 Tag；未来若把候选准备、验证、Tag 三个动作拆为显式命令，必须先同步调整脚本和 Workflow 的真实行为，不允许只改文档。
- Release Branch 创建后、Tag 创建前发现缺陷：修复 main，废弃旧 Release Branch，从最新 main 重新创建候选；不在旧候选分支持续追加业务修复。
- Tag 创建后发现缺陷：原 Tag/制品不修改；修复进入 main，重新发布新的 RC/版本。

### 9.4 发布门禁

Tag 前至少确认：

- Workspace main 与远端同步，发布变更已合入；
- Manifest 已提交并与目标产品 Tag 命名匹配；
- Cloud、Agent、Desktop 组件 Tag 均存在且指向预期提交；
- 四仓 Compare 差异已检查；
- 候选版本的构建输入、环境和 Cloud origin 正确；
- 候选验证通过；
- 本次 Tag 尚不存在。

Tag 后以实际 CI 运行结果、发布资产集合、SHA256、build-info、版本信息和目标环境验收作为发布证据。构建成功不等于服务器部署成功；部署成功不等于真实业务验收通过。

## 10. Skill、脚本和调度器的职责

### 10.1 工程脚本归属

确定性基础设施放在 Workspace 的 `scripts/wt/`，不放进 Skill 目录：

```text
scripts/
├── wt.py                    # 统一 CLI 入口，保持轻量
└── wt/
    ├── cli.py
    ├── core/                # 配置、仓库发现、日志、错误
    ├── chg/                 # CHG 生命周期
    ├── task/                # Quick Task
    ├── worktree/            # Worktree 创建、映射、检查、清理
    ├── execution/           # Codex CLI 适配、Session、进程
    ├── scheduler/            # 批量调度、依赖、锁、恢复
    ├── merge/               # Merge-CHG 集成
    └── release/             # 发布入口适配；复用现有 scripts/release
```

以上是目标职责划分，不要求一次性建立空目录。只在对应能力实施时新增模块。

现有 `scripts/chg/`、`scripts/lib/change_metadata.py`、`scripts/release/` 和验证器先保持工作；迁移时逐步移动、更新引用和测试，禁止重复实现两套状态机。

### 10.2 wt.py

`scripts/wt.py` 是统一 CLI 入口，只负责参数解析和分发，不承载具体业务逻辑。

目标命令（示意，实施后以 `--help` 为准）：

```bash
wt status
wt task start / finish / status
wt chg create / inspect / start / resume / verify / close / remove
wt worktree list / inspect
wt batch start / status / report / resume / message / pause / stop
wt merge create / inspect / assemble / verify / close
wt release prepare / verify / tag
```

不得在能力尚未实现前把这些命令写成已可用的操作手册。

### 10.3 Skill

Skill 放在 Workspace 的 `skills/`，是 Agent 的工作方法和流程约束：

- 何时使用 Quick Task 或 CHG；
- 如何澄清需求、读取事实和制定范围；
- 如何选择独立交付或 Merge-CHG；
- 每个阶段的输入、输出和完成条件；
- 如何调用 `wt` 工具；
- 哪些问题需要人工裁定；
- 如何报告真实执行结果。

Skill 不自行管理 PID、文件锁、Git Worktree、Session 数据库或调度状态。可以包含只服务该 Skill 的小型辅助脚本，但通用调度器必须留在 `scripts/wt/`。

Skill 命名前缀治理在仓库清障阶段单独实施；本方案不预先假定最终 Skill 清单和命名已完成。

### 10.4 调度器的最小能力

Batch Scheduler 第一版只需：

1. 读取 Active CHG 和依赖；
2. 检查是否可启动；
3. 创建/复用 Worktree；
4. 启动独立 Codex CLI Session；
5. 保存 Session ID、PID、工作目录和 Git SHA；
6. 读取执行事件和最终结果；
7. 按依赖推进、有限重试和暂停；
8. 支持恢复、状态查询和报告；
9. 在独立交付或 Merge-CHG 之间分流。

不先建设 Web Dashboard、远程 Agent 平台、复杂队列服务或自定义对话数据库。

## 11. 验收标准

### Worktree 与路径

- 四个仓库的主目录不被 CHG 启动/恢复操作切换分支。
- 同一 CHG 能按 affected_repos 创建多个正确的 Worktree。
- 任意执行入口均能解析同一 Worktree Map。
- Worktree 删除、重建、dirty、detached、分支丢失等情况有安全处理。
- 主工作目录与其他 CHG 的文件不会被误修改。

### CHG 与 Quick Task

- Quick Task 不产生 CHG 正式记录，但有本地隔离和可追溯提交/测试结果。
- Quick Task 可安全升级为 CHG。
- 跨仓业务变更只使用一个 CHG ID。
- CHG 状态转换、依赖、风险和 Done When 有校验。
- DONE 前必须满足所有受影响仓库的交付条件。

### App / CLI

- App Thread 能在指定 Workspace Worktree 中持续工作，并访问该 CHG 的关联仓库。
- CLI 可以独立启动多个 CHG，且每个进程工作目录和写入范围正确。
- CLI Session 可在进程结束/机器重启后按原生 Session ID 恢复，或有明确的新 Session 接续方案。
- App 是否能发现 CLI Session 需在目标 Codex 版本实测。
- 状态报告能区分进程结束、任务完成、Review 通过、E2E 通过和已合入。

### 并行与集成

- 无依赖 CHG 可以并行；硬依赖不会提前执行依赖实现。
- 同一执行单元不会出现两个未协调的写入执行器。
- 多 CHG 集成固定成员 SHA，集成修复可追溯。
- E2E 失败可以在 Merge-CHG 直接做 Integration Fix。
- 集成完成后按仓库分别创建 PR，不能假设跨仓只有一个 Git PR。

### Release

- Release 候选阶段不自动创建产品 Tag。
- 候选缺陷修复进入 main，旧候选废弃并从最新 main 重建。
- Tag 创建前执行完整冻结校验。
- Tag 创建后不可移动/覆盖。
- 发布验证区分 CI 制品、服务器部署、客户端安装和真实业务验收。

## 12. 实施边界

本方案获批后，实施必须分批推进：

- 第一批：CHG/Worktree 路径与隔离修复，不并行开展其他治理。
- 第二批：恢复/执行状态和 Codex App 多 Thread 使用。
- 第三批：Codex CLI Session 管理和 Batch Scheduler。
- 第四批：Merge-CHG 集成与自动化验收。
- 第五批：Release 命令和实际流水线门禁对齐。

每批都应有独立 CHG、测试和可回退提交。不得一次性重写现有 `scripts/wt.py`、Delivery 状态、Skill 分发和 Release 流水线。
