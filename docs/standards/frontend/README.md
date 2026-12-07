<!-- governance: class=index default_load=task -->

# 前端规范入口

本目录维护 Web / Desktop 共享 Vue 前端的视觉、布局与交互速查规范。双端共源架构与 Tauri 桥接见 [Web 与 Desktop 共源双模前端架构](../../engineering/architecture/frontend-dual-runtime.md)。

## 三张正交速查卡（一件事只在一处定义）

| 维度 | 规范文件 | 唯一回答的问题 |
| :--- | :--- | :--- |
| **皮相（CSS & Token）** | [视觉与样式规范](visual-tokens.md) | 用什么颜色/字号/间距 Token？五层样式怎么复用？按钮与状态 Tag 什么颜色？ |
| **骨架（空间布局）** | [后台页面布局规范](page-layout.md) | 列表页由哪几块组成？表格列怎么排？何时用 Dialog / Drawer / 独立页？详情怎么分区？ |
| **动作（交互与反馈）** | [交互行为与反馈规范](interaction-feedback.md) | 按钮叫什么名字？无权限隐藏还是禁用？防重提交、异步结果、批量操作与五类报错提示怎么处理？ |

## 变更模式与原型协同

- **变更分级**：常规局部修补按 **PATCH** 冻结无关区域；经产品负责人明确审定的视觉改版按 **REDESIGN** 分批推进，不得因加载新页面隐式污染未改版页面。
- **公共参考与原型生命周期**：公共模式参考位于 Cloud [web/example/common/](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/common/README.md)；`example/proto/` 仅作 0$\rightarrow$1 复杂新模块孵化沙盒，**模块正式上线合入 `main` 后即退役删除对应 `proto/`**，日常演进直接修改 `src/` 正式页并对齐仓库现有标杆页面。
