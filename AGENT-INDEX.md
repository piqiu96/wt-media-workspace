# WT Media Workspace Agent Index

本文件定义 `wt-media-workspace` 的长期 Agent 工作规则，以及 WT Media 多仓之间的任务路由、上下文协作和 Delivery 规则。

系统级 Product、Architecture、Contract、Decision 和 Delivery 由 Workspace 维护；Cloud、Agent、Desktop 的本仓工程规则由各自 `AGENT-INDEX.md` 维护。

本文件不复制产品、架构、协议或运行仓规则，也不记录当前 Milestone、CHG、临时任务状态和本机路径。


## 1. Workspace 与关联工程

`wt-media-workspace` 是 WT Media 的研发控制中心（Engineering Control Plane），负责系统级知识、决策、交付和跨仓协作，不承载运行时代码。

| 仓库 | 主要职责 |
| --- | --- |
| `wt-media-workspace` | Product、Architecture、Contract、Decision、Delivery、AI 协作规则 |
| `wt-media-cloud` | 业务事实、Backend、HTTP API、数据、Cloud Runtime，以及 Cloud Web / Desktop 共用的 Vue 业务源码 |
| `wt-media-agent` | 运营电脑上的本地执行、浏览器自动化、Profile、Cookie、本地文件及其他受控执行 |
| `wt-media-desktop` | Tauri Runtime、系统桥、Local Agent Sidecar 生命周期和安装包 |

任务按实际能力和代码 Ownership 路由，不根据页面名称、产品名称或需求表述机械分仓。

关联工程物理路径统一从：

`config/repository-map.yaml`

读取。

文档和脚本不得维护第二份固定工程路径。


## 2. 核心边界

- Workspace 不存放运行时代码，也不能成为 Cloud、Agent 或 Desktop Runtime 的运行时依赖。
- 运行时代码只修改在其所属工程，不复制到 Workspace。
- 用户讨论、分析、建议和假设不自动进入实施范围；实施以当前明确指令和已确认的 Delivery / Decision 为准。
- 不实现 Delivery 中明确排除的范围。
- `.ai/CURRENT_CONTEXT.md` 是生成内容，禁止手工维护第二份执行快照。
- `skills/` 是 Skill 源目录；分发到各 Harness 的 Skill 副本不手工修改。
- 不建立第二套 Delivery、任务状态或临时上下文系统。


## 3. 系统事实来源

不同类型的信息由不同位置负责，不设置一套覆盖所有内容的全局优先级。

| 位置 | 负责内容 |
| --- | --- |
| `docs/README.md` | 文档树入口：目录索引、标记和校验规则；分类与冲突细则指向 `docs/standards/文档与知识事实治理规范.md` |
| `docs/` | 当前有效的正式事实，以及明确标识、完成承接后退出的设计工作稿；不保存旧版本和过程历史 |
| `docs/design/` | 当前设计工作稿：探索、评审和待回写结论；正式内容由原 Owner 承接后移除，不是第二套 PRD 或 Delivery |
| `docs/product/` | 产品需求、用户场景、功能目标和产品验收 |
| `docs/engineering/architecture/` | 系统架构、模块边界、分层和通信设计 |
| `docs/engineering/specs/` | 长期有效的专题工程设计 |
| `docs/standards/` | 跨领域的研发、设计、产品与文档实践规范；代码演进细则在此维护 |
| Cloud `web/example/` | 最终原型与公共参考的唯一维护位置：`common/`公共示例、`proto/`最终业务原型；不保存 Design 工作稿，正式应用不依赖预览 |
| `docs/contracts/` | 跨仓 API、协议、Event Schema 和数据契约 |
| `docs/decisions/` | 已确认的架构选择、技术取舍和 ADR |
| `docs/devops/` | 端口与部署总账：各组件监听端口、连接链路和本地/线上接法的索引 |
| `delivery/active/` | 当前正在执行的 CHG；只含当前交付事实 |
| `delivery/planned/` | 已确认但尚未启动的交付项；不属于历史 |
| `delivery/milestones/` | 当前 Milestone 的业务闭环定义；不存开发流水账 |
| `delivery/completed/` | 确有追溯价值的已完成交付记录；历史，默认不加载 |
| `delivery/reports/` | 阶段审计与专项检查报告；结论回写正式事实源，默认不加载 |
| `config/` | 仓库映射、Skill 分发、Contract 映射和发布配置等治理配置 |
| `skills/` | Claude Code / Codex Skill 源文件 |
| `scripts/` | 上下文生成、Skill 分发和治理校验工具；按用途分层，逐文件用途见 `scripts/README.md` |
| `bin/` | 本地开发环境统一启停入口 |

