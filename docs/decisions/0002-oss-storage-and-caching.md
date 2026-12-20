<!-- governance: class=stable default_load=task -->

# ADR-0002：OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存

- **状态**：Accepted（2026-12-11）
- **关联设计**：[OSS 存储与多级缓存工程设计](../engineering/specs/infra-oss-storage.md)

## 1. 背景

旧存储实现处于 `data` → `wt-media` 迁移半成品状态，叠加对展示图片的过度防御（15 分钟 HMAC `/file-access/`、`Cache-Control: no-store`、`307` 随机预签名、`files_private_prefixes_verified` 门禁），导致：
1. 裸 key 或历史 `operations_files` 静默回退到旧桶 `data`，叠加 `SavePublicationArtwork` 门禁阻断，导致合成视频与合成封面频繁失败；
2. 抖音外链封面过期、缩略图任务停摆、15 分钟保护链过期造成大面积图片失效；
3. 图片每次在线走服务端或 307 重签，浏览器缓存命中率为 0；
4. Local Agent 发布与 Cloud Worker 合成每次全量重下远端文件，无跨任务本地缓存。

## 2. 决策

1. **彻底清退旧桶 `data`，单一权威桶 `wt-media`**：移除 `legacy_bucket` / `legacy_prefix` 回退逻辑及前端 `objectReadUrl.js` 硬编码；遗留 `data` 桶数据通过清理脚本统一清理，不保留双桶兼容兜底代码。
2. **图片与大视频动静分层，无双重兜底**：
   - **全部图片**（上传图、成片封面、发布封面、缩略图、素材封面缩略图）统一通过 `files_public_base_url` 公开直连读取，Key 含 12 位随机熵/哈希防枚举，写入对象头 `Cache-Control: public, max-age=259200`（3 天强缓存 + `ETag` 304 校验）；Canvas 裁剪/编辑经简单 CORS `GET` 直连 OSS（实测 Nginx 公开域已返回 `access-control-allow-origin: *`），彻底删除 `/image`、`/file-access/`、`/thumbnail` 图片代理路由。
   - **大视频**（源素材、合成成片、片头/广告、片尾切片）保持 Cloud 15 分钟预签名直连 OSS（MP4 `+faststart` 原生 Range 边下边播）；Nginx 网关屏蔽大视频前缀匿名读与单 IP 限速记录为后续按需运维 TODO。
3. **按需存图 + 自动退场红线**：
   - 第三方发现素材入库仅异步转存 320px WebP 缩略图（~15KB）供列表展示；成片封面与发布链路 100% 强制使用高清原图或成片首帧，严禁使用缩略图。
   - **不可触碰红线**：图片库、视频库及全部人工上传文件（`origin_type = "upload"`）、封面模板、片尾切片**永不自动过期**，仅人工删除且无引用时释放。
   - 系统自动拉取/生成的对象按配置自动退场（默认：未采用发现素材 15 天、未选中候选封面 7 天、已发布合成成片/滚动采用发现源视频 30 天、系统生成发布封面原图 30 天回收原图留主缩略图；候选封面改用高质量 JPEG q=92 且缩略图仅对列表主图按需生成）。
4. **双端本地硬盘 CAS 缓存（不占内存）**：
   - Local Agent 与 Cloud Compose Worker 均基于 `sha256` 建本地硬盘缓存池（`cache/blobs/<sha[:2]>/<sha>`），命中后以 `os.link()` 硬链接零拷贝复用（跨分区降级复制）；Agent 默认 10GB / 14 天 LRU 并接入桌面端本地清理面板，Cloud Worker 默认 20GB LRU。
