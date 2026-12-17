---
id: CHG-20261217-001
parent: none
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-desktop", "wt-media-agent", "wt-media-workspace"]
risk: M
---

# CHG-20261217-001：文件三层收口、合成策略视频资产引用、模板收口与跨仓冗余代码清场

## Change

- **交付结果**：
  1. **三层文件体系收口**：图片库、视频库删除无引用资产时按两阶段短事务围栏**同步物理删除**底层 `operations_files` 与 OSS 对象（OSS 删除必须在事务提交后执行，严禁持 DB 锁做网络 IO）；视频上传落库 `duration / width / height / format` 到 `metadata_json`；`POST /api/v1/video-library` 改为单步 multipart 原子上传入库并移除「登记已有视频」；文件管理页删除上传按钮与「历史文件」目录。
  2. **可扩展 Schema 资产引用闭环**：Schema 显式支持 `resource_type: "video" | "image"`（未声明 `resource_type` 的 `format: "uri"` 保留为普通 URL 输入框，互不误判）；当前部署模板收敛为 `ad_pip_ending` v2（删掉旧模板 `dynamic_pip_ending` v1 与 `ad_pip_ending` v1 及 `intro`/非原片画幅分支），参数升级为整型 `ad_video_file_id`（`resource_type: "video"`）；前端通过**视频库选择器**点选（零手填 ID、保留独立 `ID` 列且无 `#` 前缀），Worker 按 `ResourceRequest.FileID` 走私有 OSS + 本地 20GB CAS 缓存；全局文件删除保护接入 `compose_strategies` 引用检查。
  3. **跨仓垃圾代码清场与开发环境重置**：清退 `wt-media-cloud`、`wt-media-desktop`（`migration.rs`）、`wt-media-agent`（`0005_scoped_orm` 早期单用户 SQLite 转换与 `--legacy-*` 参数）历史冗余代码；全仓核验零硬编码 `"wt-media"` 桶名（为验收后无缝切换全新 `wt-media-test` 桶做准备）；按保留红线清理开发环境旧测试数据与不合规旧存储文件。
- **明确不改（红线）**：
  - **分支约束**：四仓当前均在 `feat/oss-storage-unification` 分支，**必须直接在各仓当前分支执行，严禁切新分支或新建 Worktree**。
  - **`wt-media-workspace/docs/` 已提前定稿，严禁执行端（Codex）修改 `docs/` 目录**；执行完成仅回填本文件 §4 验收记录。
  - **不改**「素材库 / 我的素材 / 合成任务 / 成片管理」页面列表列设计、Tab 结构及产品交互流程（如手工策略选材规则、空策略删除、任务名预填等）。
  - **不改**当前运行配置里的现桶名（`wt-media-test` 桶将在本次改造完成并经人工 Review 后由用户单独切入）。
- **关联基线（已同步至终态）**：
  - [运营工具 PRD](../../../docs/product/modules/prd-07-tools.md)（§9.1–9.5）
  - [素材生产 PRD](../../../docs/product/modules/prd-03-production.md)（§5.5.3 可扩展模板与参数）
  - [内容生产工程设计](../../../docs/engineering/specs/spec-03-production.md)（§3.3 Schema/互斥时序图、§6.3–6.4 Worker CAS 流程图与三层文件）
  - [OSS 存储与多级缓存工程设计](../../../docs/engineering/specs/infra-oss-storage.md)（§1 桶隔离、§2 同步物理删与 GC）
  - [后台页面布局规范](../../../docs/standards/frontend/page-layout.md)（§2.2 独立 `ID` 列且禁止 `#` 前缀、§3 容器选型）