历史分析、旧 Evidence 和已完成 Delivery 不作为当前任务的默认依据。

分析结果只有在进入 Product、Architecture、Contract、Decision 或 Delivery 后，才成为正式项目事实。需求探索和 Design 过程不长期入库；最终体验由 Cloud 原型表达。

当前事实与历史冲突按事实归属裁定，不设产品/工程/实现的全局顺序；细则见 `docs/standards/文档与知识事实治理规范.md` §4。


## 4. 上下文加载

采用渐进式加载，不要求所有任务读取固定材料。

### 普通分析和小修改

从当前问题开始，只读取解决问题需要的文档、代码和测试。

用户只需提供当前问题、期望变化及特别限制，无需重复已有背景或填写完整任务模板。AI 按任务从正式事实源补齐必要上下文。

不因为存在 Workspace 或 `.ai/CURRENT_CONTEXT.md` 就自动创建 CHG。

### CHG 任务

先读取当前 CHG，再根据：

- CHG 的目标与范围；
- References；
- 实施过程中实际发现的依赖；

读取相关 Product、Architecture、Contract、Decision 和代码。

References 是优先入口，不限制任务确实需要的进一步查证。

### 涉及运行仓

进入目标工程时：

1. 使用当前 Harness 对应的入口文件；
2. 读取该仓 `AGENT-INDEX.md`；
3. 目标位置不明确时读取 `DIRECTORY_MAP.md`；
4. 再进入目标代码、直接依赖、调用方和相关测试。

Workspace 不复制运行仓局部规则。

### 默认不加载

默认不做：

- 全量代码扫描；
- `delivery/completed/` 扫描；
- `delivery/reports/` 扫描；
- 历史分析和旧 Evidence 扫描；
- `.ai/WORK_STATE.md` 中未经确认的推测；
- 全量 Skills 源码扫描；
- 与任务无关的工程扫描；
- 构建、缓存、临时和生成目录扫描。

任务确实需要扩大范围时可以扩大，并说明要解决的问题。


## 5. Delivery 与跨仓执行

研发交付目标架构与治理路线见：
- [WT Media 多仓研发交付与发布治理方案 V1](docs/engineering/specs/wt-engineering-delivery-governance.md)
- [WT Media 四仓治理清障与演进路线图 V1](docs/engineering/specs/repository-governance-roadmap.md)

这两份文档定义目标设计和治理优先级，不代表所有目标命令/机制已经落地。实施完成前，实际可用行为仍以当前脚本和本节现行规则为准；不得按尚未实现的目标命令假定系统已有能力。

### 状态词汇

CHG 状态为 `DISCUSSION / PLANNED / IMPLEMENTING / VERIFYING / DONE / SUPERSEDED`。与早期四词的映射：`ACTIVE` → `IMPLEMENTING` 或 `VERIFYING`；`REVIEW` → `VERIFYING`；`CLOSED` → `DONE`。正式词表以 `delivery/MASTER_IMPLEMENTATION_PLAN.md` §3 与 `scripts/verify/verify_product_master_alignment.py` 为准；Active 记录只能是 `IMPLEMENTING` 或 `VERIFYING`。

### 任务类型

以下情况通常建立 CHG：

- 中大型功能；
- 跨仓修改；
- Architecture 调整；
- Contract 调整；
- 需要明确范围、计划和验收的工程变更。

以下任务可以直接进行：

- 分析和调研；
- 问题定位；
- 文档修正；
- 小 Bug；
- 明确的小范围单仓修改；
- 不影响行为的简单重构。

如果直接任务在执行过程中扩大为跨仓、架构或 Contract 变化，再进入 CHG 管理。

### CHG 文件

