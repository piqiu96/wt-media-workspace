# M4：内容生产收尾（运营文件与资源库）

- **状态**：`VERIFYING`（M4–M5 核心视频合成与策略调度已签收归入正式文档，本卡仅保留在途文件生命周期收尾项，签收后整体退场）

## 1. 关联基线

- **产品规则**：[素材生产](../../docs/product/modules/production.md#596-下载中心定位)、[发布管理（图片库与封面模板）](../../docs/product/modules/publishing.md#66-图片库运营工具)
- **技术设计**：[Cloud 内容生产工程设计](../../docs/engineering/specs/内容生产设计.md#36-file_transfer_task)
- **跨仓契约**：[契约地图](../../docs/contracts/contract-map.md)
- **前端规范**：[视觉与样式](../../docs/standards/frontend/visual-tokens.md)、[页面布局](../../docs/standards/frontend/page-layout.md)、[交互与反馈](../../docs/standards/frontend/interaction-feedback.md)

## 2. 在途闭环与 CHG 切片

### 6. 闭环卡 M4-C：下载与发布衔接

原素材与成片通过受控 `file_transfer_task` 下载落地本机并校验大小与 Hash，为本地辅助发布提供可信文件源。

### 运营文件与资源库

- [ ] [CHG-20261129-132](../active/CHG-20261129-132/change.md)（`VERIFYING`）：统一 Cloud 文件位置与权限、目录搜索与占用原因、图片/视频主动入库复用、异步缩略图刷新及原图引用结算回收（Web 与桌面安装包双端验证收口后，本 Milestone 退场删除）。
