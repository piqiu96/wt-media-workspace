---
name: flow-design
description: 需求澄清与脑爆拷问（grill）、15 分钟抛弃式技术探针、产品核心业务规则定稿，以及成品偏预期或半路跑偏时的重新对齐。不用于单点小 Bug 修复。
---

# 需求澄清与设计对齐（Flow Design）

负责在动手写代码前把模糊想法（或跑偏的现状）收敛为无歧义的「核心业务规则 + 视觉/交互锚点」，遵守 `docs/standards/workflow/doc-governance.md`。

---

## 1. 四步收敛路径（按复杂度裁剪，不机械走全套）

1. **前置探针 + 拷问消歧义（Spike & Grill）**
   - **15 分钟技术探针（不确定底层必做）**：凡涉及外部平台未知接口/DOM、本机/系统能力边界或高风险替换，**必须在写设计与建工单前**，用抛弃式脚本放 `/tmp` 实测拿真实响应/错误码/DOM，用完即删、绝不合入业务仓，仅留 5~10 行实测事实写进草稿。
   - **成品未达预期 / 半路跑偏回退**：先喊停编码，盘点现有代码输出「现状 vs 预期」差异表，花 2 分钟定性（仅局部偏 → 原位微调；核心表/状态/架子歪 → 丢弃半成品分支回退干净主分支重来）。
   - **决策汇报三段式**：将关键分歧合并为一轮输出——固定按「① 现状问题 → ② 多个可选方案与简明利弊 → ③ ★首选推荐与理由」集中请用户拍板。
   - **活草稿按需手动唤醒**：仅当用户要求拉出 plan 草稿，或复杂任务需跨轮次打磨时，将方案原位维护在草稿（`status: DRAFT`）中；**未获明确拍板前，严禁修改 `docs/` 下长期正式文档**。

2. **固化「硬骨头」业务规则（仅核心事实进 `docs/product/`）**
   - 仅写业务目标、角色权限、核心状态机、必填业务语义、统计口径与明确不做什么；
   - **严禁写入**：单页卡片数、抽屉像素宽、按钮颜色/文案、轮询秒数、后端内部辅助字段名。

3. **确立视觉与交互锚点（照抄标杆页，不靠长文硬拼）**
   - **常规迭代（80% 场景）**：直接指定 `docs/standards/frontend/README.md` 登记的正式标杆页面，并复用项目公共壳组件（详见 `docs/standards/project-redlines.md`）；本次单页布局/文案等中间结论放施工单或临时 `ui-notes.md`，**随单销毁，不进 PRD**。
   - **0$\rightarrow$1 新模块或重度改版（20% 场景）**：按 `docs/standards/frontend/README.md` 搭建孵化原型验证流转；首个正式版上线后立即退役删除原型，由正式页面接管体验事实。

4. **人工拍板门禁（Human Gate）**
   - 用户明确拍板后，移交 `flow-plan`（若本次推翻旧业务规则或彻底砍掉旧兼容，先清理旧 `docs/` 中冲突条款，再落盘正式执行单）。

---

## 2. 决策自主度（D0–D3）

- **D0｜遵循既有承诺**：已批准业务规则与 `docs/standards/project-redlines.md`；发现冲突先指出并建议修正。
- **D1｜重要取舍先拍板**：业务语义、统计口径、权限安全、不可逆外部副作用、兼容策略或主流程变更，一律用三段式汇报请用户决定。
- **D2/D3｜AI 自主判断**：常规字段分组、默认值、组件组合与细微间距，按标杆页直接推进，不逐项打断。

专项设计参考按需查阅：[人机协作模型](references/collaboration-model.md)、[工作流参考](references/workflow.md)、[产品分析](references/product-analysis.md)、[交互设计](references/interaction-design.md)、[视觉一致性](references/visual-consistency.md)、[决策治理](references/decision-governance.md)、[PRD 与原型对照](references/source-reconciliation.md)、[交接与验收](references/handoff-and-qa.md)，需要时参考 [项目档案模板](templates/project-profile.md) 与 [交接模板](templates/handoff.md)。