## 2. 数据/接口字段与实现红线
- **表、元数据与 API 契约**：
  - **视频元数据（`operations_files.metadata_json`）**：复用 `media.ProbeFile` 结果写入 `{"origin_type":"upload","duration":<float64>,"width":<int>,"height":<int>,"format":"<ext>"}`。
  - **视频库 & 图片库 API**：
    - `POST /api/v1/video-library`：改为 multipart 单步原子上传 + 写入 `video_asset`（移除旧按 `file_id` 手工登记接口）；
    - `GET /api/v1/video-library`：支持可选 `team_id` 筛选（管理员跨团队配策略用）；
    - `DELETE /api/v1/video-library/:file_id` & `DELETE /api/v1/image-asset/:id`：单短事务内 `files.LockAvailable(tx, []int64{fileID})` → 全量引用检查（跳过当前库自身）→ 删除 `video_asset`/`image_asset` + 标记 `operations_files.deleted_at = NOW()` → 提交事务 → 事务外调用 `files.PurgeDeletedFile` 删 OSS 原对象与缩略图 → 硬删 `operations_files` 行；
    - `files/model/directory.go` 删除 `history` 目录；`files/model/file.go` 清理空 `BucketKey` 兼容。
  - **现行模板 `ad_pip_ending` v2 Schema（可扩展结构）**：
    - `ad_video_file_id`: `{"type":"integer","minimum":1,"resource_type":"video","title":"广告视频","description":"从视频库选择广告视频，以前景画中画播放；无音轨时该段静音。","editable":false}`；
    - 其余数值参数保持：`start_seconds`、`end_seconds`、`max_duration_seconds`、`ad_start_min_seconds`、`ad_start_max_seconds`、`ad_pip_width`、`transition_seconds`；
    - `executor.ResourceRequest` 新增 `FileID int64`；`execution_resources.go` 优先按 `request.FileID > 0` 调 `files.ReadSavedReference(ctx, request.FileID)` 走私有 OSS + 本地 CAS；
    - 策略写路径（创建/更新/复制/启用）提取全部 `resource_type == "video"` 的 `file_id`，校验存在、类型为 `video`、已入 `video_asset` 且符合权限，写策略事务内 `files.LockAvailable(tx, fileIDs)`；
    - 策略与任务读取投影新增只读 `video_assets` 映射（`file_id -> {id, name, filename, duration, width, height, size_bytes, resource_path}`），**禁止吐出短期签名 URL**；
    - `internal/bootstrap/routes.go` `ConfigureFileReferences()` 接入 `{"合成策略", productionservice.CheckStrategyFileReferences, false}`。
- **UI 参考样板**：
  - 策略表单与详情：`web/src/modules/compose/components/ComposeStrategySettings.vue`、`ComposeStrategySummary.vue`。
  - 新增 `web/src/modules/compose/components/ComposeVideoAssetPicker.vue`：表单态展示文件名 + 时长/分辨率 + 预览/更换/清空（**零手填 ID**）；弹窗态为 960px `ResourceOverlay` Dialog，顶部含搜索 +「上传新视频」快捷入库，表格列为 `ID（独立列、无 # 前缀）| 文件名 | 时长 | 分辨率 | 大小 | 上传时间 | 操作（预览/选择）`。
- **精确清理红线**：
  - **100% 绝对保留**：用户、团队、类目、社媒账号、BitBrowser 窗口绑定、代理配置、评论模板、内容挖掘策略、**视频库现有新视频（`video_asset`）**、**图片库（`image_asset`）**、**封面模板（`cover_template`）**、**片尾切片池（`file-ku/video-slices/` 与 `slice_library_sources`）**、唯一合成模板 `ad_pip_ending` v2。
  - **开发环境可清范围**（清理前先打印只读统计）：旧互动/作品/发布测试数据与 `generated/publication/`；旧成片/合成任务/批次/策略/传输任务/`materials`/`material_usages` 与 `media-ku/*`、`generated/output/` 及无主孤儿 `operations_files`（`source_contents` 解除 `material_id = NULL`，保留原始抓取行以免误删）；旧模板 `dynamic_pip_ending` v1 与 `ad_pip_ending` v1；本机 Agent 开发 SQLite 旧库。
  - **零硬编码桶名**：全仓检索并清除业务代码中硬编码的 `"wt-media"`，保证 100% 走配置切换至后续 `wt-media-test`。

