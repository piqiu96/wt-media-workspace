<!-- governance: class=stable default_load=task -->

# 多仓轻量研发交付工作流

本规范定义 WT Media 四仓（`Workspace + Cloud + Agent + Desktop`）的日常研发分级流转、跨模型交接、轻量并行隔离与发布冻结规则。

---

## 1. 入口三级分流闸（Triage Gate）

AI 收到任务后必须先判级，**严禁让小任务触发重型文档预读或创建 CHG**：

| 级别 | 适用场景 | 上下文加载与单据 | 标准流转路径 |
| :--- | :--- | :--- | :--- |
| **L0 快路径**<br>*(Quick Task)* | 单仓小 Bug、文案/样式微调、局部重构（不改跨仓契约与核心业务状态） | **不读** `ROADMAP` / `Milestone` / `PRD`；不建 CHG；按需用 `.ai/WORK_STATE.md` 交接 | `复现失败单测(Bug)` $\rightarrow$ `最小修改+单测绿灯` $\rightarrow$ `按需页面确认` $\rightarrow$ `干净会话 Diff Review` $\rightarrow$ `合入 main` |
| **L1 常规 CHG** | 已有模块的业务功能增强、跨仓字段调整（业务模型已清晰） | 按引用读目标 `product` / `contracts`；建单文件 `delivery/active/<CHG>/change.md` | `核对契约/表字段` $\rightarrow$ `建 change.md` $\rightarrow$ `TDD 编码` $\rightarrow$ `联调走查 + Playwright(Mock Agent) E2E` $\rightarrow$ `独立 Review` $\rightarrow$ `合入 & 收口销毁 CHG` |
| **L2 完整特性 / 大架构重构** | 0$\rightarrow$1 新模块、复杂跨端交互，或底层存储/调度大重构 | 产品向定 `product` + `proto`；技术向写 `decisions` ADR + `engineering`；建薄 `Milestone` 切多个 `CHG` | `脑爆拷问 + 技术探针(Spike)` $\rightarrow$ `产品/原型或 ADR 定稿【人工门禁1】` $\rightarrow$ `契约与 CHG 切票【人工门禁2】` $\rightarrow$ `按 CHG 走 L1 闭环` $\rightarrow$ `Milestone 退场` |

---

## 2. 跨模型零打字交接（Gemini 设计 $\rightarrow$ Codex 执行）

不维护野生临时文件，统一复用以下两个标准交接信箱：

1. **L1 / L2 正式任务 $\rightarrow$ 单文件 `delivery/active/<CHG>/change.md`**（不另建 `plan.md` 或 `checkpoint.md`）：
   - 设计端落盘包含：**目标与明确不改红线**、**精确引用链接**、**新增/修改表字段与接口字段**、**指定参考的现成 `.vue` 样板页**、**按 `Contract -> Provider -> Consumer` 排序的 Task 清单与验证命令**。
   - 执行端接单指令：`执行 CHG-xxx`。
2. **L0 快路径或走查多点返工微调 $\rightarrow$ `.ai/WORK_STATE.md`（Git 忽略）**：
   - 分析端将根因、具体修改文件/样式调整项与测试命令覆写至 `.ai/WORK_STATE.md`（不往 `change.md` 追加返工聊天记录）。
   - 执行端接单指令：`按 .ai/WORK_STATE.md 执行`。

---

## 3. 主从双槽并行与跨仓实施纪律

1. **默认不建 Worktree，并行才按需建**：
   - **主目录热联调槽（`wt-media-*` 原目录）**：承接所有日常单任务开发、L0 快路径，以及真实浏览器联调走查与 E2E（复用现成依赖与 `bin/control.sh` 端口，零启动成本）。
   - **后台纯编码槽（`.worktrees/<CHG>/`）**：仅当主目录正在联调/修收尾 Bug，需同步启动下一个新 CHG 编码时，显式使用 `--worktree` 创建隔离工作树。后台槽**仅运行代码编写与本仓单测（`wt test fast/repo`），禁止启动全局服务抢占端口**。
2. **跨仓编码铁律**：同一 CHG 涉及多仓时，严格按 **锁契约文档 $\rightarrow$ 写提供方（Cloud / Agent 接口）并过单测 $\rightarrow$ 写消费方（Vue / Desktop 调用）** 顺序推进，各仓独立提交。
3. **验证先于 Review**：必须先完成本仓单测、本地联调走查与分层 E2E（日常跑 `Cloud + Mock Agent` Playwright，真实外部社媒平台仅做受控走查或发版前冒烟），拿到真实退出码证据后，再开**全新的干净会话/只读 Subagent** 执行独立 Diff Review；若 Review 触发修改，必须重跑受影响测试。

---

## 4. 收口清理与发布冻结解耦

1. **完工即清**：CHG 合入 `main` 后通过 `flow-govern` 完成必要事实回写，随即删除 `delivery/active/<CHG>/`（如开了 Worktree 同步移除）；Milestone 全部完成后退场删除该 `M-*.md` 并刷新薄 `delivery/ROADMAP.md`。
2. **日常合入与 Release 解耦**：
   - 日常任务合入 `main` **不修改发布清单或版本矩阵**；
   - 仅当需要打包客户端/正式上线时，从 `main` 触发独立发布流程（见 `scripts/release/README.md` 与 `flow-release`）：为变更仓打不可变组件 Tag $\rightarrow$ 提交 `releases/manifests/<产品Tag>.yaml` $\rightarrow$ 核对四仓 Compare $\rightarrow$ 运行 `submit_tag.py --push --verify` 触发 CI 构建与资产校验。Tag 一旦创建严禁覆盖，发现缺陷回 `main` 修复后发新 RC/版本。
