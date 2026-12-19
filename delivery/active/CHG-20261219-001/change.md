---
id: CHG-20261219-001
parent: none
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
verify_scenarios: ["fast", "repo"]
---

# CHG-20261219-001：发布封面参数化裁切（提交期后端物化）、批次上限收敛至 50 与 Web 端 `localStorage` 续编草稿

## Change

### 1. 目标与边界

- **交付结果**：
  1. 发布管理「直接用图（成片候选图 + 图片库选图）」彻底改为**编辑期纯参数（0 上传）+ 保存任务/批次时由后端 4 并发内网裁切落 OSS**，原比例已匹配且未微调时直用原 `file_id`；彻底删除 `POST /api/v1/files/publication-cover-crop` 及前端 Canvas 编码上传链路。
  2. 发布批次单批默认上限收紧至 **50 条**（`max_candidates = 50`）。
  3. 模板合成保持 T2（点击「生成封面」即由后端按底图 `{ x, y }` 裁切叠字落 OSS + 同槽位覆盖删旧图），切回默认图时清空 `*_render`。
  4. Web 端本机新建续编草稿改用 **`localStorage`** 存纯 JSON（含裁切坐标，不存图片缓存），Desktop 保持 SQLite。
  5. 补充无业务引用的 `publication_crop` / `publication_template` **7 天短周期物理清理**。
- **明确不改**：
  - 不改动 `wt-media-agent` 与 `wt-media-desktop` 原生层（下游继续只消费正式 `*_file_id`）；
  - 不改动模板合成的「点生成即落盘（`SavePublicationArtwork` + `ReplacedCoverSweep`）」主机制；
  - 不改动 `wt-media-workspace/docs/`（产品与工程基线文档已提前定稿；执行完毕仅回填本单 `## Verification`）。