## 3. 按序执行任务（Contract → Provider → Cleanup → Consumer → Cross-Repo → Verify）
- [ ] Task 1 (`wt-media-cloud` 契约)：更新 `contracts/cloud-api/v1/{files,image,content-production}.openapi.yaml` 与 `contracts/business-schemas/v1/content-production.yaml`（移除下线旧接口与手工登记视频接口，对齐视频元数据、原子上传/物理删除、模板 `resource_type` 与策略 `video_assets` 摘要）。
- [ ] Task 2 (`wt-media-cloud` Files & Image)：
  - 视频上传落库 `VideoMetadata`（`duration / width / height / format`）；
  - `POST /api/v1/video-library` 改为单步 multipart 原子上传入库，移除 `RegisterVideo` / `UnregisterVideo`；`GET /api/v1/video-library` 支持 `team_id`；
  - `DELETE /api/v1/video-library/:file_id` 与 `DELETE /api/v1/image-asset/:id` 改为短事务围栏（`LockAvailable` → 全量引用校验 → 删库 + 标 `deleted_at`）+ 事务外删 OSS 原文件/缩略图 + 硬删 DB 行；
  - 删除 `files/model/directory.go` 的 `history` 目录、清理 `bucket_key=''` 兼容，整文件删除 `files/repository/location.go`；
  - 验证：`go test ./internal/modules/files/... ./internal/modules/image/...`。
- [ ] Task 3 (`wt-media-cloud` Production 唯一模板 + 视频引用闭环)：
  - `executor/{registry,dynamic,dynamic_render,resources}.go`、`cmd/compose-template-publish/main.go`、`config*/compose/templates.toml*`：仅保留 `ad_pip_ending` v2，参数改 `ad_video_file_id`（`resource_type: "video"`），删除 `DynamicPIPEndingV1`、`AdPIPEndingV1`、`FileResourceToken`、`ValidateMediaURL` 及 `intro`/非原片画幅死分支；
  - `service/strategy.go` & `repository/strategy_mysql.go`：策略写路径校验视频库归属 + 事务锁 `LockAvailable`；策略/任务读路径附带 `video_assets` 摘要；
  - `service/execution_resources.go`：按 `ResourceRequest.FileID` 调 `files.ReadSavedReference` 走私有 OSS + 本地 CAS；
  - 新增 `repository/strategy_reference.go` + `service/reference.go` 的 `CheckStrategyFileReferences` 并注册到 `internal/bootstrap/routes.go` `ConfigureFileReferences()`；
  - 新增迁移 `migrations/20261217_145_compose_video_file_id_cleanup.sql` 清理旧模板并更新 `ad_pip_ending` v2 `schema_json`；
  - 验证：`go test ./internal/modules/production/... ./internal/bootstrap/... ./internal/architecture/...`。
- [ ] Task 4 (`wt-media-cloud` 垃圾代码清场 + 零硬编码桶名核查)：
  - 后端删除：`strategy_handler.go` 的 `ListComposeStrategyRuns`、`ListComposeStrategyRunTasks`、`ListComposeStrategyMaterialStates`、`parseMaterialStateIDs`；`task_handler.go` 的 `ListComposeUncertainReviews`；对应死 Service/Repo/Model（`compose_scheduler.go`、`task.go`、`uncertain_review.go`、`model/compose_material_state.go` 等）；死不分页 `ListComposeStrategies`；旧单组 `config_json` 与 `manual_batch.go` 旧 `items`/`LegacyOverride` 兼容；整目录/整文件删除 `cmd/resource-cutover/`、`cmd/storage-migrate/`、`repository/resource_cutover.go`、`repository/storage_migration.go`；
  - 前端删除：`web/src/modules/compose/materialStates.js`（及测试）、`taskOverrides.js` 无调用的 `prefillOverrides`/`buildOverridePayload`、`web/src/modules/tasks/` 空目录、7 处 `guide_video_url` 硬编码及 `BasicCutV1`/`insert_seconds`/`opening_pip` 残留；
  - 全仓 grep 核验业务代码零硬编码 `"wt-media"`；
  - 验证：`go test ./...`。
