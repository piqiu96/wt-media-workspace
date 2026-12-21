---
name: flow-review
description: 在干净独立会话或只读子 Agent 中对真实 git diff 执行严格审查（专查 docs/ 越权、过度防御/擅自兼容、DELETE LIST 归零、安全与实跑真实性）。
---

# 独立代码审查（Flow Review）

**核心铁律：写代码的会话绝不自我宣称 Review 通过！** 必须在新开的干净会话或独立只读 Subagent 中运行，直接审查真实 `git status`、`git diff` 与验证退出码证据。本 Skill 完全自包含，适用于控制面与孤立运行仓。

通用 `[BLOCKER]` 硬门禁与剪刀手必砍清单见 [通用独立审查红线](references/review-guardrails.md)。

---

## 1. 审查输入收集

1. **任务基线**：读取本次施工单（`change.md` 或 `.ai/WORK_STATE.md`，如有）中的目标、文件白名单、兼容策略、`DELETE LIST` 与实跑证据；
2. **真实变更**：读取受影响仓相对主分支的真实 `git status` 与 `git diff`（绝不轻信口头总结）；
3. **加载红线**：必读 [通用独立审查红线](references/review-guardrails.md) 及当前仓根目录 `AGENTS.md` / `AGENT-INDEX.md`（若在控制面会话，按需加读其声明的跨仓项目红线、架构与契约文档）。

---

## 2. 六维审查矩阵

1. **`docs/` 越权与范围漂移**：编码期是否擅自改动长期 `docs/`？是否越出文件白名单、触碰「明确不改」区域或夹带无关重构/脏文件？
2. **闭环真实性与可观测性**：核心目标是否真实完成？实跑/单测退出码是否真实？异步任务报错是否透出真实阶段与原始原因（无吞错、无假完成）？
3. **`DELETE LIST` 彻底清理核验**：若工单声明了砍旧逻辑/旧兼容，旧文档条款、旧单测、旧分支与开关是否全部删净且 `grep` 归零？
4. **安全、权限与数据不变量**：逐条对照当前仓 `AGENTS.md` / `AGENT-INDEX.md`（及控制面跨仓红线）核查分层边界、权限归属、外部写防重、凭据与资产保护及契约兼容性。
5. **前端可用性**：是否复用公共壳组件并对齐标杆页，无明显错位/遮挡与 Console 报错；**严禁以个人审美或像素微差阻断合入**。
6. **过度防御、擅自兼容与膨胀（剪刀手专检 · `[BLOCKER]`）**：严格按 [references/review-guardrails.md](references/review-guardrails.md) 必砍清单核查，命中即列出「必删代码清单」打回精简。

---

## 3. 审查结论与交接

严格按 [references/review-guardrails.md](references/review-guardrails.md) 四条硬红线判定 `[BLOCKER]`，逐条给出 `仓库:文件路径:行号 + 原因 + 最小修改/删减建议`：
- 存在 `[BLOCKER]`：输出最小修复/删减清单，修复后须重跑受影响验证并复审 Diff；
- 零阻断问题：输出明确的 `REVIEW PASSED`，准予合入主分支（若涉及跨仓 CHG 或 `doc-delta`，提示切回控制面会话执行走查收口）。
