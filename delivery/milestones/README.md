<!-- governance: class=index default_load=task -->

# Milestone 业务闭环

本目录保存每个 M 由人工确认的业务闭环基线。

尚未确认的拆分必须显式标注 DRAFT，不能作为已批准的实现依据。

当前 M3 闭环见 [M3 内容挖掘 V2](M3-content-discovery-v2.md)：**M3 已于 2026-09-23 通过 E3 综合验收并由用户签收，状态为 `DONE`**（验收矩阵第 1～7 项全部通过，无 FAIL、无 NOT VERIFIED）。A～E1 有真实证据；C2/E2（博主搜索与作者策略）已于 2026-09-23 暂停并移出本期范围；逐阶段状态见该文件第 2.1 节，签收记录见第 2.2 节。M3 产品事实源为 [PRD 第四章：内容挖掘](../../docs/product/prd/详细文档/第四章_内容挖掘.md)。旧 M3-content-discovery.md 与 CHG-037～043 为 SUPERSEDED。M2 仍保持已验收 DONE。

M4-M5 于 2026-09-24 按用户确认方向完成闭环重划。M4 于 2026-09-26 进入 `IN_PROGRESS`；用户 2026-10-14 暂缓 M4-H2 人工走查，要求先执行 M5，M5 进入 `IN_PROGRESS`：

- [M4 Cloud 内容生产闭环](M4-content-production.md)：素材库 → 我的素材 → 人工 `compose_task` → Cloud Worker + FFmpeg → 我的成片 → 下载；
- [M5 策略自动生产与 Worker 资源控制](M5-automatic-production.md)：`compose_strategy.schedule` → Scheduler → Worker Pool → 自动成片。

