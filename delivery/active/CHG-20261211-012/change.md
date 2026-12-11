---
id: CHG-20261211-012
parent: delivery/milestones/M-oss-storage.md#阶段二第三方素材封面缩略图转存与全生命周期退场-gc
status: VERIFYING
depends_on: ["CHG-20261211-011"]
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
---

# CHG-20261211-012：第三方素材封面 WebP 缩略图转存与 OSS 全生命周期自动退场（GC）

## Change

按 [ADR-0002](../../../docs/decisions/0002-oss-storage-and-caching.md) 执行第二阶段改造：

1. **第三方素材封面缩略图异步转存（仅 320px WebP ~15KB，不提前存原图）**：
   - `wt-media-cloud` 新增迁移 `migrations/20261211_140_storage_cover_thumbnail_and_retention.sql`（`source_contents` 新增 `cover_thumbnail_key`、`cover_thumbnail_synced_at`；`materials` 新增 `oss_reclaimed_at`；`composite_outputs` 新增 `video_reclaimed_at`）。
   - 新增定时任务 `MaterialCoverSweep`：异步抓取外部素材 `cover_url` 缩放为 320px WebP 上传至 `wt-media`（`media-ku/material-cover/<id>_<sha12>.webp`，带 3 天 `Cache-Control`）；DTO 优先输出本方公开缩略图 URL，前端 `MaterialCover.vue` 直连展示。
   - **画质铁律**：`OutputThumbnailWriter` 与发布链路强制只用高清原图或成片首帧，严禁使用 320px 缩略图。
2. **OSS 全生命周期自动退场（`StorageRetentionSweep`）**：
   - **红线保障**：图片库、视频库、全部 `origin_type = "upload"` 人工上传文件、封面模板、片尾切片**永不自动清理**。
   - 可配置天数（默认：`unused_material_days = 30`、`published_video_days = 90`、`generated_cover_original_days = 90`）：
     - 未采用发现素材 >30 天无活跃引用 → 清理 OSS 源视频与封面缩略图；
     - 已发布/归档合成成片 >90 天无在途发布/复刻任务 → 删除 OSS 大视频（保留 DB 记录、数据指标与缩略图）；
     - 系统自动生成的发布封面原图 >90 天且无草稿/模板引用 → 回收原图保留缩略图（升级原 `CoverReclaimSweep`）。

### 按序执行任务

- [x] **Task 1 (`wt-media-cloud` migration & config)** — 新增 `20261211_140_storage_cover_thumbnail_and_retention.sql` 与 `object_storage` 保留天数配置（默认 30/90/90 天）。
- [x] **Task 2 (`wt-media-cloud` contentpool/production)** — 实现 `MaterialCoverSweep` 异步转存 320px WebP 缩略图并挂载 `cover_url` 优先输出（保留 `OutputThumbnailWriter` 高清原图/首帧隔离）。
- [x] **Task 3 (`wt-media-cloud` files/production/scheduler)** — 实现 `StorageRetentionSweep`（严格保护人工上传/图片库/视频库），接入 `internal/bootstrap/jobs.go` 并补齐单测。
- [x] **Task 4 (验证)** — 全量通过 `wt-media-cloud` Go 单测与 Web 测试。

## Done When

- [x] `MaterialCoverSweep` 可将素材外链封面转存为 320px WebP 公开缩略图，且发布/合成严格不引用缩略图。
- [x] `StorageRetentionSweep` 单测覆盖 30 天未采用素材、90 天已发布成片、90 天系统封面回收，并显式断言人工上传/图片库/视频库永不触发清理。
- [x] `go test ./internal/... ./cmd/...` 与 `web && npm test` 退出 0。

## 执行期补充与验收记录

- **执行期补充约束**：封面字段实际位于 `source_contents.cover_url`，因此 `cover_thumbnail_key` 建在 `source_contents` 上同时服务发现池与素材库；模型同时保留内部 `OriginalCoverURL` 供 `OutputThumbnailWriter` 独占高清下载。
- **实测验证结果**：
  - `wt-media-cloud` 分支 `feat/oss-storage-unification` 提交 `948d652b`（17 files changed, +742/-28）
  - `go test ./internal/... ./cmd/...` 全量通过（含 `storage_lifecycle_test.go`）
  - `web && npm test` 186/186 test files、1426/1426 tests 全量通过
