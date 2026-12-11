<!-- governance: class=stable default_load=task -->

# OSS 存储与多级缓存工程设计

- **决策依据**：[ADR-0002：OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存](../../decisions/0002-oss-storage-and-caching.md)

## 1. 单一权威桶 `wt-media` 与路径规范

- **唯一存储桶**：`wt-media`（Garage S3：`s3.oss.longyanyue.cn`，公开域：`https://wt-media.bucket.oss.longyanyue.cn`）。彻底移除 `legacy_bucket` / `legacy_prefix` 与旧桶回退；任何 `s3://data/...` 或裸 key 非法路径不再静默落入旧桶。
- **对象前缀与读取模型**：
  - **公开图片前缀**（`Cache-Control: public, max-age=259200`，前端直连 `files_public_base_url`，不经 Cloud 转发）：
    - 上传图片：`file-ku/files/upload/image/<id>_<rand12>.<ext>`
    - 成片封面：`file-ku/files/generated/output/<id>_<rand12>.png`
    - 发布封面：`file-ku/files/generated/publication/<id>/<rand12>.<ext>`
    - WebP 缩略图：`file-ku/files/thumbnail/<id>_<sha12>.webp`
    - 第三方素材封面缩略图：`media-ku/material-cover/<material_id>_<sha12>.webp`
  - **私有大视频前缀**（Cloud 按需签发 15 分钟 S3 Presigned GET，浏览器 `<video>` / Agent 直连 OSS）：
    - 源素材视频：`media-ku/material/<material_id>.<ext>`
    - 合成成片：`media-ku/finalVideo/<output_id>.mp4`（H.264 / AAC / `+faststart`）
    - 上传视频（片头/广告）：`file-ku/files/upload/video/<id>_<rand12>.<ext>`
    - 片尾切片池：`file-ku/video-slices/*`（统一英文路径，替代原中文 `file-ku/随机视频切片/`）
- **简单 CORS `GET` 约定**：公开域 Nginx 对 `GET` 返回 `access-control-allow-origin: *`、对 `OPTIONS` 返回 `403`；前端 `<canvas>` 裁剪与封面编辑器读取公开图片时必须使用干净的 `fetch(url, { mode: 'cors', credentials: 'omit' })` 或 `<img crossOrigin="anonymous">`（禁止附带自定义 Header）。

## 2. 展示与发布画质隔离 & 自动退场（GC）

- **展示 vs 发布铁律**：列表/卡片/选择器展示 `thumbnail_url || public_url`；成片封面输入、模板渲染底图、封面裁剪与平台发布 100% 强制使用高清原图或成片首帧，严禁使用 320px 缩略图。
- **第三方素材封面**：发现/搜索入库后由后台任务 `MaterialCoverSweep` 异步下载转存 320px WebP 缩略图（~15KB）至 `media-ku/material-cover/`，更新 `materials.cover_thumbnail_key`；不提前转存高清原图。
- **全生命周期自动退场（`StorageRetentionSweep`）**：
  - **永不自动清理红线**：图片库、视频库、全部 `origin_type = "upload"` 人工上传文件、封面模板、片尾切片仅在人工删除且无引用时释放。
  - **未采用发现素材（默认 30 天）**：非人工上传、超过阈值未被合成选用且无在途任务 → 清理 OSS 源视频与封面缩略图并标记已回收。
  - **已发布/归档合成成片与对应发现源视频（默认 90 天）**：发布终态/归档超过阈值且无在途发布/复刻任务 → 删除 OSS 大视频，保留 DB 记录、指标快照与封面缩略图。
  - **系统生成发布封面原图（默认 90 天）**：仅 `publication_*` / `output_*` 类型且终态超阈值、无草稿/模板引用 → 回收原图，保留缩略图。

## 3. 双端本地硬盘 CAS 缓存（不占内存）

- **Local Agent（`wt-media-agent`）**：
  - 缓存目录：`<data_dir>/cache/blobs/<sha256[:2]>/<sha256>`，配合 SQLite/元数据记录 `size`、`last_used_at`。
  - 发布准备命中 `sha256` + `size` 时通过 `os.link()` 硬链接挂入尝试目录（跨分区降级复制），0 远端下载；未命中经 `download_verified` 校验后原子迁入 CAS 再硬链接。
  - 独立 LRU 清理：默认上限 **10GB**、最长保留 **14 天**；Local API 暴露缓存统计与清理能力，接入 `wt-media-desktop` 本地存储与清理面板。
- **Cloud Compose Worker（`wt-media-cloud`）**：
  - 本地只读缓存目录 `<work_dir>/cache/blobs/<sha256[:2]>/<sha256>`，默认上限 **20GB** LRU；源视频、片头/广告视频、片尾切片命中后以 `os.Link()` 硬链接进入 `runDir`，免除重复拉取 OSS。

## 4. 运维待办 TODO（后续按需加固）

记录于 `wt-media-cloud/deploy/DEPLOYMENT.md`：
1. 在 `wt-media.bucket.oss.longyanyue.cn` Nginx 网关屏蔽 4 个大视频前缀匿名访问（`/media-ku/material/`、`/media-ku/finalVideo/`、`/file-ku/files/upload/video/`、`/file-ku/video-slices/` 返回 `403`）；
2. 按需在图片公开域增加单 IP 限速（如 `limit_req` `30r/s burst 60`）。