- [ ] Task 5 (`wt-media-cloud/web` 前端适配)：
  - `shared/api/files.js` & `modules/files/pages/FilesPage.vue`：视频库删「登记已有视频」、增「时长 / 分辨率」展示、「移出」改「删除（同步删原文件）」并透传 409 引用原因；文件管理删上传按钮与「历史文件」目录、删 `legacyType` 兜底；
  - 新增 `ComposeVideoAssetPicker.vue` 并改造 `schemaFields.js`、`strategySettings.js`、`ComposeStrategySettings.vue`、`ComposeStrategySummary.vue`、`ComposeTaskSettings.vue`、`ComposeTaskDetailContent.vue`、`ComposeOutputDetail.vue` 按 `resource_type` 渲染（普通 `format === 'uri'` 保持 URL 文本框，补单测验证）；
  - 验证：`cd web && npm test && npm run build`。
- [ ] Task 6 (`wt-media-desktop` & `wt-media-agent` 同步与清理)：
  - `wt-media-desktop`：删除 `src-tauri/src/migration.rs`、`main.rs` 中 Windows 旧目录迁移调用及 `system_paths.rs` `legacy_windows_desktop_data_dir()`（含单测）；同步重建 Desktop 前端产物并核对 `contracts.lock.json`；验证：`cargo test`（或 `scripts/test.sh`）；
  - `wt-media-agent`：清理 `storage/migration.py` 的 `--legacy-*` 参数与 `storage/dialect.py` 的 `0005_scoped_orm` 历史单用户转换函数 `_upgrade()`（保留正常建表框架主体）；验证：`pytest`。
- [ ] Task 7 (`wt-media-cloud` 开发环境迁移、脏数据清理与全链路冒烟)：
  - 运行迁移与 `cmd/compose-template-publish`；先打印只读统计清单再按 §2 保留红线清理旧测试数据与不合规 OSS 脏文件（确保视频库新视频与 `file-ku/video-slices/` 完好）；
  - 实测冒烟：视频库上传（带时长/分辨率）→ 策略选视频保存 → 删除被 409 拦截 → 合成走 `file_id` + CAS 出片 → 换视频后删除旧视频同步清 OSS；
  - 回填本工单 §4 验收记录并停止，等待人工 Review 后再切入 `wt-media-test`。

## Done When

- `wt-media-cloud`：`go test ./...`、`cd web && npm test && npm run build` 全部绿灯，业务代码零硬编码 `"wt-media"` 桶名；
- `wt-media-desktop`：`cargo test` / `scripts/test.sh` 通过，前端产物与 `contracts.lock.json` 同步，`migration.rs` 已清理；
- `wt-media-agent`：`pytest` 通过，`0005_scoped_orm` 历史单用户分支与 `--legacy-*` 参数已清理；
- 全链路实测闭环：视频库上传（带时长/分辨率）→ 策略点选视频保存（零手填 ID）→ 删除被 409 拦截 → Worker 按 `FileID` 走私有 OSS + CAS 出片 → 换视频后删除旧视频同步清 OSS；
- `wt-media-workspace/docs/` 未被执行端修改，本工单 §4 验收记录已回填。

