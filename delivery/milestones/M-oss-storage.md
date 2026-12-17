# M-oss-storage：OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存

- **状态**：`IN_PROGRESS`（本阶段完结签收后即退场删除）

## 1. 关联基线

- **架构决策**：[ADR-0002：OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存](../../docs/decisions/0002-oss-storage-and-caching.md)
- **技术设计**：
  - [OSS 存储与多级缓存工程设计](../../docs/engineering/specs/infra-oss-storage.md)
  - [Cloud 内容生产工程设计](../../docs/engineering/specs/spec-03-production.md)
  - [发布管理工程设计](../../docs/engineering/specs/spec-04-publishing.md)

## 2. 本阶段 CHG 切片（三阶段有序推进）

### 阶段一：清退 `data` 桶、修复合成与全站图片直连缓存
- [x] [CHG-20261211-011](../active/CHG-20261211-011/change.md)（`VERIFYING`，`wt-media-cloud`）：
  - 彻底移除 `legacy_bucket='data'` / `legacy_prefix`、移除 `files_private_prefixes_verified` 门禁与前端 `objectReadUrl.js` 遗留，修复合成视频/合成封面/缩略图，切片目录统一英文 `file-ku/video-slices/`；
  - 图片 Key 增加不可猜测随机/哈希熵 + 写入 3 天 `Cache-Control: public, max-age=259200`；
  - 全站图片统一返回 `public_url` 与 `thumbnail_url` 直连 OSS（含 Canvas 简单 CORS `GET`），彻底删除 `/image`、`/file-access/`、`/thumbnail` 图片代理路由；附旧 `data` 桶数据库清理 SQL 与部署 TODO 说明。

### 阶段二：第三方素材封面缩略图转存与全生命周期退场 GC
- [x] [CHG-20261211-012](../active/CHG-20261211-012/change.md)（`VERIFYING`，`wt-media-cloud`）：
  - `source_contents` 增加 `cover_thumbnail_key`，新增 `MaterialCoverSweep` 异步转存 320px WebP 缩略图至 `wt-media`（发布/成片封面强制只用高清原图或成片首帧）；
  - 新增 `StorageRetentionSweep` 自动退场（30 天未采用发现素材、90 天已发布合成视频与系统生成历史封面原图），严格保障图片库/视频库及人工上传文件永不过期。

### 阶段三：双端本地硬盘 CAS 缓存与桌面端清理接线
- [x] [CHG-20261211-013](../active/CHG-20261211-013/change.md)（`VERIFYING`，`wt-media-agent` + `wt-media-cloud` + `wt-media-desktop`）：
  - `wt-media-agent` 落地 `<data_dir>/cache/blobs/` 本地硬盘 CAS（`sha256` 硬链接零拷贝、10GB / 14 天 LRU 自动淘汰 + Local API 统计/清理接口）；
  - `wt-media-cloud` Compose Worker 落地本地硬盘只读 CAS（20GB LRU + `os.Link`）；
  - `wt-media-desktop` 接入 Agent CAS 缓存体积展示与一键清理。
