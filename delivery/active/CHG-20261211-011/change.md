---
id: CHG-20261211-011
parent: delivery/milestones/M-oss-storage.md#阶段一清退-data-桶修复合成与全站图片直连缓存
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: H
---

# CHG-20261211-011：彻底清退 `data` 桶、修复视频/封面合成与全站图片直连 `files_public_base_url`

## Change

按 [ADR-0002](../../../docs/decisions/0002-oss-storage-and-caching.md) 执行第一阶段改造（**不做多余历史兼容与双套兜底**）：

1. **彻底清退旧桶 `data` 与遗留配置**：
   - 移除 `config/storage/object_storage.toml`、`config_online/storage/object_storage.toml.tpl` 与 `internal/config` 中的 `legacy_bucket` / `legacy_prefix`、`files_private_prefixes_verified`、`local_publication_crop` 门禁。
   - 收敛 `internal/infra/storage/minio.go` `resolve()` 仅认单一主桶 `wt-media`（拒绝 `s3://data/...`）；修复 `compose/upload.go` 裸 key 写入；将随机视频切片路径统一改为英文 `file-ku/video-slices/`（`config/media/slice_library.toml`、`config/compose/templates.toml` 及 `config_online/` 模板）；新增幂等清理 SQL，清理旧 `data` 桶残留引用。
   - 删除前端 `web/src/shared/utils/objectReadUrl.js` 硬编码 `data.bucket.oss.longyanyue.cn` 逻辑。
2. **修复合成封面与缩略图链路 + 不可猜测 Key + 3 天缓存头**：
   - `SavePublicationArtwork`、`SavePublicationCrop`、`UploadGeneratedImage`、`ThumbnailSweep` 全部直写 `wt-media` 公开图片前缀，不再被 `PrivatePrefixesVerified` 阻断。
   - 图片与缩略图写入 OSS 时统一附带不可猜测随机/哈希熵 Key，并写入 `Cache-Control: public, max-age=259200`（3 天，可配置）。
3. **全站图片直连 `files_public_base_url`，彻底删除服务端图片代理**：
   - `FileView` / `ImageAsset` / `CoverTemplate` / `ComposeOutputThumbnail` / `Work` / `Replication` 统一返回直连 `public_url` 与 `thumbnail_url`（无缩略图时前端自动展示 `public_url`）。
   - 删除 `GET /api/v1/file-resources/:token/image`、`GET /api/v1/file-access/:file_id/:expires/:signature`、`GET /api/v1/file-access/:file_id/:expires/:signature/image` 及 `/files/:id/thumbnail`、`/image-asset/:id/thumbnail`、`/work/:id/thumbnail` 图片代理路由；保留 `/api/v1/file-resources/:token` 专供私有视频下载/预览与片头广告视频引用。
   - 前端 `FileThumbnail.vue` 改为原生 `<img loading="lazy">`，Canvas 裁剪与封面编辑器改为干净简单 CORS `GET`（`credentials: 'omit'`）直连 OSS。
   - 在 `deploy/DEPLOYMENT.md` 记录网关大视频前缀屏蔽与单 IP 限速 TODO。

### 按序执行任务

- [x] **Task 1 (`wt-media-cloud` storage/config)** — 移除 `legacy_bucket`/`legacy_prefix` 与 `files_private_prefixes_verified` 门禁，支持写对象 `CacheControl`，收敛 `minioStore.resolve()` 至单一 `wt-media` 桶，修复 `compose/upload.go`，补充清理脚本与部署 TODO。
- [x] **Task 2 (`wt-media-cloud` files/image/production/work/publish)** — 公开图片 Key 加 12 位随机/哈希熵，`FileView` 与相关 DTO 输出 `public_url` / `thumbnail_url`，删除 `/image`、`/file-access/`、`/thumbnail` 图片代理路由及 `ProtectedCover` 15 分钟签名逻辑。
- [x] **Task 3 (`wt-media-cloud/web`)** — 删除 `objectReadUrl.js`，重构 `FileThumbnail.vue`、`files.js` 及各页面直接渲染 `thumbnail_url || public_url`，Canvas 裁剪/编辑改用简单 CORS `GET` 直连 OSS。
- [x] **Task 4 (验证)** — 通过 `wt-media-cloud` 全量 Go 单测（`go test ./internal/... ./cmd/...`）与前端测试（`npm test`）。

## Done When

- [x] 全仓零 `legacy_bucket`/`data.bucket.oss` 引用，`SavePublicationArtwork` 与 `ThumbnailSweep` 默认可用。
- [x] 全站图片均通过 `files_public_base_url` 直连 OSS 且写入 `Cache-Control: public, max-age=259200`；服务端 `/image`、`/file-access/`、`/thumbnail` 图片代理路由已删除。
- [x] `go test ./internal/... ./cmd/...` 与 `web && npm test` 全部退出 0。

## 执行期补充与验收记录

- **执行期补充约束**：遵循“不过度兼容与双套兜底、历史脏数据直接清理”原则；随机视频切片前缀改为英文 `file-ku/video-slices/`；网关阻断/限速以 TODO 记入 `deploy/DEPLOYMENT.md`。
- **实测验证结果**：
  - `wt-media-cloud` 分支 `feat/oss-storage-unification` 提交 `bd257b74`（72 files changed, +542/-729）
  - `go test ./internal/... ./cmd/...` 全量通过（0 失败）
  - `web && npm test` 186/186 test files、1426/1426 tests 全量通过