活动 CHG 位于：

`delivery/active/<change-id>/`

允许多个相互独立的 Active CHG。当前会话只选一个 CHG 执行，同一 CHG 同时只有一个执行器，CHG 内部默认串行。`depends_on` 的前置 CHG 必须已归档，且各仓合入提交必须是对应 `origin/main` 的祖先。历史归档缺少可核对提交时由新 CHG 人工补齐证据。共享 Contract 或基础设施需要共同修改时先交付 Foundation CHG，不并行写同一基础设施。没有 Parallel Group、Wave 或 Conflict Matrix 人工字段。

新 CHG 使用 `id`、`parent`、`status`、`depends_on`、`affected_repos`、`risk` 最小元数据，以及 `Change` / `Done When` 两段正文；旧 CHG 保持可读。`parent` 指 Milestone 文档锚点，独立治理变更用 `none`。模板见 `templates/delivery/change.md`。

文件职责：

- `change.md`（必需）
  - 为什么做、做什么、范围、References、Acceptance Criteria；
  - 唯一状态源。

- `evidence/`（按风险）
  - 仅在需要保留验证事实时创建；
  - L 可只用 PR / CI / 定向测试，M 保存关键测试摘要，H 保存正式 evidence。

- `plan.md`（可选）
  - 技术方案复杂到 `change.md` 放不下时使用；
  - 不是每个 CHG 必需。

- `checkpoint.md`（可选）
  - 仅用于跨执行器或长期接力的进度记录；
  - 不是每个 CHG 必需。

- `status/<repo>.md`（可选）
  - 仅同一 CHG 需要多个工程并行实施时使用；
  - 记录对应工程的当前进度、修改和验证结果。

- `.ai/WORK_STATE.md`（可选、gitignored）
  - Codex / Claude Code 的临时接力状态；
  - 不作为正式事实源，不能代替 `change.md`。

单仓 CHG 不创建 `status/`。

不创建独立 `context.md`。任务上下文由当前 CHG、相关事实源和 `.ai/CURRENT_CONTEXT.md` 共同提供。

从主 Workspace 运行 `python3 scripts/wt.py chg start <CHG>` 校验依赖、固定各仓 `origin/main` 基线并准备隔离工作树。接手时用 `chg resume <CHG>` 刷新导航快照，用 `session resume <CHG>` 恢复原生 Codex 回合。目录、回执、状态及场景命令见根 `README.md`。`start` 检测到其他 Active CHG 涉及同一仓库会提示协调共享 Ownership。

### 跨仓执行

Workspace 维护：

- 共同目标；
- CHG 范围；
- 系统级 Contract / Architecture；
- 整体交付状态。

各运行仓维护：

- 自己的代码；
- 本仓工程规则；
- 本仓测试和验证。

Workspace 发起跨仓任务时，直接通过当前 Workspace 上下文访问关联工程，不向运行仓复制临时任务上下文。

运行仓完成自己的 CHG 工作后：

- 多仓 CHG 更新对应 `status/<repo>.md`；
- 整体状态汇总到当前 CHG 的 `change.md`、必要 evidence 或可选的 `.ai/WORK_STATE.md`。

如果实施过程中发现需要改变：

- 跨仓 Contract；
- 系统 Architecture；
- 仓库 Ownership；
- 已确认 CHG 范围；

先更新 Workspace 中的共同定义，再继续扩大实现。

### 完成与归档

CHG 完成前确认：

- Acceptance Criteria 满足；
- 必要验证通过；
- 相关 Contract / Architecture 已同步；
- 过程状态（`change.md`、可选 checkpoint / WORK_STATE、多仓状态）已收口；
- 当前产品、工程、Contract、Decision 事实已回写正式文档；
- 没有残留的过期“当前”描述，`SUPERSEDED` 指针已处理；
- 相关索引已更新，过程记录退出默认上下文。

只有确有追溯价值的完成记录才移入：

`delivery/completed/`
`delivery/completed/` 是历史归档，不作为当前状态依据，也不默认加载。无独立价值的过程记录不归档。

## 6. Agent 入口与执行快照

### Harness 入口

Workspace 和各运行仓分别维护：

