<!-- governance: class=stable default_load=task -->

# OSS 存储与多级缓存工程设计

- **决策依据**：[ADR-0002：OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存](../../decisions/0002-oss-storage-and-caching.md)

## 1. 环境独立桶隔离与路径规范

- **按环境单桶隔离（严禁硬编码桶名）**：每个运行环境配置唯一权威桶及独立 S3 凭据——生产环境使用 `wt-media`（公开域 `https://wt-media.bucket.oss.longyanyue.cn`），开发/测试环境使用独立测试桶 `wt-media-test`（公开域 `https://wt-media-test.bucket.oss.longyanyue.cn`，仅授权测试桶 Key，物理隔离防误删）。业务代码与 SQL 严禁硬编码桶名，统一从 `config/storage/object_storage.toml`（线上为 `config_online/storage/object_storage.toml.tpl`）读取。
- **对象前缀与读取模型**（两套桶目录结构 100% 一致）：
  - **公开图片前缀**（`Cache-Control: public, max-age=259200`，前端直连 `files_public_base_url`，不经 Cloud 转发）：
    - 上传图片：`file-ku/files/upload/image/<id>_<sha256>.<ext>`
    - 成片封面：`file-ku/files/generated/output/<id>_<sha256>.png`
    - 发布封面：`file-ku/files/generated/publication/<id>_<sha256>.<ext>`
    - WebP 缩略图：`file-ku/files/thumbnail/<id>_<sha12>.webp`
    - 第三方素材封面缩略图：`media-ku/material-cover/<material_id>_<sha12>.webp`
  - **私有大视频前缀**（Cloud 按需签发 15 分钟 S3 Presigned GET，浏览器 `<video>` / Agent 直连 OSS；Cloud Compose Worker 进程内按 `file_id` / `object_key` 私有直读）：
    - 源素材视频：`media-ku/material/<material_id>_<sha256>.<ext>`
    - 合成成片：`media-ku/finalVideo/<output_id>_<sha256>.mp4`（H.264 / AAC / `+faststart`）
    - 上传视频（视频库广告/片头等）：`file-ku/files/upload/video/<id>_<sha256>.<ext>`
    - 片尾切片池：`file-ku/video-slices/<name>_<sha256>.mp4`（索引 `file-ku/video-slices/index.json`）
- **简单 CORS `GET` 约定**：公开域 Nginx 对 `GET` 返回 `access-control-allow-origin: *`、对 `OPTIONS` 返回 `403`；前端 `<canvas>` 裁剪与封面编辑器读取公开图片时必须使用干净的 `fetch(url, { mode: 'cors', credentials: 'omit' })` 或 `<img crossOrigin="anonymous">`（禁止附带自定义 Header）。

## 2. 内容寻址写入协议、画质隔离与生命周期退场

- **内容寻址不可变写入协议**（统一覆盖合成成片、原素材准备、文件库/封面/生成图、发布裁切封面、片尾切片与复刻独立素材）：
  - **路径即内容身份**：全部 6 类正式对象路径统一包含业务 ID 与完整 `SHA256`（`<id>_<sha256>.<ext>`），并将完整 `object_key` 持久化到业务表（下载展示文件名与 `object_key` 解耦）。不同内容数学上不可能撞到同一路径，同内容重试天然幂等——**不依赖存储侧 `If-None-Match` 条件写（适配 Garage v2.3.0 等无条件写存储），也不维护额外路径账本表**；
  - **极简 3 步上传校验**：本地计算 `SHA256` 生成路径 → 直接发起带整对象/分片 `Content-MD5` 的上传（0 写前 `HEAD`）→ 上传成功后做 **1 次 `Stat` 字节数校验**（0 写后全量 `GET` 回读，调用方不重复 `Stat`）。

```mermaid
flowchart LR
    Hash["1. 本地计算 SHA256\n生成 <id>_<sha256>.<ext>"] --> Upload["2. 直接上传 (0 写前 HEAD)\n整对象 / 分片 Content-MD5"] --> Stat["3. 单次 Stat 校验字节数\n(0 写后 GET 回读)"] --> Commit["写入业务表 object_key 提交"]
```

