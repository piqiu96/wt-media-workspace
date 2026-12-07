# M-publishing-operations：多平台发布扩展与回归

- **状态**：`IN_PROGRESS`（活跃工单：[CHG-20261126-130](../active/CHG-20261126-130/change.md)）

## 1. 关联基线

- **产品规则**：[发布管理](../../docs/product/modules/publishing.md)、[作品管理（B 站作品指标）](../../docs/product/modules/works.md#b站作品指标)
- **技术设计**：[发布管理与运营工具工程设计](../../docs/engineering/specs/publishing-management.md)、[Cloud 内容生产工程设计](../../docs/engineering/specs/内容生产设计.md)
- **前置阶段**：[M7 批次](M7-batch-publishing.md)、[M-publishing-plan 计划](M-publishing-plan.md)
- **视觉与规范基线**：Cloud `web/example/proto/publishing-design` 及 [前端规范](../../docs/standards/frontend/README.md)

## 2. 本阶段切片与状态

### 广告画中画成片准备
- [x] `CHG-20261126-129`：广告画中画 + 片尾合成模式（`ad_pip_ending v1`）已合入验收。

### B站作品指标
- [x] `CHG-20261127-131`：已核实公开作品的 B 站六项指标采集与刷新闭环已合入验收。

### B站发布闭环
- [ ] [CHG-20261126-130](../active/CHG-20261126-130/change.md)（`VERIFYING`）：补齐 B 站单条、批次与计划自动上传/填表/投稿、原稿核验恢复（「人工检验」）、无头执行与登录态缓存及百度回归验收。

### 后续切片（待 B 站闭环签收后立项）
- [ ] 小红书平台发布适配与三平台联合回归。