- **关联基线**：
  - [prd-04-publishing.md](../../../docs/product/modules/prd-04-publishing.md#653-为内容选择或制作封面)（§6.5.3 封面策略、§6.7.1 续编草稿）
  - [spec-04-publishing.md](../../../docs/engineering/specs/spec-04-publishing.md)（§3.3 服务端封面裁切物化、模板渲染与体积压缩边界）
  - [infra-oss-storage.md](../../../docs/engineering/specs/infra-oss-storage.md)（§2 自动退场与 7 天无引用清理）

---

### 2. 数据/接口字段与执行红线

### 2.1 分支与工作树纪律
- `wt-media-workspace` 与 `wt-media-cloud` 当前均位于 **`feat/compose-aspect-and-covers`** 分支。**直接在当前分支开发与提交，禁止切分支、禁止新建 worktree，严禁合并至 `main`**。

### 2.2 零历史兼容 & 反过度防御红线（必读）
- **系统尚未上线，严禁任何历史兼容补丁**：不保留旧接口、不写双轨降级、不为旧字段留兼容分支；若本地开发库或测试桶 `wt-media-test` 存在阻碍整改的旧测试数据，直接清理测试数据。
- **反过度设计红线**：
  - **严禁**新增数据库表、引入 IndexedDB、做双端本地图片缓存、或把批次裁图改造成异步队列/进度轮询；
  - **严禁**在 MySQL 事务内执行 OSS 读写或图像解码/裁切；
  - **严禁**为物化中途失败编写脆弱的同步回滚删 OSS 逻辑（交给 7 天无引用短周期 GC 兜底）；
  - **严禁**发明多余的裁切坐标结构：直接复用与模板渲染 `render.BackgroundCrop`（`internal/modules/image/render/render.go`）及前端 `coverCrop.js` 一致的 `{ x, y }`（`0..1`，居中为 `0.5, 0.5`）位置模型。

### 2.3 新增/修改接口与数据结构
- **统一裁切参数**（`internal/modules/publish/model/task.go`）：
  ```go
  type CoverCrop struct {
      SourceFileID int64   `json:"source_file_id,string"`
      X            float64 `json:"x"` // [0, 1]，0.5 = 水平居中
      Y            float64 `json:"y"` // [0, 1]，0.5 = 垂直居中
  }
  ```
- **`model.Content` 扩展字段**（与现有 `*_file_id` / `*_render` 并列）：
  - `cover_crop *CoverCrop`（主封面：百度 `16:9` / B 站 `4:3`）
  - `portrait_cover_crop *CoverCrop`（百度 `3:4`）
  - `space_cover_crop *CoverCrop`（B 站 `16:9`）
- **强约束**：
  1. 同一槽位 `*_crop` 与 `*_render` **严格互斥**；
  2. 提交传 `*_crop` 时允许 `*_file_id` 为空或保留上次物化 ID，后端物化后回填正式 `*_file_id` **并保留 `*_crop`**（供二次编辑基于原图无损微调）；
  3. 仅传 `*_file_id`（`*_crop == nil && *_render == nil`）表示直用合规格原图；
  4. 彻底删除 `POST /api/v1/files/publication-cover-crop`。

---

### 3. 按序执行任务（Contract → Provider → Consumer）

- [x] **Task 1（`wt-media-cloud` 契约更新）**：
  - 更新 `contracts/cloud-api/v1/` 对应 OpenAPI 契约（含 `publication` 与 `files`）：为发布内容新增 `CoverCrop` 与 `cover_crop / portrait_cover_crop / space_cover_crop`，彻底移除 `POST /api/v1/files/publication-cover-crop`；如有契约生成产物同步更新。

- [x] **Task 2（`wt-media-cloud` 配置上限、裁切物化内核与清理）**：
  - `internal/config/config.go`：`PublicationBatchConfig.WithDefaults()` 将 `MaxCandidates` 默认值从 `1000` 改为 `50`（并同步核查 `config/` 与 `config_online/` 配置模板）；
  - `internal/modules/files/handler.go` & `internal/modules/files/service/publication_cover.go`：彻底删除 `POST /api/v1/files/publication-cover-crop` 路由、Handler 与 `SavePublicationCrop` 方法（**明确保留 `SavePublicationArtwork` 与 `ReplacedCoverSweep` 给模板合成使用**）；
  - `internal/modules/files/service/` 新增 `MaterializePublicationCrop(ctx, actor, sourceFile, slot, crop)` 与按源图分组的批量物化能力：
    - **原比例直通复用**：当源图本身已满足目标槽位精确比例、最小像素、B 站 PNG/JPEG 格式、$\le 5\text{ MiB}$ 且无需裁切时，直接返回原 `sourceFile`（0 裁切、0 OSS 写入）；
    - **同源图单次读取**：同批次/同条横竖双槽位共用同一源图时，仅从 OSS 读取与解码 1 次；
    - **有界并发与画质**：使用 `errgroup` + `SetLimit(4)`；按目标比例向下对齐最大整数单位，校验 $\ge (\text{MinWidth}, \text{MinHeight})$；长边 $> 1920\text{px}$ 时 CatmullRom 高质量等比缩放；JPEG 质量阶梯 `92 → 88 → 82 → 75` 渐进压缩至 $\le 5\text{ MiB}$；通过 `PutImmutable` 写入 `file-ku/files/generated/publication/<file_id>_<sha256>.jpeg`（`origin_type = "publication_crop"`，`source = "crop"`）；
  - `internal/modules/files/service/retention.go`（及相关扫尾任务）：补充无任何业务引用的 `publication_crop` 与 `publication_template` 超过 **7 天**自动物理清理（删 OSS 对象与 DB 记录）；
  - 验证：`go test ./internal/config/... ./internal/modules/files/...`

- [x] **Task 3（`wt-media-cloud` 发布任务 & 批次提交接入）**：
  - `internal/modules/publish/model/task.go`、`service/cover.go`、`service/service.go`、`service/batch.go`：
    - 校验同一槽位 `*_crop` 与 `*_render` 互斥；
    - `ValidateBatch`（仅校验，**0 写 OSS**）：校验 `source_file_id` 权限/可用性、`{x, y}` 合法性及按源图元数据宽高算出的裁切后像素是否满足平台下限；
    - `Create` / `Edit` / `CreateBatch` / `EditBatch`：
      - `RequestHash` 在物化回填前基于客户端原始入参计算（保持幂等）；
      - 编辑场景下，若槽位 `*_crop` 与已保存版本完全一致且旧 `*_file_id` 仍有效，**直接复用旧图（跳过重裁）**；
      - 严格遵循「事务外前置纯校验 → 事务外 4 并发内网物化 → 回填正式 `*_file_id` → MySQL 短事务落库与软/硬占用」三步；
  - 验证：`go test ./internal/modules/publish/... ./internal/modules/image/...`

- [x] **Task 4（`wt-media-cloud/web` 前端封面编辑与 Web `localStorage` 草稿）**：
  - 删除 `web/src/shared/api/files.js` 中的 `savePublicationCrop` 及其旧单测；
  - 删除 `web/src/modules/publication/coverCrop.js` 中的 `encodeCoverCrop`，仅保留纯坐标/预览计算函数（与后端 `{ x, y }` 规则一致）；
  - 更新发布任务/批次封面编辑与批量配封面组件：
    - 选成片 / 选图片库图 / 批量配封面：比例已匹配且未微调直接填 `*_file_id`，另一比例默认生成 `{ source_file_id, x: 0.5, y: 0.5 }` 实时预览（**0 网络上传**）；
    - 微调裁切弹窗确定后仅更新本地 `{ x, y }`（0ms 关窗），二次打开基于原图无损继续微调；
    - 从模板合成切回直接用图时清空对应槽位的 `*_render`；
    - `platformContent.js` 同步透传 `cover_crop / portrait_cover_crop / space_cover_crop`；
  - 更新 `web/src/shared/api/publicationDraft.js`：Web 端改用 `localStorage` 按 `wt_pub_draft:${user}:${draftType}` 存取纯 JSON（含 `revision / saved_at / schema_version / payload`），`resetPublicationDraftSession` 清理当前用户草稿，遇隐私模式或 `QuotaExceededError` 自动降级回内存 `Map`；
  - 验证：`npm --prefix web test && npm --prefix web run build`

- [x] **Task 5（全量验证、残留核查与收口）**：
  - 全仓检索确认零 `publication-cover-crop`、`savePublicationCrop`、`encodeCoverCrop` 残留；
  - 运行全量后端与前端测试：`go test ./...`、`npm --prefix web test`、`npm --prefix web run build`；
  - 如本地开发库或 `wt-media-test` 存在旧测试数据阻碍验证，直接清理并在验收记录中注明；
  - 全部绿灯后在本分支提交改动，回填本单 `## Verification` 并保留待人工 Review（严禁合并 `main`）。

---

## Done When

- [x] `wt-media-cloud/contracts/cloud-api/v1/` 已新增 `CoverCrop` 并移除 `/files/publication-cover-crop`。
- [x] 批次默认上限 `max_candidates` 已收紧为 `50`。
- [x] 直接用图（成片候选 + 图片库）编辑期 0 上传，保存任务/批次时后端 4 并发内网物化（未变跳过、原比例直通复用、同源图单次读取），`ValidateBatch` 0 写 OSS。
- [x] 模板合成保留 T2（点生成即落盘 + 同槽位覆盖删旧图），切回默认图时清空 `*_render`，无引用 `publication_crop` / `publication_template` 具备 7 天短周期物理清理。
- [x] Web 端续编草稿改用 `localStorage` 存纯 JSON（含异常降级 `Map`），无 IndexedDB 或本地图片缓存。
- [x] 全仓零 `publication-cover-crop` / `savePublicationCrop` / `encodeCoverCrop` 残留；`go test ./...`、`npm --prefix web test`、`npm --prefix web run build` 全部通过。

## Verification

- **执行期补充约束**：无
- **实测验证结果**（2026-12-20，Cloud `b6b36762`，除无匹配检索外，以下命令最终退出码均为 `0`）
  - `go test ./internal/config/... ./internal/modules/files/... ./internal/modules/publish/... ./internal/modules/image/...` 覆盖裁切参数、比例直通、同源读取、缩放、幂等、编辑复用、批次只校验不写入和引用保护。
  - `go test ./...` 全仓通过。`go vet ./internal/modules/files/... ./internal/modules/publish/...` 通过。
  - `WT_MEDIA_CLOUD_HOME="$PWD" WT_MEDIA_TEST_LIVE_DB=1 go test -count=1 ./internal/modules/files/service ./internal/modules/image/repository -run '^TestLivePublication' -v` 使用临时 MySQL 库与内存对象存储，3 项通过。验证模板替换与引用、历史缩略图保留，以及新裁切图跳过、超过 7 天无引用时清除原图、缩略图和数据库记录。
  - `npm --prefix web test` 通过 188 个文件共 1380 项测试。`npm --prefix web run build` 成功，Vite 提示主包超过 500 kB。
  - 在 `web/` 使用隔离 Vite、Chrome 和模拟 API 运行 `node src/modules/publication/publicationCover.browser.mjs`、`node scripts/test-publication-batch-browser.mjs`、`node scripts/test-publication-visual-browser.mjs`。覆盖双平台选图、二次微调、模板生成、批次保存回显、任务刷新续编及窄屏操作。任务页 191 项检查、42 次审计，页面错误与非预期写入均为 0。
  - Cloud `git diff --cached --check` 通过。另在 Cloud 执行 `rg 'publication-cover-crop|savePublicationCrop|encodeCoverCrop|SavePublicationCrop'`，无匹配（此检索退出码为 `1`）。
- **验证边界**：未连接真实 OSS、Agent 或外部发布平台，未清理既有开发库或测试桶数据。待独立审查，未合并。
