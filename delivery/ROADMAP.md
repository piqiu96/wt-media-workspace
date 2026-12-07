# WT Media 交付路线图（Roadmap）

本文件仅维护系统级演进概览、当前聚焦阶段与后续待办方向池，不记录历史 CHG 统计流水账。各模块当前有效业务规则见 [`docs/product/`](../docs/product/README.md)，工程架构见 [`docs/engineering/`](../docs/engineering/README.md)。

---

## 1. 已交付上线基线

- **基础底座与账号环境**：四仓协作与发布流水线、三角色会话体系、社媒账号矩阵、BitBrowser 窗口与代理管理（见 [用户与账号管理](../docs/product/modules/account.md)）。
- **内容挖掘与自动生产**：抖音链接导入与关键词策略挖掘、Cloud FFmpeg 多组成片合成与自动生产调度、作品列表与 B 站六项公开指标（见 [内容挖掘](../docs/product/modules/discovery.md)、[素材生产](../docs/product/modules/production.md)、[作品管理](../docs/product/modules/works.md)）。
- **单条快速发布与运营工具**：百家号快速发布、AI 标题/简介辅助、图片库与封面模板工具（见 [发布管理](../docs/product/modules/publishing.md)）。

---

## 2. 当前在途收尾（VERIFYING / IN_PROGRESS）

活跃交付项见 [`delivery/LEDGER.md`](LEDGER.md)，阶段看板见 [`delivery/milestones/`](milestones/README.md)（阶段签收完结后即退场）：

1. **[M4 尾项：运营文件与资源库](milestones/M4-content-production.md)**：关联在途 [`CHG-20261129-132`](active/CHG-20261129-132/change.md)（缩略图刷新、原图引用结算回收与客户端验收）。
2. **[M7 多任务批次发布](milestones/M7-batch-publishing.md) & [M-publishing-plan 发布计划](milestones/M-publishing-plan.md)**：技术交付与走查修复已合入，待最终整体人工签收后退场。
3. **[M-publishing-operations 多平台发布扩展](milestones/M-publishing-operations.md)**：关联在途 [`CHG-20261126-130`](active/CHG-20261126-130/change.md)（B 站单条/批次/计划与原稿核验最终验收收口）。

---

## 3. 后续待办方向池（Backlog）

- **小红书平台发布适配与三平台联合回归**（前置：B 站发布闭环签收完结）。
- **全端正式版打包、升级、诊断与跨平台稳定性回归**（基于 `releases/manifests/` 发版验证链）。
- **暂缓冻结项**（重新立项前不启动）：抖音博主主动搜索与作者监控、跨平台评论/私信互动管理、独立综合数据统计看板。