- `AGENTS.md`
  - Codex / OpenAI Harness 入口；

- `CLAUDE.md`
  - Claude Code 入口；

- `AGENT-INDEX.md`
  - 本仓长期 Agent 工作规则。

`AGENTS.md` 与 `CLAUDE.md` 是平级入口。

入口文件负责快速说明：

- 项目定位；
- 关联工程；
- 任务执行；
- 相关文档；
- 关键约束。

详细规则不在入口文件重复。

运行仓额外维护：

- `DIRECTORY_MAP.md`
  - 代码导航；
  - 验证入口；
  - 默认扫描边界。

### CURRENT_CONTEXT

`.ai/CURRENT_CONTEXT.md` 是当前 AI 执行快照，由：

`scripts/prepare_ai_workspace.py`

生成。

它是每个工作树当前选中 CHG 的可再生导航，由 `wt chg start/resume` 或原脚本按需生成；多个 Active CHG 不共享一个执行选中状态。它提供生成器固定输出的字段：

- `Current CHG`；
- `Current Branch`；
- `CHG Location`；
- `Affected Repositories`；
- `Required References`；
- `Repository Status`；
- `Recommended Verification`。

状态只在 `delivery/active/<CHG>/change.md`；快照不输出独立的 `Status:` 行。

它不是新的事实源，不复制：

- 产品正文；
- 架构正文；
- Contract 正文；
- 完整 Decision；
- 技术实施方案；
- 历史执行记录。

该文件被 Git 忽略；进入一个 CHG 时优先运行 `python3 scripts/wt.py chg resume <CHG>`（同时读取 checkpoint 并报告 main 漂移）。只需重新生成快照、不做接手动作时，才直接运行 `python3 scripts/prepare_ai_workspace.py --change <CHG>`。禁止手工编辑，也不在 Workspace 外建立第二份副本。

### 新 CHG 的分支与 Review

一个可独立交付的 CHG 原则上走短期分支 → 实施 → 验证 → 独立 Review → 引用 CHG ID 的 PR → 合并 `main`。跨仓 CHG 可对应多个仓库的 PR/Commit，但仍是同一逻辑 CHG。现有 CHG-20261015-098 的既有 `main` 历史不追溯迁移；新规则从后续 CHG 起执行。

新 CHG 的工作分支统一命名为 `chg/<CHG-ID>`，以工作单元命名，不写入执行器、工具名或人名；旧 CHG 与历史记录不追溯改名。稳定版发布从 `main` 创建 `release/<产品Tag>`，分支与产品 Tag 指向同一 commit；Tag 仍是唯一发布触发器。稳定版发布前，按上一个稳定版与本次 Manifest 的组件 Tag 打开四个 GitHub Compare 页面，Review 四仓完整差异。

工作分支从已确认的 `origin/main` 创建。若本地 `main` 领先，先保留其提交并在功能分支核对待交付差异。每个交付仓使用同一条 CHG 分支持续推送，通过 `wt chg pr <CHG> --repo <仓>` 创建或复用该仓的开放 PR。正式交付只经 GitHub PR 合入 `main`。审查者核对远端分支、最新提交与 CI 后确认合并，默认使用保留双亲和 PR 号的 merge commit。合并后本地 `main` 以 `git pull --ff-only origin main` 同步。

PR 合并后工作分支即退场：先确认分支已包含于 `origin/main`（或 PR 状态为 MERGED），再删除本地与远端分支。`release/<产品Tag>` 为发布分支，不按短期分支删除。已合并但未开 PR 的历史分支不补空 PR，以 commit / PR 历史作为追溯证据。


## 7. AI 协作原则

AI 执行任务时，应优先理解已有系统事实和规范，而不是基于局部上下文自行扩展规则。

### 工作模式与回执

AI 根据用户意图自动识别工作模式，不要求用户每次指定模式或填写模板；用户显式指定时，以指定模式为准。模式只约束本次工作的行为和输出，不是新的任务状态。

