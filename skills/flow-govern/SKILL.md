---
name: flow-govern
description: 任务合入后的事实提纯回写与施工单销毁（close-chg），以及里程碑完结后的退场清理与仓库卫生大扫除（govern-milestone）。
---

# 任务收口与仓库卫生治理（Flow Govern）

在代码合入 `main` 后执行，负责将施工期的有效结论提纯回写至唯一静态事实源，并销毁过期的施工脚手架，防止多仓文档与分支随迭代腐化。

---

## 模式一：单次 CHG 合入收口（`close-chg`，日常高频，1～2 分钟）

当某个 `CHG` 代码已通过审查合入各受影响仓 `main` 后，依次执行：

1. **事实提纯四问（对照 `docs/standards/workflow/doc-governance.md` §3）**：
   扫描本次 `change.md`（含第 4 节执行期补充）与合并 Diff：
   - **问业务**：是否新增/改变了用户可见业务语义字段、必填规则、状态枚举或统计口径？$\rightarrow$ 是则**原位更新**对应 `docs/product/modules/*.md`（纯技术辅助字段不写 PRD）；
   - **问技术**：是否改变了跨仓协议归属或复杂模块表结构/并发机制？$\rightarrow$ 是则**原位刷新** `docs/contracts/` 或 `docs/engineering/specs/`；
   - **问规范**：本次返工或审查是否暴露出 AI 反复踩的跨模块共性坑？$\rightarrow$ 是则提炼 1 句话补入 `docs/standards/` 或目标仓 `AGENT-INDEX.md`；
   - **问原型**：若本次是 0$\rightarrow$1 新模块首次正式上线 $\rightarrow$ 删除 `wt-media-cloud/web/example/proto/` 下已转正的孵化原型。

2. **销毁施工脚手架**：
   - 删除 `delivery/active/<CHG>/` 目录（仅极少数需长期独立审计的重大事故保留归档至 `delivery/completed/`），同步更新 `delivery/LEDGER.md`；
   - 若该任务开启了受管 Worktree，调用 `python3 scripts/wt.py chg remove <CHG>` 清理工作树与已合并本地分支；
   - 清空 `.ai/WORK_STATE.md` 中的临时过程记录。

3. **确定性门禁校验**：
   - 运行 `python3 scripts/docs/check.py`，确保全仓零死链、索引标记合法。

---

## 模式二：里程碑退场与周期大扫除（`govern-milestone`，每完结 1 个 M 执行）

1. **Milestone 完结退场**：
   - 确认本阶段全部 CHG 已合入且长期规则已归位 `docs/` 后，删除已完工的 `delivery/milestones/M-*.md`；
   - 更新 `delivery/milestones/README.md` 与薄路线图 `delivery/ROADMAP.md`（切换下一聚焦阶段）。
2. **多仓分支与工作树盘点**：
   - 扫描四仓所有本地分支与 `.worktrees/`，列出已合入 `main` 可安全删除的分支与孤儿工作树清单供确认清理。
3. **规则与文档脱水审计**：
   - 检查 `docs/standards/` 与各仓 `AGENT-INDEX.md` 是否混入了冗长过程解释或重复条款，合并去重、保持高信噪比。
