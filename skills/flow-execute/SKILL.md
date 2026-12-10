---
name: flow-execute
description: 读取 active CHG 的 change.md 或 .ai/WORK_STATE.md 交接单，按 TDD 循环与跨仓契约顺序实施代码与单元测试。用于正式编码交付或返工微调执行。
---

# 任务接单与 TDD 编码执行（Flow Execute）

负责按既定施工单精准落地代码与单元测试。本 Skill 只控制工程实施纪律，不自行篡改产品需求或架构边界。

---

## 1. 接单入口与启动门禁（Start Gate）

1. **识别任务源**：
   - 若用户指定 `CHG-xxx`（或运行当前 CHG）：读取 `delivery/active/<CHG>/change.md` 及其列出的精确基线链接；
   - 若用户指定 `按 .ai/WORK_STATE.md 执行`（L0 快路径或走查多点返工）：**禁止扫描** `ROADMAP`、`Milestone` 或无关文档，直接读取 `.ai/WORK_STATE.md` 与目标代码开干。
2. **环境与工作树原则（默认主仓分支，并行才建树）**：
   - 检查受影响运行仓（路径由 `config/repository-map.yaml` 解析）当前分支与未提交状态，严禁静默覆盖他人未提交修改；
   - 日常单任务直接在主仓对应任务分支实施；仅当主目录被其他联调占用需双开并行时，使用受管 Worktree（后台槽**仅跑编译与单测，禁止启动全局服务抢占端口**）。
3. **涉及运行仓必读**：首次进入某运行仓修改前，先读该仓根目录的 `AGENT-INDEX.md`（及编码红线 `docs/standards/coding/code-quality.md`；改 Vue 页时读 `docs/standards/frontend/` 对应速查卡）；若状态仍为 `DISCUSSION` 或存在未决阻断冲突，立即停止并报告。

---

## 2. 逐项 Task TDD 执行循环

对工单中的每个 Task 按 **`Contract -> Provider -> Consumer`** 顺序逐个推进，不跳步、不跨出声明的 `affected_repos`：

```text
1. 编写/更新失败测试（Red：断言目标行为、边界状态与错误分支）
→ 2. 最小化代码实现（Green：复用现有公共组件与配置，禁止过度抽象与擅自加戏）
→ 3. 运行本仓真实编译、Lint 与单测命令（以退出码 0 为准）
→ 4. 自查 git diff（确认无调试残留、无越界修改、注释仅留中文 Why）
→ 5. 勾选 Task 并按仓库边界提交独立 Commit
```

### 执行期文档冻结纪律（防写放大）

- **严禁边写代码边跨目录修改 `PRD`、`Engineering`、`Milestone` 多份文档**！
- 若实施中途发现原工单未覆盖的细节并经用户确认，当下**仅记录在当前 `change.md` 第 4 节「执行期补充约束」栏**（L0 任务直接体现在测试断言与 Commit 中）；统一留待收口阶段由 `flow-govern` 提纯回写。
- 若发现根本性的架构冲突或需求闭环缺失，立即停止编码，退回 `flow-plan` 裁定，严禁用猜测性补丁掩盖。

---

## 3. 完工交接要求

全部 Task 单测与编译绿灯后：
1. 在 `change.md` 第 4 节如实填写已执行的测试命令、真实退出码与覆盖范围（绝不声称执行过实际未跑的验证）；
2. 将 CHG 状态置为 `VERIFYING`；
3. 若涉及页面交互或跨端链路，衔接 `flow-walkthrough` 做浏览器走查与分层 E2E；随后提示开启**全新干净会话**运行 `flow-review` 执行独立审查。