| 模式 | 工作边界 | 回执重点 |
| --- | --- | --- |
| 设计 / 决策 | 分析方案和取舍，给出简短推荐，等待用户裁定 | 推荐结论、关键理由、待裁定问题 |
| 规划 | 确认拟修改内容及影响范围，只规划，不执行 | 修改差异、影响范围，必要的风险及待确认项 |
| 修改 | 对明确需求直接实施并验证 | 完成内容、实际验证结果、遗留问题 |
| 走查 / 审查 | 对照既有事实和规范检查问题，不默认修改 | 问题、影响、优先级、整改建议 |
| 学习 / 总结 | 整理信息，提炼结构与结论，不保留无价值的过程内容 | 核心结论、分类结构、必要的实例 |

### 执行与沟通

采用「问题识别 → 按需决策 → 执行验证 → 简洁回执」：

- 明确的小修改、缺陷和已确认设计的落实，在修改模式下直接执行并验证，不额外要求规划或重复确认；显式指定的其他模式仍遵守其边界。
- 存在产品取舍时，先给出简短推荐并等待用户裁定，再执行依赖该裁定的修改。
- 一批问题逐项判断模式和是否需要裁定；一个问题待裁定，不阻塞其他已授权且独立的问题。CHG 的依赖、范围和执行器约束仍按 §5 执行。
- 重大业务、跨仓、Architecture 或 Contract 变更继续使用 §5 的 CHG 机制；工作模式不能替代任务分级、正式验收与安全约束。
- 简单任务不强制生成 Plan；需要规划时按[文档与知识事实治理规范](docs/standards/文档与知识事实治理规范.md) §5 输出。

执行时：

- 优先确认任务目标、所属工程和事实来源；
- 根据任务类型读取对应 Product、Architecture、Contract、Decision 和 Standard；
- 优先复用已有能力和规范，不重复创建规则；
- 修改范围与任务范围匹配，不因局部问题扩大无关范围；
- 发现系统边界变化时，更新对应正式定义，不通过临时方案绕过。

沟通和回执使用简洁、直接、自然的中文，围绕对应模式的交付重点展开，不为填满模板制造内容。不反复解释已有背景，不输出无价值的执行流水账、空泛抽象的项目管理话术，也不把分析过程当作最终交付。

验证结果必须来自本次实际检查；验证失败或未验证时明确说明及其影响，不能宣称完成。

### 上下文复用与交接

长期协作规则由本文件维护；业务事实继续由对应正式 PRD、设计规范、Decision、Contract 和代码按 §3 的职责负责，聊天和摘要不成为第二套事实源。

跨 ChatGPT、GPT Work、Codex、Claude Code 交接时，不假定不同 AI 自动共享全部会话上下文：

- 已确认且需长期生效的裁定回写对应正式事实源，后续按需引用。
- 尚未回写的本次裁定使用简短执行交接，只包含范围、目标变化、已确认决策和验收要求；交接不替代正式回写。
- 不复制完整聊天记录与历史分析；需要持久化交接时沿用 §5 的可选 checkpoint / WORK_STATE，不新增文件体系或任务状态。

避免：

- 根据历史材料推断未确认需求；
- 将讨论过程作为当前规则；
- 创建第二套事实来源；
- 为未来可能需求提前增加复杂度。

具体实践规范按任务从 [Standards 索引](docs/standards/README.md)选读。


## 8. Skills 与验证

### Skills

`skills/` 是 Skill 唯一源目录，按现有 scope 管理，例如：

- `common/`
- `workspace/`
- `agent/`
- `desktop/`

由现有脚本分发到对应 Harness 目录。
正常任务使用已经分发的 Skills，不默认扫描源 `skills/`。
只有以下任务才读取 Skill 源目录：

- Skill 开发；
- Skill 修改；
- Skill 分发；
- Skill 治理。

### 验证

验证范围与修改范围匹配。
优先使用：

- 目标仓已有测试；
- 仓库现有脚本；
- Contract / Schema 校验；
- 已有构建和验收入口。

不默认执行全部仓库、全部构建和全部测试。
涉及跨仓 Contract、Schema 或运行边界时，必须同时核对提供方和消费方。

具体命令和脚本行为以如下为准：

- Workspace `README.md`
- `scripts/README.md`
- 目标运行仓 `DIRECTORY_MAP.md`
- 当前代码和测试配置

验证结果以本次实际执行输出为准。
