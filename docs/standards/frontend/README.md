<!-- governance: class=index default_load=task -->

# 前端规范入口

本目录维护 Web / Desktop 共享 Vue 前端的视觉、布局与交互速查规范。双端共源架构与 Tauri 桥接见 [Web 与 Desktop 共源双模前端架构](../../engineering/architecture/arch-frontend-dual-runtime.md)。

## 三张正交速查卡（一件事只在一处定义）

| 维度 | 规范文件 | 唯一回答的问题 |
| :--- | :--- | :--- |
| **皮相（CSS & Token）** | [视觉与样式规范](visual-tokens.md) | 用什么颜色/字号/间距 Token？五层样式怎么复用？按钮与状态 Tag 什么颜色？ |
| **骨架（空间布局）** | [后台页面布局规范](page-layout.md) | 列表页由哪几块组成？表格列怎么排？何时用 Dialog / Drawer / 独立页？详情怎么分区？ |
| **动作（交互与反馈）** | [交互行为与反馈规范](interaction-feedback.md) | 按钮叫什么名字？无权限隐藏还是禁用？防重提交、异步结果、批量操作与五类报错提示怎么处理？ |

## 全站标杆页面（经实图核验的正式对照范本）

日常开发新页面或改造旧页面时，优先对齐以下**已实图核验**的正式页面（同步配合 `web/example/common/` 活画廊）：

| 页面类型 | 标杆对照入口（`wt-media-cloud/web/`） | 核心对照点 |
| :--- | :--- | :--- |
| **全套公共组件活画廊** | `example/common/`（运行正式 `src/shared/ui/`） | 视觉 Token、列表、分层详情卡片、短弹窗/嵌套抽屉、960px 选择器、批量进度与四态空状态 |
| **标准管理列表页** | `src/modules/publication/pages/PublishingPage.vue`（列表态） | 页头、统计卡、筛选栏、高级筛选、表格与右固定操作列 |
| **标准短弹窗表单** | `src/modules/publication/components/PublishingRecoveryDialog.vue` | `ResourceOverlay`（居中 Dialog）+ `ResourceForm`、最小字段集、无免责勾选与统一底栏 |

> 其余正式业务页（如详情页、复杂嵌套抽屉等）以 `example/common/` 活画廊与壳组件为准统一收敛，未经实图核验严禁提前标为标杆。

## 公共活画廊、视觉参考图翻译与原型生命周期

- **公共组件活画廊（`web/example/common/`）**：`wt-media-cloud/web/example/common/` 必须**直接复用正式 `src/shared/ui/` 与正式主题样式**构建可运行 Vue 画廊，保证“参考所见即正式可用”；严禁维护与正式组件脱节的原生 HTML/CSS 假组件，凡不满足当前规范或已淘汰的示例一律果断退场删除。
- **视觉参考图（如 AI 生成稿）三档翻译与组件演进**：
  - **只借骨架、严守皮相**：从视觉参考图仅吸收**空间布局、信息权重与动作位置**，禁止照抄野生色值、阴影、装饰文案或野生控件，皮相与基础控件一律映射回本地 Token、TDesign 与 `src/shared/ui/`；
  - **三档映射**：① 已有能力直接复用（约 80%）；② 图中出现可跨模块复用的优秀新模式先按本地 Token 沉淀为 `src/shared/ui/` 公共组件并同步展示进 `web/example/common/` 活画廊与 [visual-tokens.md](visual-tokens.md)（约 15%）；③ 纯装饰或高维护成本效果主动舍弃（约 5%）。
- **变更分级与原型退场**：常规局部修补按 **PATCH** 冻结无关区域；经产品负责人明确审定的视觉改版按 **REDESIGN** 分批推进，不得隐式污染未改版页面。`web/example/proto/` 仅作 0$\rightarrow$1 复杂新模块孵化沙盒，**模块正式上线合入 `main` 后即退役删除对应 `proto/`**。
