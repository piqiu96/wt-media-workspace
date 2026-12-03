<!-- governance: class=index default_load=never -->

# 历史设计材料迁移清单

本目录是历史遗留，不再作为新设计工作的存放位置。新的脑爆、需求拷问、方案比较、页面草图和中间原型放在本机临时目录或 gitignored 工作区。

设计确认后：
- 用户视角的核心业务流程、规则、边界、状态和动作写入 PRD；
- 最终页面结构、视觉和交互保留在 Cloud `web/example/proto/`；
- 跨页面通用规则写入 Standards；
- 必要的系统实现边界写入 Engineering；
- 临时材料和已被承接的旧稿删除。

以下文件暂时保留，是因为仍含有需要核对是否已被正式事实源或最终原型承接的内容。它们不是正式事实源，不得在其上新增结论：

| 文件 | 当前性质 | 退出条件 |
| --- | --- | --- |
| [内容运营](content-operations.md) | 模块导航及混合评审记录 | 将有效业务规则回写 PRD、原型入口回写 Cloud 后删除 |
| [发布管理](publishing.md) | PRD/原型导航及专项交互补充 | 核对专项交互是否已由最终原型表达；业务规则回写 PRD 后删除 |
| [封面模板](cover-templates.md) | 编辑器细节说明 | 与 Cloud 最终编辑器原型逐项核对，原型已表达的内容不再留文档 |
| [互动管理](interaction.md) | 产品流程和交互混合说明 | 核对第七章 PRD 和最终原型，补齐业务事实后删除 |
| [作品管理](works.md) | 产品流程和交互混合说明 | 核对作品管理 PRD 和最终原型，补齐业务事实后删除 |
| [运营资源与设置](resource-filter-and-settings.md) | 混合走查报告和未决建议 | 已确认规则写入对应 PRD/Standards；未确认建议删除或重新讨论后删除 |
| [内容挖掘](content-mining.md) | 大型设计/走查材料，含业务与实现差异 | 逐项核对第四章 PRD、Cloud 原型、当前代码；未确认推断不得直接写成事实 |
| [AI 提示词模板](ai-prompt-templates.md) | AI 业务能力说明及实现记录 | 将仍有效的任务输入/输出契约归入对应 Engineering/Contract/代码后删除 |

已确认的最终原型由 Cloud `web/example/` 维护。Workspace 不保存原型代码副本。以上材料在迁移前仅用于追溯和核对，不能覆盖 PRD、Engineering、Contract 或 Standards。

不要为迁移而创建新的归档目录或逐轮副本。每完成一个主题的承接，直接删除对应旧稿并修复引用。
