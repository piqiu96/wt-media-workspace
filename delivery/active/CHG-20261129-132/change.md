---
id: CHG-20261129-132
parent: delivery/milestones/M4-content-production.md#运营文件与资源库
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-agent", "wt-media-desktop", "wt-media-workspace"]
risk: H
---

# CHG-20261129-132：运营文件、资源库与封面生命周期

## Change

按用户确认的[评审方案](../../../docs/design/resource-filter-and-settings.md#43-文件管理资源库与发布用图评审2026-11-29)实施。Cloud 承接文件位置和权限、目录查询、缩略图、库登记与原图回收。共享 Vue 同时交付 Web 与桌面入口。发布 Agent 沿用已校验的正式原图授权。

实施顺序为文件基础与目录、视频登记及封面归属、缩略图与历史回收。保留历史文件 ID、实际对象位置和已发放公开链接。旧图片库登记按来源与引用核对。

[当前验收记录](evidence/verification.md)保存安装包、测试和共享存储上线阻塞。

## Done When

- [ ] 文件目录、来源、搜索和占用原因准确。公开链接与存量预览下载可读。
- [ ] 图片与视频主动入库复用文件。成片优先保存素材封面。发布确认保持同一位置的文件 ID，冻结后仍读取完整确认原图。
- [ ] 缩略图异步生成且换图后刷新，未授权不能读取。原图回收经过结算与引用验证，历史缩略图仍可读取。
- [ ] 迁移、权限、Web 和重新构建的起飞客户端均有验收证据。
