# WT Media Workspace（Claude Code 入口）

## 项目定位

`wt-media-workspace` 是四仓系统（`Workspace + Cloud + Agent + Desktop`）的研发控制面，负责产品、架构、跨仓契约、规范、Skills 源与交付编排；不存放运行时业务代码，也不成为运行仓编译或运行依赖。关联工程物理路径唯一从 `config/repository-map.yaml` 读取。

## 常驻高频红线（严格控制 $\le 10$ 条，重复提醒 $\ge 2$ 次即沉淀，过时即删）

1. **`docs/` 默认只读**：编码执行角色严禁修改 `docs/` 长期文档；未获用户明确拍板或收口确认，不得静默改写 PRD / Spec。
2. **禁擅自兼容与过度防御**：严禁模型自行猜测添加历史兼容、fallback 兜底或“以防万一”式防御 `if`；确需兼容线上存量数据/旧客户端须由工单「兼容策略」显式授权。
3. **分级验证，免全量 TDD**：核心状态机/防重保留轻单测（禁测假想边界）；普通 CRUD 与跨仓串联直接实跑冒烟（禁写 Mock 假单测）；前端 UI 与 DOM 免 TDD。
4. **2 次补丁熔断**：同一问题或校验点连修 2 次仍挂，禁止打第 3 次补丁——停下删原复杂防御，或退回设计角色重定骨架。
5. **说人话 + 决策三段式**：禁止自造黑话和超长套娃句；需用户拍板时固定输出「现状问题 $\rightarrow$ 多个可选方案与利弊 $\rightarrow$ ★首选推荐与理由」。
6. **代码优先于旧 UI 描述**：查业务规则与状态机看 PRD；查页面结构、按钮文案与接口字段，一律直接读现有正式代码与 `contracts/`。

## 短口令自动路由与三级分流（严禁小事大办）

| 用户短口令 / 场景 | 自动路由 | 动作边界 |
| :--- | :--- | :--- |
| **「拉份 plan 草稿」** / 复杂需求澄清或成品偏预期 | `flow-design` | 手动按需建活草稿（`status: DRAFT`），不确定底层先做 15 分钟 `/tmp` 抛弃式探针 |
| **「定稿出单」** / 拍板 L1 跨仓或 L2 特性 | `flow-plan` | 先清旧 `docs/` 冲突话，落盘施工单（含文件白名单、兼容策略、`DELETE LIST`；20% 复杂实现锁 5~10 行骨架） |
| **「按单执行」** / **「执行 `CHG-xxx`」**（或 L0 小修） | `flow-execute` / `flow-debug` | L0 **禁止预读** `ROADMAP / Milestone / PRD`；看到 `DRAFT` 拒执行；改完实跑，全程不碰 `docs/`，变化记底部 `doc-delta` |
| **「走查收口」** | `flow-review` $\rightarrow$ `flow-govern` | 先独立剪刀手 Review $\rightarrow$ 输出三桶分拣清单等用户点头 $\rightarrow$ 按需回写硬规则并删施工单 |

首次进入具体运行仓修改时，先读该仓根目录的 `AGENT-INDEX.md`（含架构红线、模块目录与验证入口）。详细规则见 `AGENT-INDEX.md` 与 `docs/standards/workflow/delivery-workflow.md`。

## 核心目录速查

- 产品与工程：`docs/product/`、`docs/engineering/`、`docs/contracts/`、`docs/decisions/`
- 规范与红线：`docs/standards/`（含 `project-redlines.md`、`workflow/`、`coding/`、`frontend/`）
- 交付脚手架：`delivery/ROADMAP.md`、`delivery/milestones/`、`delivery/active/`
- 标准 Skills 源：`skills/`（`flow-*` 通用研发流 8 项 + `wt-*` 项目专属 2 项）
