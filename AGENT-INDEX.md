# WT Media Workspace Agent Index

本文件定义 `wt-media-workspace` 的长期 AI 协作规则、四仓职责路由、上下文渐进加载边界与三级研发交付纪律。`AGENTS.md` 与 `CLAUDE.md` 是指向本文件的平级薄入口。

---

## 1. 四仓职责与路由

物理路径统一从 `config/repository-map.yaml` 读取，严禁硬编码第二份路径：

| 仓库 | 主要职责 |
| :--- | :--- |
| `wt-media-workspace` | 系统级 Product、Architecture、Contract 索引、ADR、Standards、Skills 源与交付/发布控制 |
| `wt-media-cloud` | 业务事实中心（MySQL）、Go HTTP API、内容发现与 FFmpeg 合成 Worker，以及 Web / Desktop 共用的唯一 Vue 前端源码 |
| `wt-media-agent` | 运营电脑本地执行、BitBrowser 与浏览器自动化、文件下载落地、辅助发布及 B 站公开指标采集 |
| `wt-media-desktop` | Tauri 2 原生壳、系统桥、Local Agent Sidecar 进程管控与三平台安装包 |

## 2. 核心红线

- Workspace 不存放运行时业务代码，也不成为任何运行仓的编译或运行时依赖。
- 运行仓内部目录与本仓编码规则由各仓自身的 `AGENT-INDEX.md` / `DIRECTORY_MAP.md` 维护，Workspace 不重复抄写。
- 用户讨论、脑爆草稿与假设不自动成为实施授权；实施以明确指令及已确认的 `change.md` / `.ai/WORK_STATE.md` 为准。
- `skills/` 为唯一 Skill 源目录，各仓 `.claude/skills` 与 `.codex/skills` 生成副本禁止手改。

## 3. 系统事实来源

一条事实只维护一处，细则见 `docs/standards/workflow/doc-governance.md`：

| 位置 | 负责内容 |
| :--- | :--- |
| `docs/README.md` | 静态文档树总索引 |
| `docs/product/` | 产品总览（`docs/product/overview.md`）与各业务模块需求规则（`docs/product/modules/`） |
| `docs/engineering/architecture/` | 全局拓扑通信（`docs/engineering/architecture/system-architecture.md`）与前端共源双模架构（`docs/engineering/architecture/frontend-dual-runtime.md`） |
| `docs/engineering/specs/` | 复杂跨端模块的专题工程设计 |
| `docs/contracts/` | 跨仓协议归属地图与兼容性规则（具体 Schema 归提供方代码仓） |
| `docs/decisions/` | 极少数影响全局架构或技术选型的重大 ADR |
| `docs/standards/` | 按环节加载的流程规范（`docs/standards/workflow/`）、编码红线（`docs/standards/coding/`）与前端三张速查卡（`docs/standards/frontend/`） |
| `docs/devops/` | 端口总账与本地/线上部署入口 |
| `delivery/ROADMAP.md` | 系统演进概览、当前聚焦阶段与待办池 |
| `delivery/milestones/` | 当前施工阶段的薄基线与切片看板（完结即退场） |
| `delivery/active/` | 当前在途的单文件 `change.md` 工单（合入并提纯回写后清理） |
| `delivery/LEDGER.md` | 当前活跃 CHG 索引 |
| `config/` | 仓库映射、契约地图与工具链配置 |
| `skills/` | 扁平化管理的 10 个标准 Skills（`flow-*` 通用研发流 + `wt-*` 项目专属） |
| `scripts/` | 环境控制、分支/工作树与静态校验发布脚本（见 `scripts/README.md`） |
| `bin/` | 本地全端环境统一启停入口（`bin/control.sh`） |

## 4. 上下文渐进加载与入口分流

收到任何任务先过 **L0 / L1 / L2 分流闸**（详见 `docs/standards/workflow/delivery-workflow.md`）：

- **L0 快路径（单仓小 Bug / 文案样式 / 局部重构）**：直接进入目标运行仓读取相关代码与测试（或按 `.ai/WORK_STATE.md` 交接单执行），**禁止加载** `ROADMAP`、`Milestone`、`LEDGER` 或无关 PRD。
- **L1 / L2 CHG 任务**：先读 `delivery/active/<CHG>/change.md`，仅顺着工单列出的精确基线链接按需读取对应 `product`、`engineering`、`contracts` 与前端/编码规范卡。
- **进入运行仓**：先读该仓 `AGENT-INDEX.md`，定位不明再读 `DIRECTORY_MAP.md`，随后聚焦目标模块代码与测试。

### 默认不加载

默认严禁扫描：
- 全量业务代码或无关仓库；
- `delivery/completed/`；
- `delivery/reports/`；
- 历史分析、临时日志与构建缓存目录；
- 与当前环节无关的 `skills/` 源码或全量规范文档。

## 5. 标准研发流与跨模型交接

全生命周期由 8 个通用 `flow-*` 与 2 个专属 `wt-*` Skills 串联：

1. **探索与设计（`flow-design`）**：脑爆拷问消歧义 + 15 分钟技术探针 + 产品信息项/原型锚定（0$\rightarrow$1 用 `proto/`，上线即退役；常规迭代指定现成 `.vue` 样板页）。
2. **拆单与交接（`flow-plan`）**：L1/L2 落盘单文件 `delivery/active/<CHG>/change.md`（执行端输入 `执行 <CHG-ID>`）；L0 或走查返工覆写 `.ai/WORK_STATE.md`（执行端输入 `按 .ai/WORK_STATE.md 执行`）。
3. **编码与排错（`flow-execute` / `flow-debug`）**：默认在主仓任务分支推进（仅双开并行才按需创建后台纯编码 Worktree）；跨仓严格遵循 `Contract -> Provider -> Consumer` 与 TDD 循环；编码中途临时确认项仅记入当前施工单，冻结上游多文档修改。
4. **走查与审查（`flow-walkthrough` $\rightarrow$ `flow-review`）**：先完成真实页面走查与 `Cloud + Mock Agent` Playwright E2E，再开启**干净新会话/只读 Subagent** 执行独立 Diff Review；修复问题须重跑受影响测试。
5. **收口与发版（`flow-govern` / `flow-release`）**：合入 `main` 后执行 `flow-govern` 按 10 秒法则提纯回写并销毁施工单（Milestone 完结同步退场）；打包上线独立走 `flow-release`（组件不可变 Tag + `releases/manifests/*.yaml` + `--verify` 资产校验）。