## 4. 执行期补充与验收记录（由执行端回填）
- **执行期补充约束**：`wt-media-workspace/docs/` 已提前更新定稿，执行端禁止修改 `docs/`。
- **2026-12-17 验收结论**：实现、开发环境清理与全链路冒烟完成。Agent 全量 pytest 仍有 10 项既有失败，Done When 尚未全部满足。停在人工 Review，未切桶。
- **执行边界**：四仓均在 `feat/oss-storage-unification`，未切分支、未建 Worktree、未提交，未改 Workspace `docs/` 或运行桶配置。四仓 `git diff --check` 通过，Cloud、Agent、Desktop 业务源码检索 `"wt-media"` 桶名字面量为 0。
- **契约与实现**：四份 Cloud 契约更新至 `2026.12.17.1`，Desktop `cloud_api` 锁定同版。视频上传与入库共用就绪事务，图片、视频删除先锁定文件、查引用、标记删除，提交后同步清理 OSS 及底层记录。策略按 Schema 跨组提取、去重并校验同团队视频，管理员可在视频库上传时指定团队。切换策略团队会清空已选视频。
- **保留项**：分页 `/runs` 与素材选择器的 `strategy_history` 仍有调用，保留现行查询和读模型，移除旧独立接口。策略写入只接受 `output_settings`，因数据库非空列与现有读取契约，`config_json` 仍保存首组镜像。Agent 新库直接创建分用户表，遇到旧单用户表拒绝自动转换。
- **Cloud 与 Web**：`go test ./...`、`npm test`（185 个文件、1391 项）、`npm run build` 均退出 0。仓内无独立 `internal/architecture` 包。另在开发实库运行 `TestLiveFileLocationsAndVideoLibrary`、`TestLiveImageDeleteProtectsReferenceAndRevision`、`TestLiveImageRegistrationAndFileDeletionCannotBothSucceed`，三项通过，覆盖跨团队及未登记引用拒绝、图片修订与并发删除保护。
- **Desktop**：`bash scripts/build-desktop-frontend.sh` 与 `cargo test` 均退出 0，前端产物及摘要已重建，Rust 560 项通过、6 项忽略。
- **Agent**：全量 `pytest -q` 退出 1，1273 项通过、10 项失败，均在 `tests/browser/test_bilibili_publisher_browser.py`。内存恢复本工单修改前的存储与启动逻辑后，单独重跑相同 10 项全部复现，未改 B 站发布逻辑。`pytest -q tests --ignore=tests/browser` 通过 1153 项，`unittest discover -s tests` 通过 1151 项，均退出 0。
- **实测闭环**：迁移与模板发布完成，仅保留 `ad_pip_ending` v2（ID 15）。原视频 285 经 SHA-256 核对和探测，补齐 34.8 秒、3840×2160、MP4 元数据。浏览器选择器上传 286（2.5 秒、320×180），搜索点选保存策略 1016 并读回 `video_assets`，删除返回 409 并提示合成策略引用。手工任务 899 使用素材 236，Worker 按 FileID 读取私有 OSS，核对执行清单与本地 CAS 文件 SHA-256，产出成片 199（980×1920、48.8 秒、35,738,150 字节）。换回视频 285 后删除 286 返回 200，确认 OSS 和数据库均已清除。
- **开发环境清理**：先打印只读统计、备份并停服，再按清单清理旧测试数据及上述烟测数据。304 条 `source_contents` 全保留且 `material_id` 均为空，策略和任务归零。底层文件 221 → 10，保留 ID 57、63、100、101、108、112、122、130、135、285。清单内 OSS 对象 855 → 22，删除 833 个，保留对象逐一比对 ETag 和大小一致，含 3 个片尾切片及位于 `generated/output/` 的图片库文件 57 对应对象。保留表摘要一致，视频 1、图片 6、封面模板 4、切片来源表原有 0 行。
- **备份与恢复**：`~/.local/state/wt-media/CHG-20261217-001/` 保存 SQL、旧 Agent SQLite、对象清单和保留表摘要，清单不含已删 OSS 文件内容。旧本机任务、草稿、会话均为 0，SQLite 已从零建库。`local_env.py up` 退出 0，Cloud、Agent、Web、Desktop 开发服务健康，两个 Worker 和调度器存活，BitBrowser 探测及登录通过。浏览器复查视频 285 元数据、管理员上传团队选择、文件管理无上传操作和历史目录、策略空列表通过。

### 2026-12-17 08:25–08:34（上海时间）测试桶全链路复验

**结论为部分通过。** 本轮开始时开发环境已指向 `wt-media-test`。图片公开直链和缩略图渲染未通过，指定的 `/videos` 路径为空白。使用菜单实际路径 `/video-library` 完成视频与合成闭环。未改代码、配置或分支，未操作旧桶。

通过 Computer Use 操作 `127.0.0.1:5173`，另用同机 `localhost:5173` 隔离管理员登录，Cloud 接口直连 `127.0.0.1:8188`。管理员上传、手工任务提交、图片及视频删除用实际 API，策略创建、点选、详情、换绑与播放用浏览器。证据在本机 `~/.local/state/wt-media/CHG-20261217-001/test-0825/`，含 33 份 JSON，`01-04-ui-observations.json` 为浏览器观察记录。