两者共同依据[内容生产设计](../../docs/engineering/specs/内容生产设计.md#4-进程模型)；不再使用本地/Cloud Agent 合成、`production_rule`、`compose_pool_item`、成片池或成片领取对象。M4-A 的 `CHG-20260924-061` 已于 2026-09-27 关闭归档为 `DONE`（归档记录见 [`../completed/CHG-20260924-061/change.md`](../completed/CHG-20260924-061/change.md)）。M4 与 M5 于 2026-10-28 经用户统一走查签收，均进入 `DONE`（签收记录见 [CHG-20261015-098](../completed/CHG-20261015-098/change.md)）；两者各 CHG 的机器验收已逐项完成。

Milestone 不替代 Product、Engineering、MASTER PLAN、AI Spec、CHG 或 Evidence。它只回答：用户按什么顺序操作，以及哪些业务结果和真实外部效果必须同时成立，才能认为该 M 的一段闭环完成。

每张闭环卡只包含：

- 用户目标；
- 前置条件；
- 用户操作顺序；
- 系统与外部动作；
- 成功必须同时满足的事实；
- 失败时禁止出现的假成功；
- 对应 CHG。

CHG 必须引用一张闭环卡，只描述本次差距、修改范围、任务和验证方法，不重复维护完整业务流程。

## 事实与交付分别维护

稳定产品决策直接回写 PRD；工程技术选择进入 Engineering Spec，重大架构取舍按现有规则记录 Decision。Milestone 保存本阶段的业务交付与验收边界，CHG 保存具体实施范围与实际验证结果，不等整个 Milestone 结束才回写已确认的长期规则。

| 变化 | 写入位置 |
| --- | --- |
| 已确认且长期有效的产品规则、页面动作或异常处理 | 对应 PRD；Milestone 引用并调整交付边界 |
| 工程实现、安全或三端职责选择 | 对应 Engineering Spec，必要时 Decision；同步受影响交付边界 |
| 本阶段用户能完成什么、前置能力和验收条件 | 对应 Milestone；变化后重新核对候选 CHG |
| 本次具体修改、进展与验证结果 | 当前 CHG；必要时保留 evidence，不复制整套产品规则 |
| 不改变既定规则的实现缺陷 | 当前 CHG，不重复修改 PRD 或 Milestone |

未决建议显式标注，不能写成已批准需求。简短交接、正式回写及渐进加载遵循 `AGENT-INDEX.md` §4、§7；本目录不另建任务状态。

## 发布管理实施路线

依据 [PRD 第六章](../../docs/product/prd/详细文档/第六章_发布管理.md)与[已合并工程设计](../../docs/engineering/specs/publishing-management.md)。候选不是已创建/激活的 CHG。V1 产品范围以 PRD 为准，工程约束见 Engineering Spec §1.3。主路线见 [MASTER PLAN](../MASTER_IMPLEMENTATION_PLAN.md)。

| 顺序 | Milestone | 完成后用户可做什么 | 前置 |
| --- | --- | --- | --- |
| 1 | [M6 完整快速发布](M6-single-publishing.md) | 使用真实图片库、模板、AI和续编完成百度自动发布、全部结果处置、公开核实与成功统计 | 真实账号/环境、成片和文件服务；工具不依赖M7 |
| 2 | [M7 批次](M7-batch-publishing.md) | 配置并执行本人多账号的百度真实任务，处理资源缺口、人工卡点和未知结果，停止后安全收尾 | M6 |
| 3 | [M-publishing-plan 计划](M-publishing-plan.md) | 全部批次准备后启动并冻结，按 10% 规则推进，复用批次快捷处理，核实后达成或未达成结束；追加发布另建批次或计划 | M7 |
| 4 | [M-publishing-operations 后续平台](M-publishing-operations.md) | 依次开放B站、小红书并完成三平台任务/批次/计划回归，工具复用M6 | 整体依赖计划；B站适配可在M7及百度验收后先实施 |
| 5 | [M10 交付验收](../MASTER_IMPLEMENTATION_PLAN.md#m10打包升级诊断与稳定性验收) | 使用通过安装、升级、恢复和诊断验证的发布版本组合 | 工具与三平台阶段；不依赖 M8/M9 |

M6为`DONE`，2026-11-25用户确认验收通过，[CHG-20261120-106](../completed/CHG-20261120-106/change.md)已归档，当前无Active CHG。101已集中合入四仓现有代码并关闭，106统一承接图片库、模板与快速发布剩余闭环。102～105已合并技术切片退出Active；后续实现和整体验收不得因PR已合并而宣称完成。M7的107/108已完成技术交付并归档，M7为`VERIFYING`、Active CHG为None；真实可用本人Profile向下兼容与双端验收通过，多Profile为受控证据。用户授权依次交付107–109后统一整体验收，109可按已完成技术依赖启动；其余发布阶段仍为`NOT_STARTED`。2026-11-20用户确认图片库、模板和快速发布依赖前移M6，百度先交付，其他平台后续；M7只增加批量场景，计划及平台各保留完整业务闭环。每阶段原则上一个闭环CHG，阶段内部按任务串行，不按接口/技术层继续拆单。

M8互动、M9效果采集退出当前未来路线，原编号不复用；任务结果及发布成功统计仍随对应发布阶段交付。M0—M5历史验收不变。

执行时同步更新 Master 与闭环卡的状态、Active CHG，按实际 CHG 的 `parent` 核对归属；候选名称不是永久约束。`NOT_STARTED` 保留候选规划；`IN_PROGRESS` / `VERIFYING` 核对当前 CHG，无 Active CHG 的阶段间隙或待签收阶段需在两处 Evidence 字段引用已有交付证据；`DONE` 必须退出 Active CHG，并在两处引用验收证据。M10 的当前状态与证据由 Master 保存，不改写首次上线历史记录。

Cloud 已验收原型作为页面基线继续使用，原型入口见 [publishing-design 原型](https://github.com/piqiu96/wt-media-cloud/tree/main/web/example/proto/publishing-design)，验收证据以对应 CHG 记录为准；[首次上线](M-first-production-release.md)仅提供原范围的打包/部署证据，不能证明真实发布能力完成。

## 页面实施与验收基线

PRD 负责产品规则，Engineering Spec 负责技术方案，Cloud `web/example/proto/publishing-design/` 中已验收原型负责页面布局、交互和视觉基线。各发布 Milestone 列出本阶段原型入口及公共前端规范，不复制截图、CSS 或完整交互规范。

- 正式页面 CHG 必须在 References 引用本阶段的具体原型入口、相关源码位置、Cloud 原型 commit SHA 及公共前端规范，不能只写“参考原型”。实施与验收均固定到该 SHA，不随 main 漂移；预览使用服务启动输出中的实际访问地址与本阶段业务路由，不固定主机和端口。
- 验收使用实际页面与同一原型基线逐项对照，覆盖布局、操作路径、状态反馈、返回上下文、公共组件及视觉；记录核对的 Cloud 原型 commit SHA、实际实现版本、结果及差异，不以原型通过代替正式服务验收。
- AI 不得绕开原型重新设计界面、交互流程或视觉样式。接口/实现差异由研发在原框架内解决，技术补充纳入原区域；仅涉及业务规则或实质改变原型流程时由产品负责人确认后回写正式来源。不能将自行偏离的实现当成新基线。
- M10 在安装版回归时继续引用四个发布 Milestone 的原型入口，不另建页面基线或复制原型资料。

## Milestone 关闭检查

- 目标、用户路径、成功条件和验收矩阵已闭环，没有未解释的失败或遗漏。
- 没有遗留的 Active CHG、未收口阻塞或“只登记未处理”的当前事项。
- 下一 Milestone 的范围、依赖和未决事项清楚；没有把下一阶段内容混进当前闭环卡。
- 闭环卡只保留当前业务事实和验收结论，不写开发流水账、过程报告或临时分析。
- 已经稳定的产品事实已回写 PRD；执行过程记录按历史处置规则退出默认上下文。
