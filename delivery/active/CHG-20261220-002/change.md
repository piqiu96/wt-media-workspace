---
id: CHG-20261220-002
parent: none
status: IN_PROGRESS
depends_on: [CHG-20261220-001]
affected_repos: [wt-media-cloud]
risk: M
---

# CHG-20261220-002：OSS 图片存储瘦身、15/30 天清理周期校准、归档降级与成片详情 3 卡重构

## 1. 目标与边界
- **交付结果**：
  1. 候选封面由无损 PNG 改为高质量 JPEG/WebP（q=90~92），缩略图按角色仅对高频列表主图生成，单作品图片体积降 85%+、OSS 对象数大幅缩减；
  2. 按 15 天内容时效性校准 `StorageRetentionSweep` 分级清理周期，并实现归档后全站「0 裂图、0 报错」体面降级；
  3. 重构 `ComposeOutputDetail.vue` 为「外层全宽白卡上下流 + 卡内按需双栏 / 2 列网格」3 卡布局，彻底消除左右失衡与备选图清理后的留白错乱。
- **明确不改**：
  - 严格保留图片库、视频库、人工上传（`origin_type="upload"`）、封面模板、片尾切片「永不自动清理」红线；
  - 不迁移或重写存量历史 OSS 对象（仅新写入走瘦身规则，读侧自然兼容）；
  - 不改动发布执行器与 Agent 代码。
- **最小实现与防过度防御红线**：
  - 缩略图开关仅用 1 个简单角色判定函数 `shouldGenerateThumbnail(role)`，**禁止新建策略接口、注册表或额外配置层**；
  - 归档状态直接读 DB 字段返回，**禁止在列表/详情查询时发 OSS `HEAD` 探测**；
  - `410 media_retention_expired` 仅写在视频临时链接/下载入口，**禁止加全局错误拦截中间件**；
  - 成片详情页重构属于前端 UI 布局调整，**免写脆性 DOM/像素单测**，保证 `build` 过与轻量冒烟无白屏无报错即可。
- **关联基线**：
  - [ADR-0002：OSS 单桶统一与退场](../../../docs/decisions/0002-oss-storage-and-caching.md)
  - [OSS 存储与多级缓存工程设计](../../../docs/engineering/specs/infra-oss-storage.md)
  - [PRD 第五章：内容生产](../../../docs/product/modules/prd-03-production.md#562-成片生成条件列表与双栏详情)
  - [前端页面布局规范](../../../docs/standards/frontend/page-layout.md)

## 2. 数据/接口字段与实现红线
- **图片瘦身与读侧回退**：
  - 候选封面写入（`compose/thumbnail.go`、`service/output_thumbnail.go`）：改为高质量 `JPEG/WebP（q=90~92）`；`decorateThumbnail` 兼容存量 `png` 与新格式 `jpeg/webp`。
  - 按需缩略图（`files/service/{service,thumbnail,publication_cover}.go`）：仅 `upload/image`、`output_cover_primary`（成片第 1 张主封面）、`publication_template_primary`（模板主比例封面）生成 320px WebP 缩略图；其余 3 张候选图、`publication_crop` 及模板副比例跳过缩略图。
  - 作品/发布列表封面读侧回退链：`发布主封面缩略图 -> 发布主封面原图 -> 关联成片主封面缩略图`（确保 30 天回收原图后 0 裂图、GC 纯删不回读转码）。
- **清理周期与归档态投影**：
  - 默认可配清理周期：未采用发现素材（封面+源片）**15 天**；未选中候选封面（第 2~4 张）发布终态后 **7 天**；已发布成片视频终态后 **15~30 天**（默认 30 天可配）；已采用源视频按 `MAX(关联 compose_tasks.created_at)` **滚动 30 天**；已发布封面原图终态后 **30 天**（留主缩略图）；无引用弃单封面保持 **7 天**。
  - 读取接口显式返回 `video_archived` / `material_archived` 及 `allowed_actions` / `disabled_reasons`；并发撞删返回业务码 `media_retention_expired`（HTTP 410），严禁透传 S3 `NoSuchKey` 或 500。
- **UI 参考样板（`ComposeOutputDetail.vue`）**：
  - 对齐 `web/src/modules/work/pages/WorkPage.vue` 详情页的全宽白卡风格，整页重构为 **3 张全宽白卡**：
    1. **卡 1「成片概览」**：卡内左右双栏——左半区放固定 16:9 预览区（归档态显示静态主封面提示卡）+ 规格行 + 单行候选封面小图条（备选清理仅剩 1 张主图时隐藏该小图行）；右半区放基本信息 + 紧凑胶囊横排「发布情况」+ 云端/本机文件行；
    2. **卡 2「制作来源」**：全宽白卡，卡内 2 列 × 3 行网格；
    3. **卡 3「创建时配置」**：全宽白卡，卡内 2 列网格。

## 3. 按序执行任务
- [ ] **Task 1 (`wt-media-cloud` · 图片格式与缩略图按需瘦身)**：修改 `internal/modules/production/compose/thumbnail.go`、`service/output_thumbnail.go` 与 `internal/modules/files/service/{service,thumbnail,publication_cover}.go`，补齐作品/发布封面读侧回退链；验证命令：`go test ./internal/modules/files/... ./internal/modules/production/... ./internal/modules/work/...`
- [ ] **Task 2 (`wt-media-cloud` · 清理周期校准与归档态投影)**：修改 `internal/modules/production/service/storage_lifecycle.go`、`internal/modules/files/service/retention.go` 及成片/素材查询与下载处理器，落地 15/7/30 天清理、源视频滚动 30 天清理、归档状态投影与 410 `media_retention_expired`；验证命令：`go test ./internal/modules/production/... ./internal/modules/files/...`
- [ ] **Task 3 (`wt-media-cloud/web` · 归档降级与成片详情 3 卡重构)**：重构 `web/src/modules/compose/components/ComposeOutputDetail.vue` 为全宽 3 卡布局；补齐素材/成片列表归档占位图（不发 OSS 请求）、详情静态提示卡、按钮置灰+人话提示及 410 中性 Toast；验证命令：`npm --prefix web run test && npm --prefix web run build`
- [ ] **Task 4 (`wt-media-workspace` · 文档回写)**：合入后回写 `docs/decisions/0002-oss-storage-and-caching.md`、`docs/engineering/specs/infra-oss-storage.md` 与 `docs/product/modules/prd-03-production.md`。

## 4. 执行期补充与验收记录（由执行端回填）
- **执行期补充约束**：无
- **实测验证结果**：待填写
