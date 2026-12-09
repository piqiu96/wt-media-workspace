---
name: flow-design
description: 需求澄清与脑爆拷问（grill）、技术可行性探针、产品业务规则定稿与交互视觉原型协同。仅用于新功能探索、复杂交互改版或需求边界不明确场景；不用于单点小 Bug 修复。
---

# 需求脑爆与产品原型设计流（Flow Design）

帮助研发者从模糊想法收敛到无歧义的「业务规则 + 交互视觉锚点」，杜绝未经推敲直接进入写代码导致的缺斤少两与返工。

---

## 1. 四步收敛路径（按任务复杂度裁剪，不机械走全套）

1. **脑爆与拷问消歧义（Grill & Spike）**
   - 按需读取目标模块产品文档与现有页面代码，不做全仓盲扫。
   - **主动追问而非盲从**：针对模糊的用户目标、角色归属、异常/超时恢复路径与互斥状态，将关键分歧合并为 1 轮带推荐选项的问题集中向用户确认（不逐个小问题频繁打断）。
   - **技术可行性探针（Spike）**：涉及未验证的外部平台自动化、本地系统能力或耗时异步机制时，先用 15 分钟抛弃式小脚本探底，确认底层可行再画交互。
   - *纪律*：脑爆草稿与对比过程仅留本机临时区，**严禁创建长期 Design 过程文档或写入 `docs/decisions/`（ADR 仅用于重大技术架构选型）**。

2. **固化“防漏业务信息项”（归 `docs/product/`）**
   - 若需求新增或改变了核心业务语义，在所属模块产品文档中明确：**核心业务信息项表（必填/选填）+ 状态枚举全集 + 各状态可执行动作与异常红线**。不写数据库物理列名，不复述简单页面布局。

3. **确立视觉与交互锚点（标杆对照、视觉图翻译与原型退场）**
   - **常规功能迭代（80% 场景）**：不重复画原型！直接对齐 `docs/standards/frontend/README.md` 登记的正式 `.vue` 黄金标杆页面，并严格遵循 `docs/standards/frontend/` 三张规范卡及 Cloud `web/src/shared/ui/` 公共组件。
   - **基于视觉参考图设计（如 AI 生成图）**：执行「布局/权重/动作位置取自参考图 + 色值/控件严格映射本地规范」的三档翻译——现有组件能承载的直接复用；发现可跨模块复用的缺失模式时，先规划沉淀为 `src/shared/ui/` 新公共组件并同步到 `web/example/common/` 活画廊；纯装饰效果直接舍弃。
   - **0$\rightarrow$1 新模块或重度改版（20% 场景）**：在 Cloud `web/example/proto/` 直接复用正式公共组件 + Mock 数据搭建可点击原型验证状态流转（Loading / 空状态 / 报错）；**模块首个正式版上线后，对应 `proto/` 原型即退役删除**，后续演进以正式页面为准。

4. **人工拍板门禁（Human Gate）**
   - 业务边界与原型/样板页经用户确认后，移交 `flow-plan` 拆解执行单（或小改动直接写入 `.ai/WORK_STATE.md` 交 `flow-execute` 实施）。

---

## 2. 决策自主度（D0–D3）

- **D0｜遵循既有承诺**：已批准业务规则与架构边界；发现冲突或过时先指出并建议修正。
- **D1｜重要取舍先确认**：业务语义、统计口径、权限安全、不可逆外部副作用或跨模块主流程变更。
- **D2/D3｜AI 自主判断**：常规字段分组、信息层级、默认值、组件组合、间距与文案微调，直接给出合理方案推进，不逐项询问。

专项设计细节按需参阅：[人机协作模型](references/collaboration-model.md)、[工作流参考](references/workflow.md)、[产品分析](references/product-analysis.md)、[交互设计](references/interaction-design.md)、[视觉一致性](references/visual-consistency.md)、[决策治理](references/decision-governance.md)、[PRD 与原型对照](references/source-reconciliation.md)、[交接与验收](references/handoff-and-qa.md)，需要时参考 [项目档案模板](templates/project-profile.md) 与 [交接模板](templates/handoff.md)。
