<!-- governance: class=index default_load=task -->

# 前端规范

本目录存放 Web / Desktop 共用前端的规范，分两层：基础规范定义系统怎么搭，细则规范定义页面怎么组织、反馈怎么给。

| 层级 | 文档 | 回答的问题 |
|---|---|---|
| 基础 | [前端架构与视觉规范](前端架构与视觉规范.md) | 用什么技术、什么组件、什么 Token、放在哪一层实现？ |
| 基础 | [前端交互规范](前端交互规范.md) | 用户执行动作后发生什么，系统怎么反馈？ |
| 细则 | [AdminUI 页面规范](AdminUI页面规范.md) | 后台页面怎么组织信息和操作？ |
| 细则 | [用户反馈规范](用户反馈规范.md) | 反馈用哪个组件、什么时候消失？ |

## 一件事只有一个地方给最终答案

按问题所属领域找事实源，不按优先级覆盖：

- **页面信息架构**（区域构成、字段顺序、ID 展示、操作位置与数量、Tabs、SummaryMetrics 是否展示、Drawer 结构与宽度）→ [AdminUI 页面规范](AdminUI页面规范.md)；
- **行为与反馈**（点击、权限显隐、打开与关闭、提交、确认、Loading、异步结果）→ [前端交互规范](前端交互规范.md)；
- **实现与视觉基础**（TDesign、Token、shared/ui、样式层级、Cloud / Desktop 边界、AI 修改约束）→ [前端架构与视觉规范](前端架构与视觉规范.md)。

其他规范只引用事实源，不重复定义同一问题。跨规范冲突的核对顺序、例外与 review 流程见 [AdminUI 页面规范](AdminUI页面规范.md) §0。

## 视觉基线与变更方式

采用冷灰白、克制的品牌蓝、清楚的字号层级、按字段关系组织的表单与详情、轻提示和有视觉中心的批量结果。具体 Token、密度和组件要求只在[前端架构与视觉规范](前端架构与视觉规范.md)定义，布局与容器只在[AdminUI 页面规范](AdminUI页面规范.md)定义。

区分两种变更：普通定点修补按 **PATCH** 冻结无关范围；需求方明确要求视觉重构，并审定视觉基线、规范差异、公共影响和验收场景后，按 **REDESIGN** 实施。已审批的视觉目标与审定后的规范共同构成验收依据，不以库默认样式或旧条款降低目标。未经审核的图稿不自动覆盖规范，更不覆盖业务权限、真实执行与异常恢复。

实施方式与差异清单见[前端架构与视觉规范](前端架构与视觉规范.md) §8.1；视觉验收见 §8.2。批准规范不等于已完成代码迁移：公共规范面向全站，具体改动按已确认范围分批实施，先验证公共能力，再推广页面。

## 可操作参考与原型

[打开公共HTML参考](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/common/index.html) · [公共参考复用说明](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/common/README.md) · [业务原型起始页](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/proto/starter.html) · [窗口/代理完整原型](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/proto/browser-proxy/index.html)

公共参考与原型代码统一由 Cloud `web/example/common/`、`web/example/proto/` 维护，设计讨论只放本机临时工作区；确认后业务规则回写 PRD，最终体验保留在 Cloud 原型。Workspace 不再维护长期 Design 工作稿。新原型优先引用 Cloud 正式组件、主题和公共模式；已确认 HTML 原型保留原有表现，随实际修改逐步接入正式组件。正式规则仍由本目录四份规范维护，原型不成为第二套规则或正式产品运行依赖。
