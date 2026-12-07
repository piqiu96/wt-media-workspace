<!-- governance: class=stable default_load=task -->

# 产品需求文档入口

本目录维护当前有效的产品业务事实（用户目标、角色权限、核心业务信息项、状态流转与异常边界）。系统技术实现见 [工程文档](../engineering/README.md)，通用视觉与交互规范见 [前端规范](../standards/frontend/README.md)，当前实施进度见 [交付路线图](../../delivery/ROADMAP.md)。

## 文档索引

- [产品总览与全局业务模型](overview.md)：项目定位、核心业务闭环、三角色模型与全局范围边界。
- **业务模块规格（`modules/`）**：
  - [用户与账号管理](modules/account.md)：用户角色、社媒账号矩阵、BitBrowser 窗口与代理管理。
  - [内容挖掘](modules/discovery.md)：抖音链接解析、关键词搜索与监控策略、自动转素材规则。
  - [素材生产](modules/production.md)：素材库、多组成片合成策略、任务批次、成片管理与文件下载中心。
  - [发布管理](modules/publishing.md)：发布计划、批次、单条任务、封面模板与图片库运营工具、公开核实与统计口径。
  - [作品管理](modules/works.md)：已核实公开作品列表、任务回链及 B 站作品六项指标。
  - [公开官网与桌面下载](modules/public-site.md)：`/home` 官网、登录页与三平台桌面客户端下载入口。

## 维护规则

1. **一域一档，原位更新**：需求变更直接融入所属模块文档对应小节，删除被替代的旧规则，不在文末堆叠日期补丁。
2. **与原型和代码分工**：本文档必须明确业务信息项与状态枚举全集，但不重复描述简单页面布局或数据库物理类型；0$\rightarrow$1 新模块体验在 Cloud `web/example/proto/` 孵化，正式上线后以 `web/src/` 正式页面为准。