- **展示 vs 发布铁律**：列表/卡片/选择器展示 `thumbnail_url || public_url`；成片封面输入、模板渲染底图、封面裁剪与平台发布 100% 强制使用高清原图或成片首帧，严禁使用 320px 缩略图。
- **第三方素材封面**：发现/搜索入库后由后台任务 `MaterialCoverSweep` 异步下载转存 320px WebP 缩略图（~15KB）至 `media-ku/material-cover/`，更新 `materials.cover_thumbnail_key`；不提前转存高清原图。
- **业务库删除同步物理清理（短事务围栏 + 事务外删 OSS）**：
  - 图片库（`image_asset`）与视频库（`video_asset`）删除无引用资产时，在同一 MySQL 短事务内完成 `LockAvailable` 行锁 → 全量业务引用校验（含 `compose_strategies`）→ 删除库记录并标记 `operations_files.deleted_at` 围栏；**事务提交后**立即删除 OSS 原对象与缩略图，成功后硬删 `operations_files` 行。OSS 瞬时失败时由文件管理「重试删除」兜底。
- **全生命周期自动退场（`StorageRetentionSweep`）**：
  - **永不自动清理红线**：图片库、视频库、全部 `origin_type = "upload"` 人工上传文件、封面模板、片尾切片仅在人工删除且无引用时释放。
  - **未采用发现素材（默认 15 天）**：非人工上传、超过阈值未被合成选用且无在途任务 → 清理 OSS 源视频与封面缩略图并标记已回收（读侧返回 `material_archived: true` 且不发 OSS/外链请求）。
  - **已发布/归档合成成片与采用发现源视频（默认 30 天）**：发布终态/归档超过阈值且无在途发布/复刻任务 → 删除 OSS 大视频，保留 DB 记录、指标快照与主封面缩略图（读侧返回 `video_archived: true`，并发撞删返回 `410 media_retention_expired`）；已采用发现源视频按 `MAX(关联 compose_tasks.created_at)` 滚动 30 天回收。
  - **系统生成封面原图与按需缩略图（备选图 7 天 / 已引用主封面 30 天 / 无引用弃单 7 天）**：候选封面改为高质量 JPEG（q=92），仅对人工上传、成片第 1 张主封面及模板主比例生成 320px WebP 缩略图；第 2~4 张未选中候选图 7 天后回收原图，已引用封面原图 30 天后回收原图留主缩略图，无引用弃单 `publication_crop` / `publication_template` 超过 7 天物理清理。

## 3. 双端本地硬盘 CAS 缓存（不占内存）

- **Local Agent（`wt-media-agent`）**：
  - 缓存目录：`<data_dir>/cache/blobs/<sha256[:2]>/<sha256>`，配合 SQLite/元数据记录 `size`、`last_used_at`。
  - 发布准备命中 `sha256` + `size` 时通过 `os.link()` 硬链接挂入尝试目录（跨分区降级复制），0 远端下载；未命中经 `download_verified` 校验后原子迁入 CAS 再硬链接。
  - 独立 LRU 清理：默认上限 **10GB**、最长保留 **14 天**；Local API 暴露缓存统计与清理能力，接入 `wt-media-desktop` 本地存储与清理面板。
- **Cloud Compose Worker（`wt-media-cloud`）**：
  - 本地只读缓存目录 `<work_dir>/cache/blobs/<sha256[:2]>/<sha256>`，默认上限 **20GB** LRU；源视频、视频库素材（按 `file_id` 解析）、片尾切片命中后以 `os.Link()` 硬链接进入 `runDir`，免除重复拉取 OSS。

## 4. 运维待办 TODO（后续按需加固）

记录于 `wt-media-cloud/deploy/DEPLOYMENT.md`：
1. 在公开域 Nginx 网关屏蔽 4 个大视频前缀匿名访问（`/media-ku/material/`、`/media-ku/finalVideo/`、`/file-ku/files/upload/video/`、`/file-ku/video-slices/` 返回 `403`）；
2. 按需在图片公开域增加单 IP 限速（如 `limit_req` `30r/s burst 60`）。