1. **页面复查通过。** `/files` 仅有 285，左侧无历史文件，“上传文件”为目录，无上传操作。1280×800 下右侧横向滚动条紧贴分页栏，未见悬空灰线。`/cover-template` 和 `/image-library` 均为空，分别仅一个“新建模板”和“上传图片”按钮。见 `00-db.json`、`01-files.json`。
2. **图片入库、来源与删除通过，公开访问失败。** 浏览器上传 1280×720 PNG，图片 8 对应文件 288，来源“用户上传”。原图与 WebP 的测试桶鉴权 HEAD 均为 200，但对 `https://wt-media-test.bucket.oss.longyanyue.cn/` 下相同键两次公开 GET 均为 404，页面显示占位图。成片首帧 290 及其 WebP 也复现公开 404。图片库 DELETE 返回 200，两表对应行均为 0，鉴权 HEAD 均变为 404。见 `02-before.json`、`02-img-http.json`、`02-recheck.json`、`02-delete.json`、`02-after.json`、`05-public-control.json`。
3. **视频库功能通过，路径有差异。** 实际页面无“登记已有视频”。285 黑伤刀皮引导显示 34.8 秒、3840×2160，播放从 4.76 秒推进到 18.64 秒。管理员上传框预选默认运营组，multipart 指定 `team_id=1` 返回 201 并即时包含 `team_name=默认运营组`。视频 289 在管理员列表显示 3.2 秒、480×270，键为 `file-ku/files/upload/video/289_37908bd40b22.mp4`。见 `03-admin-upload.json`、`03-video.json`。
4. **策略、删除保护与成片通过。** 唯一模板为 `ad_pip_ending` v2（15）。选择器 ID 独立列显示 289、285，无 `#`。点选 289 保存策略 1029，刷新详情回显文件名、时长及分辨率，摘要仅含站内资源路径。DELETE 返回 409（17006，`tr761db90e7ca5f029`），提示文件正在被「合成策略」使用，两表各保留 1 行，OSS HEAD 200。
   - 初始素材库为空，以抓取记录 1410 配合 25 秒合成测试源建立临时素材 355、使用记录 216，未改抓取行。手工批次 108、任务 900 成功，配置 `ad_video_file_id=289`。执行清单中广告和 `file-ku/video-slices/clip_7657390032668762218_1.mp4` 都位于测试桶。广告 CAS 从不存在到写入 185305 字节，SHA-256 `6ae4a7e48d0fe3e0b79e678017b0ace44276134516a9d7a7be788da73f9d09e3` 与上传一致。
   - 成片 200 为 360×640、33.6 秒、4125908 字节。点击成片详情文件名打开测试桶视频，播放从 4.98 秒推进到 24.15 秒，跨过广告段。浏览器换绑 285 后回读确认，删除 289 返回 200（`trf63105fd74b25b8f`），两表对应记录归零，OSS HEAD 404。见 `04-projection.json`、`04-blocked.json`、`04-preserved.json`、`04-worker.json`、`04-manifest.json`、`04-cas.json`、`04-switched.json`、`04-video-after.json`。
5. **清场通过。** 按本次 ID 逐项核对后以 DB 事务清理任务及其关联数据、成片、策略和素材，事务外清除测试对象及首帧，移除本次新增的两个 CAS 文件和本机测试源。7 个临时对象鉴权 HEAD 全为 404。全桶仅 285、两个切片 MP4 与 `index.json`，键、ETag、大小与初始清单完全一致。`operations_files` 和 `video_asset` 各仅 285，图片、封面模板、素材、策略、批次、任务、成片均为 0。`source_contents` 304 行，`material_id` 全为 NULL。见 `00-test-bucket.json`、`05-scope.json`、`05-transaction.json`、`05-final-*.json`。
6. **08:48 公开直链复测通过。** `wt-media-test` 开通公开读权限后复测 `PUT -> 公开 GET https://wt-media-test.bucket.oss.longyanyue.cn/... -> DELETE`：`image/png` 公开直链返回 `HTTP 200`（`Cache-Control: public, max-age=259200`，字节一致），探针已清除，全桶保持精确 4 个受保护对象；响应头与 `wt-media` 一致。至此测试桶全链路验收全部通过。
