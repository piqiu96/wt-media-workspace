---
name: flow-govern
description: 代码合入后的走查收口与仓库卫生治理：先按 3 秒门禁输出三桶分拣清单等用户确认，再按需回写核心硬规则并销毁施工单（含临时视觉记录与 doc-delta）。
---

# 走查收口与仓库卫生治理（Flow Govern）

在代码通过 `flow-review` 并合入 `main` 后执行（响应「走查收口」）。**铁律：严禁擅自静默改写 `docs/`，必须先报极短分拣清单等用户点头再动手。**

---

## 模式一：单次任务 / CHG 收口（日常高频，1~2 分钟）

1. **三桶分拣汇报（这一步绝对不动 `docs/`）**：
   扫描当前施工单（含 `doc-delta` 与临时 `ui-notes.md`）及合并 Diff，按 `docs/standards/workflow/doc-governance.md` 第 3 节「3 秒准入门禁」输出 3 行极短清单给用户确认：
   - **桶 1（纯 UI / 布局 / 文案 / 内部辅助字段，通常 70%+）** $\rightarrow$ **不写文档，直接丢弃**（若发现旧 PRD 里残留相反的旧 UI 描述，建议顺手删除）；
   - **桶 2（核心业务规则 / 状态机 / 权限 / 统计口径 / 表结构或跨仓契约变化）** $\rightarrow$ 列出准备原位修改的 `docs/product/`、`docs/contracts/` 或 `docs/engineering/specs/` 原文 1~2 行预览（0 项则直接报「无核心规则变化，无需改文档」）；
   - **桶 3（全站共性新规或重复踩坑）** $\rightarrow$ 建议提炼 1 句补入 `docs/standards/` 或入口常驻红线槽。

2. **等用户 1 个字拍板后执行**：
   - **0 项核心变化**：直接跳过文档修改，进入第 3 步清理；
   - **用户回「写」**：按预览原位更新 `docs/`（结论先行，说人话，不留废弃墓碑）；若本次是 0$\rightarrow$1 新模块首个正式版上线，同步删除已转正的孵化原型；
   - **用户回「先攒着」**（冲刺期集中收口）：将这 1~2 行暂存至 `delivery/` 汇总备忘（等整个模块封板时一次性回写 `docs/` 并清空），照常执行第 3 步销毁施工单。

3. **销毁施工脚手架**：
   - 删除整个 `delivery/active/<CHG>/` 目录（连同 `change.md`、临时 `ui-notes.md` 与 `doc-delta` 一次清净），同步更新 `delivery/LEDGER.md`；
   - 若开启了受管 Worktree，运行 `python3 scripts/wt.py chg remove <CHG>` 清理工作树与已合并分支；
   - 清空 `.ai/WORK_STATE.md`。

4. **静态门禁校验**：
   - 运行 `python3 scripts/docs/check.py` 确认零死链与索引合法。

---

## 模式二：阶段封板与周期大扫除（每完结 1 个模块 / Milestone 执行）

1. **集中回写与 Milestone 退场**：将冲刺期暂存的 `SPEC-DELTA` 一次性回写至对应 PRD/Spec 并清空；删除已完工 `delivery/milestones/M-*.md`，刷新 `delivery/milestones/README.md` 与 `delivery/ROADMAP.md`。
2. **分支与工作树盘点**：扫描各仓已合入 `main` 的本地分支与孤儿工作树，列清单请用户确认清理。
3. **规则脱水审计**：核对入口常驻红线是否超过 10 条、长期文档是否混入过期条款或黑话，及时删减保持高信噪比。
