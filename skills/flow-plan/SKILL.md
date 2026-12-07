---
name: flow-plan
description: 将已澄清的中大型产品特性、跨仓变更或技术架构改造拆解为薄 Milestone 与单文件可执行 CHG 工单（change.md），或为轻量改动生成 .ai/WORK_STATE.md 交接单。不用于直接实施运行时代码。
---

# 工程方案与交接工单规划（Flow Plan）

负责把确认后的产品/技术目标转化为高信噪比、零歧义的执行工单（供 Codex 等执行端一句话接单执行）。**本 Skill 只做设计与拆单，不直接修改运行时业务代码。**

---

## 1. 先做入口分级（严禁小事大办）

| 任务特征 | 分流级别 | 规划动作 |
| :--- | :--- | :--- |
| 单仓局部小改、文案/样式微调、明确小优化（不改契约与业务状态） | **L0 快路径** | **禁止创建 Milestone 或 CHG**！直接把修改目标、涉及文件、参考样板与验证命令覆写至 `.ai/WORK_STATE.md`，提示用户在执行端运行 `按 .ai/WORK_STATE.md 执行`。 |
| 单一业务闭环增强、跨仓字段调整（业务模型已清晰） | **L1 常规 CHG** | 跳过新建 Milestone，直接生成 1 个单文件 `delivery/active/<CHG>/change.md`。 |
| 0$\rightarrow$1 新模块、复杂跨端协同，或分步技术架构大重构 | **L2 阶段工程** | 在 `delivery/milestones/` 创建或更新 1 个薄 `M-*.md`（声明关联基线索引 + 切片顺序），并为当前首个可执行切片生成单文件 `change.md`。 |

---

## 2. 架构边界与跨仓契约预检（内嵌必检项）

在落盘 `change.md` 前，必须核实以下工程约束并写明在工单中：

1. **职责红线检查**（对照 `docs/engineering/architecture/system-architecture.md`）：
   - Cloud 保持唯一业务事实中心；Agent 仅负责运营本机与外部平台执行；Desktop 仅作 Tauri 系统壳与 Sidecar 管控，不复制业务规则；运行仓不依赖 Workspace。
   - 若涉及重大架构路线变更或新基础设施引入，须先在 `docs/decisions/` 创建 ADR 并获用户确认。
2. **契约与数据库字段锁定**（防执行端盲猜缺斤少两）：
   - 跨仓改动必须遵循 **`Contract 确认 -> Provider（提供方）实现与单测 -> Consumer（消费方）生成/对接`** 顺序（查 `docs/contracts/contract-map.md` 与 `config/contract-map.yaml`）。
   - 凡涉及表结构或 API 变更，必须在专题 `docs/engineering/specs/` 或本次 `change.md` 中明确列出**物理表名、字段名/类型、迁移兼容要求与请求响应字段**。
3. **视觉样板锚定**：涉及前端 UI 修改时，必须在 `change.md` 指明对齐的现成 `.vue` 标杆页面路径（或 `example/proto/` 原型入口）及适用的 `docs/standards/frontend/` 规范卡。

---

## 3. 单文件 `change.md` 标准模板（兼做跨模型执行 Prompt）

**严禁额外创建独立的 `plan.md` 或 `checkpoint.md`**，将单个 CHG 控制在单次上下文可完整交付的垂直切片内（建议 `<50` 行）：

```markdown
---
id: CHG-YYYYMMDD-NNN
parent: delivery/milestones/M-xxx.md#锚点（独立单次变更填 none）
status: PLANNED
depends_on: []
affected_repos: [wt-media-cloud]
risk: L | M | H
---

# CHG-YYYYMMDD-NNN：<简明标题>

## 1. 目标与边界
- **交付结果**：一句话说明可验证的用户可见结果或技术目标。
- **明确不改**：列出严禁顺手触碰的相邻模块或未授权范围（防 Scope Drift）。
- **关联基线**：仅列精确文档与章节链接（`docs/product/<module>.md`、`docs/engineering/<spec>.md`、`docs/contracts/<file>.md`）。

## 2. 数据/接口字段与实现红线
- **表与接口字段**：（明确列新增/修改的物理字段与枚举值；纯前端任务填“无”）
- **UI 参考样板**：（指定对齐的现成 `.vue` 路径及复用的 `shared/ui` 组件）
- **避坑注意事项**：（3～5 条硬约束，如错误码透传、幂等键、并发互斥）

## 3. 按序执行任务（Contract → Provider → Consumer）
- [ ] Task 1 (`<repo>`)：具体修改文件与目标，验证命令 `<cmd>`
- [ ] Task 2 (`<repo>`)：具体修改文件与目标，验证命令 `<cmd>`

## 4. 执行期补充与验收记录（由执行端回填）
- **执行期补充约束**：无
- **实测验证结果**：待填写
```

落盘后同步更新 `delivery/LEDGER.md` 索引行，停止并提示用户在执行端输入：`执行 <CHG-ID>`。
