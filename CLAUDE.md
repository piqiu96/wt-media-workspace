# WT Media Workspace（Claude Code 入口）

## 项目定位

`wt-media-workspace` 是四仓系统（`Workspace + Cloud + Agent + Desktop`）的研发控制面，负责产品、架构、跨仓契约、规范、Skills 源与交付编排；不存放运行时业务代码，也不成为运行仓编译或运行依赖。关联工程物理路径唯一从 `config/repository-map.yaml` 读取。

## 入口三级分流与接单约定（严禁小事大办）

收到任务后先判级（详细规则见 `AGENT-INDEX.md` 与 `docs/standards/workflow/delivery-workflow.md`）：

| 级别 | 适用场景 | 执行方式与接单入口 |
| :--- | :--- | :--- |
| **L0 快路径** | 单仓小 Bug、文案/样式微调、局部重构（不改契约与业务状态） | **禁止预读** `ROADMAP / Milestone / PRD`，不建 CHG；直接进目标仓改代码跑单测，或接收 `按 .ai/WORK_STATE.md 执行`（配合 `flow-debug` / `flow-execute`） |
| **L1 常规 CHG** | 已有模块功能增强、跨仓字段调整 | 单文件 `delivery/active/<CHG>/change.md`；接收 `执行 <CHG-ID>`（`flow-plan` $\rightarrow$ `flow-execute` $\rightarrow$ `flow-walkthrough` $\rightarrow$ `flow-review` $\rightarrow$ `flow-govern`） |
| **L2 完整特性 / 大架构重构** | 0$\rightarrow$1 新模块、复杂跨端协同或底层大重构 | `flow-design`（或 ADR）定稿 $\rightarrow$ 薄 `Milestone` 拆多个单文件 `CHG` 依次闭环 $\rightarrow$ 完结退场 |

首次进入具体运行仓修改时，先读该仓根目录的 `AGENT-INDEX.md`（目标位置不明再读 `DIRECTORY_MAP.md`）。

## 核心目录速查

- 产品事实：`docs/product/`（`overview.md` + `modules/*.md`）
- 工程与契约：`docs/engineering/`（`architecture/` + `specs/`）、`docs/contracts/`、`docs/decisions/`
- 通用与前端规范：`docs/standards/`（`workflow/`、`coding/`、`frontend/` 三张速查卡）
- 交付脚手架：`delivery/ROADMAP.md`、`delivery/milestones/`（完结退场）、`delivery/active/`（合入清理）
- 标准 Skills 源：`skills/`（`flow-*` 通用研发流 8 项 + `wt-*` 项目专属 2 项）
