<!-- governance: class=index default_load=always -->

# 文档入口

这里是 Workspace 文档的唯一入口。各目录只维护自己负责的事实；本文件只负责导航，不复制正文。

## 当前事实

- [产品需求](product/README.md)：用户问题、核心业务流程、业务规则、边界、状态和动作。
- [工程设计](engineering/README.md)：系统架构、模块职责和技术实现边界。
- [接口契约](contracts/README.md)：跨仓接口治理和提供方定义入口。
- [技术决策](decisions/README.md)：少量长期有效的重大技术取舍。
- [通用规范](standards/README.md)：研发、视觉、交互和文档规则。
- [运行与部署](devops/README.md)：端口、部署和运行配置入口。
- [参考资料](reference/README.md)：少量有长期参考价值、但不拥有正式事实的材料。

## 设计与原型

最终可操作原型的唯一代码位置是 Cloud `web/example/`：
- `common/`：公共组件和视觉交互参考。
- `proto/`：最终确认的业务原型。

PRD 负责用户视角的核心业务流程、规则、边界、状态和动作；原型负责页面结构、视觉和具体交互。PRD 不重复描述原型已表达清楚的简单布局与交互，原型也不能代替 PRD 定义隐含业务规则。

脑爆、需求拷问、方案比较、页面草图和中间 Design 稿都属于临时工作材料，放在本机临时目录或 gitignored 工作区。设计确认后，业务结论写回 PRD，最终体验保留在 Cloud 原型，通用规则写入 Standards；临时材料删除。

[历史设计导航](design/README.md) 仅用于定位尚待迁移的旧工作稿，不是新设计文档的存放位置。不得在其中新增长期工作稿。逐项完成事实承接后，删除对应旧稿；导航本身不作为事实源。

## 交付

- `delivery/LEDGER.md`：当前交付索引。
- [已确认、尚未启动的工作](../delivery/planned/README.md)。
- [当前交付索引](../delivery/LEDGER.md)：查看正在执行和已确认的交付。
- [当前 Milestone](../delivery/milestones/README.md)。
- [已完成交付](../delivery/completed/README.md)：只保留确有追溯价值的最终交付记录。
- [专项报告](../delivery/reports/README.md)：只保留有独立价值的审计和检查报告。

CHG 记录本次实施范围和验收，不复制 PRD 或工程设计。Evidence 只保留关键验证结论和必要审计证据；中间日志、命令输出、临时分析放本机临时目录，不提交。

## 维护原则

一条事实只维护一处。发现内容过期、重复或冲突时，先找到 Owner，在 Owner 位置修正，再更新必要入口。Git / PR 负责历史追溯，不另建历史副本。

文档使用自然语言，先给结论，不为满足模板而扩写。需求讨论中的脑爆、拷问和 Design 草稿均为临时材料；确认后将业务结论写入 PRD、体验保留在最终原型，临时材料删除。
