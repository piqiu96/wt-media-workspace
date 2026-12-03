<!-- governance: class=index default_load=always -->

# 文档入口

这里列出当前有效文档的入口。具体事实由各自 Owner 维护，本文不复制正文。

## 当前事实

- [产品需求](product/README.md)：用户问题、核心业务流程、业务规则、边界、状态和动作。
- [工程设计](engineering/README.md)：系统架构、模块职责和技术实现边界。
- [接口契约](contracts/README.md)：跨仓接口治理和提供方定义入口。
- [技术决策](decisions/README.md)：少量长期有效的重大技术取舍。
- [通用规范](standards/README.md)：研发、视觉、交互和文档规则。
- [运行与部署](devops/README.md)：端口、部署和运行配置入口。

## 设计过程与原型

[现有设计导航](design/README.md) 是历史工作稿的过渡索引，不是正式事实源；不再新增长期 Design 文档。新设计讨论放本机临时目录，确认后回写 PRD 和最终原型，旧工作稿逐步承接后删除。

可操作原型的唯一代码位置是 Cloud `web/example/`：
- `common/`：公共组件和视觉交互参考。
- `proto/`：最终确认的业务原型。

Workspace 不维护第二份原型代码，也不把临时 Design 文档当作正式事实源。原型必须引用对应 PRD；PRD 不重复抄写原型已表达清楚的简单布局和交互。

## 交付

- `delivery/LEDGER.md`：当前交付索引。
- `delivery/planned/`：已确认、尚未启动的工作。
- `delivery/active/`：正在执行的 CHG。
- `delivery/milestones/`：当前业务里程碑。
- `delivery/completed/`：只有确有追溯价值的最终交付记录。
- `delivery/reports/`：有独立价值的专项审计报告。

CHG 记录本次实施范围和验收，不复制 PRD 或工程设计。Evidence 只保留关键验证结论和必要审计证据；中间日志、命令输出、临时分析放本机临时目录，不提交。

## 维护原则

一条事实只维护一处。发现内容过期、重复或冲突时，先找到 Owner，在 Owner 位置修正，再更新必要入口。Git / PR 负责历史追溯，不另建历史副本。

文档写作使用自然语言，先给结论，不为满足模板而扩写。需求讨论中的脑爆、拷问、Design 草稿均为临时材料；确认后将业务结论写入 PRD、体验保留在最终原型，临时材料删除。
