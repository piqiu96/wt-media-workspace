---
name: flow-review
description: 在干净独立上下文或只读子 Agent 中对已完成单测与走查的代码 Diff 执行严格审查（防越界、核对 Spec/契约、查规范与高风险边界）。
---

# 独立代码审查（Flow Review）

**核心原则：写代码的会话绝不自我宣称 Review 通过！** 本 Skill 应在新开的干净会话或独立只读 Subagent 中运行，直接面对真实的 `git diff` 与测试证据。

---

## 1. 审查输入收集

1. 若为 CHG 任务：读取 `delivery/active/<CHG>/change.md`（目标、明确不改范围、验证记录）及各受影响仓相对 `main` 的 `git status` 与 `git diff`；
2. 若为 L0 快路径：直接读取当前仓相对 `main` 的 `git diff` 与测试运行结果；
3. 按改动类型按需加载对应红线文档：
   - 必读：`docs/standards/coding/code-quality.md` 及目标运行仓 `AGENT-INDEX.md`；
   - 触及跨端/架构：加读 `docs/engineering/architecture/system-architecture.md` 与 `docs/contracts/compatibility-policy.md`；
   - 触及 Vue 前端：加读 `docs/standards/frontend/` 对应速查卡。

---

## 2. 五维审查矩阵（按风险定深度）

1. **范围漂移检查（Scope Drift）**：
   - 是否触碰了 `change.md` 声明“明确不改”的文件或无关仓库？是否夹带了未声明的顺手大重构、调试代码或未提交脏文件？
2. **需求与闭环真实性（Spec Fidelity）**：
   - 每个验收项是否有真实的单测/E2E 命令退出码支撑？是否存在“接口返回 200 就当异步任务成功”、“只改前端没对后端字段”等假完成？
3. **跨仓契约与数据迁移安全**：
   - 数据库迁移是否落在 Cloud `migrations/`、具备向后兼容与回滚说明？Handler 是否越界直写 SQL？
   - 修改共享 API 时，是否保证了已发布旧版 Desktop 客户端的兼容性？是否手抄了本该自动生成的契约类型？
4. **高风险端侧与并发安全**：
   - Local Agent 改动是否守住了 `main_user_id` 校验、不落盘 Agent Token、外部结果不明进入 `RESULT_UNKNOWN` 不盲目自动重试？
   - Desktop Sidecar / 打包改动是否兼顾了 Windows x64 与 macOS 双架构路径、未破坏用户数据目录与运行时 `cloud.base_url` 注入？
5. **前端与代码质量**：
   - 是否严格遵循 `docs/standards/frontend/` 三张规范卡（复用 `shared/ui` 与语义 Token、表单控件/层级/文案克制、无越权样式覆写）？注释是否干净无历史过程废话？

---

## 3. 输出格式与闭环门禁

仅报告有明确事实依据的问题（不挑纯个人审美偏好），按严重度分级输出：

- **`[BLOCKER]`（阻断合入）**：逻辑缺陷、数据损坏/安全越权、破坏跨端兼容、缺少核心测试或验证造假；
- **`[MAJOR]`（建议修复）**：越界修改、违反分层/UI 硬规范、异常分支吞错；
- **`[NIT]`（可选微调）**：局部命名或冗余注释。

每条问题必须指明 **`仓库:文件路径:行号` + 具体风险原因 + 最小修改建议**。
- 存在 `BLOCKER` / `MAJOR` 时：输出修复清单（可写入 `.ai/WORK_STATE.md`），修复后**必须重跑受影响单测/E2E 并复审 Diff**；
- 零阻断问题时：给出明确的 `REVIEW PASSED` 结论，准予合入 `main` 并进入 `flow-govern` 收口。
