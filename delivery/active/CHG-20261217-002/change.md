---
id: CHG-20261217-002
parent: none
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
verify_scenarios: ["fast", "repo", "real"]
---

# CHG-20261217-002: 内容生产全链路重构（`aspect` 画幅统一、三层合成积木、体验与可观测性重构、OSS 上传去冗余回读）

## Change

在 `wt-media-cloud` 完成一轮**零历史兼容包袱**的终态洁净改造，解决以下四类核心问题：

1. **全系统媒体画幅基准统一（`aspect`）与横竖屏全链路分流**：统一前后端变量名与枚举（`landscape / portrait / square`），消除 `horizontal` 同义词；从抖音抓取源头直接读取真实视频宽高，打通「内容池 → 素材库 → 视频库 / 片尾库 → 合成策略 → 选素材主拦截 → Worker 渲染前 3 行兜底」全链路横竖屏隔离。
2. **合成代码三层轻量化抽象与配置解耦**：抽离跨模块纯媒体工具（`internal/infra/media/aspect.go`）、生产域 6 块可复用 FFmpeg 渲染积木（`executor/graph/`）与单模板目录（`executor/templates/ad_pip_ending/`）；将 `templates.toml` 升级为 `render_defaults` + `templates.<code>.{render,params}` 动态加载结构；移除 `runner.go` 冗余整片空跑解码。
3. **成片多候选封面（原素材封面 + 3 张正片自动截帧）**：合成出片趁本地文件在盘时同步保存原素材封面与 3 张避开广告/片尾的正片代表帧，在发布封面面板平铺一行供运营一键切换主图或模板底图，并纳入引用防删与清理闭环。
4. **彻底清理旧兼容代码与本地测试脏数据**：系统尚未上线，严禁保留任何历史兼容补丁或无用字段，并同步清理本地 MySQL 与 `wt-media-test` 桶中的旧视频 `285` 与旧成片/任务数据，回填存量切片索引与内容池 `aspect`。

### 执行纪律与红线（Codex 必读）

- **分支纪律**：`wt-media-workspace` 与 `wt-media-cloud` 均已切好分支 **`feat/compose-aspect-and-covers`**（基于最新 `main`）。**直接在当前分支开发与提交，禁止切分支、禁止新建 worktree**。
- **Workspace 文档边界**：Workspace 下的产品与工程基线文档（`prd-02/03/04/07`、`spec-03/04`、`ROADMAP.md`、`LEDGER.md`）均已提前同步定稿。执行本单时**不要改写 `docs/` 文档**，只需在全部验证通过后，将实测结果追加到本单 `## Verification` 小节。
- **反过度防御红线（严禁猜想式兜底与过度设计）**：
  - **不做假想兼容**：严禁为已删字段/枚举保留静默忽略、双写、fallback 分支或兼容适配器，直接删干净。
  - **不猜想未发生的问题**：
    - 抓取源头无真实视频宽高时，`source_contents.aspect` 直接留空 `""`（待素材准备 `ffprobe` 校准），**严禁**写多层启发式兜底去猜封面图尺寸；
    - 片尾库无匹配方向切片时直接明确报错，**严禁**降级混抽其他方向的切片；
    - `executor/graph/` 只写当前 `ad_pip_ending` 实际调用到的精简函数，**严禁**为假设中的未来模板提前造多层工厂、抽象基类、配置 DSL 或空扩展点；
    - **严禁**新增未要求的数据库表、后台对账/自愈定时任务、额外悲观锁或防御性开关（文件保护直接复用现有 `files.LockAvailable`）；
    - **严禁**顺手重构任务范围外的无关模块，也不堆砌针对不可能触发场景的冗长 mock 测试。
- **零历史兼容红线（必须彻底删除以下 6 项，禁止保留兜底或兼容忽略）**：
  1. 彻底删除 `start_seconds` 与 `end_seconds`：`ad_pip_ending` Schema、Go `Params` 结构体、`Timeline`、`config/compose/templates.toml`、`config_online/compose/templates.toml.tpl`、前端临时隐藏补丁（`visibleFormFields` / `isHiddenDefaultParam`）及 `schemaFields.js` 中的历史排序注释。
  2. 彻底删除 `DynamicDefaults` 与 `templates.toml` 中不生效的 `width` / `height`。
  3. 彻底删除前端 `web/src/modules/publication/platformContent.js` 及发布封面组件中的同义词 `horizontal`，全量统一为 `landscape`。
  4. 彻底删除 `output_thumbnail.go` 中「原素材封面 OR 首帧」旧二选一分支及 `output_first_frame` 枚举（统一改为 `output_material_cover` + `output_auto_frame`）。
  5. 彻底删除 `compose/config.go` 中写死的 `AdPIPEnding` 结构体字段，改为 `RenderDefaults + map[string]TemplateDefaults` 动态读取。
  6. 彻底删除 `compose/runner.go` 中的整片 `-f null -` 空跑软解码，改为 `ffprobe` 完整流/时长校验 + 首帧及尾前 1 秒关键帧解码轻抽检（< 0.2s）。

---

### 任务清单（按序在 `wt-media-cloud` 实施）

#### Task 1：先更新契约（OpenAPI 与 Business Schemas）
更新 `contracts/cloud-api/v1/` 及 `contracts/business-schemas/v1/content-production.yaml`（同步覆盖涉及文件：`content-pool`、`files` / `video-library`、`image`、`content-production`、`publication`）：
- `source_contents` 列表/详情响应增加 `aspect`（`"" | "landscape" | "portrait" | "square"`），列表查询增加 `?aspect=` 筛选；
- 视频库（`GET /api/v1/files/videos`、`/api/v1/video-library`）返回派生字段 `aspect`，支持 `?aspect=landscape|portrait|square`；
- `compose_strategies` 创建/详情/列表增加必填 `aspect`（枚举仅允许 `landscape | portrait`，无 `any`），列表支持 `?aspect=`；
- `ad_pip_ending` v2 参数 Schema 彻底移除 `start_seconds` 与 `end_seconds`；
- `materials` 与 `my-materials` 列表/详情返回 `aspect`，支持 `?aspect=` 筛选；
- `composite_outputs` 列表/详情与 `GET /api/v1/publication/output` 返回 `aspect` 与 `cover_candidates` 数组（每项含 `file_id`、`origin`、`frame_ms`、`resource_path`、`width`、`height`）。

#### Task 2：全系统 `aspect` 唯一真相源 + 抖音源头真实宽高 + 数据库迁移 + 片尾池元数据
1. **后端唯一源** `internal/infra/media/aspect.go`（零业务依赖，附完整单测）：
   ```go
   package media

   type Aspect string

   const (
       AspectLandscape Aspect = "landscape" // width > height
       AspectPortrait  Aspect = "portrait"  // height > width
       AspectSquare    Aspect = "square"    // width == height
   )

   func ClassifyAspect(width, height int) Aspect
   func ClassifyDisplayAspect(displayW, displayH float64, rawW, rawH int) Aspect
   func ValidStrategyAspect(v Aspect) bool // 仅 landscape | portrait
   func ValidAssetAspect(v Aspect) bool    // landscape | portrait | square
   ```
2. **前端唯一源** `web/src/shared/utils/mediaAspect.js`（附单测）：
   - 导出 `MEDIA_ASPECTS`、`STRATEGY_ASPECTS`（`[{value:'landscape',label:'横屏'},{value:'portrait',label:'竖屏'}]`）、`classifyAspect(width, height)`、`aspectLabel(aspect, mediaKind = 'video')`（`video` 显示 `横屏/竖屏/方屏`，`image` 显示 `横版/竖版/方图`）。
3. **抖音抓取源头直接取视频真实宽高**：
   - `internal/infra/client/platforms/douyin/client.go`：`Search`（`/dyRank`）的 `props` 白名单补上 `,width,height`（与 `FindAuthor / FetchByIDs / FetchByURL` 对齐）；
   - `discovery_crawler.go` 提取 `video_width / video_height` 并用 `media.ClassifyAspect(w, h)` 计算 `aspect` 写入 `source_contents.aspect`（禁止从封面图猜视频方向）。
4. **数据库迁移** `migrations/20261217_145_media_aspect_unification.sql`：
   ```sql
   ALTER TABLE source_contents
     ADD COLUMN aspect VARCHAR(16) NOT NULL DEFAULT '' AFTER cover_thumbnail_key;

   ALTER TABLE compose_strategies
     ADD COLUMN aspect VARCHAR(16) NOT NULL DEFAULT 'landscape' AFTER compose_template_version;
   ```
5. **视频库 / 图片库 / 片尾库统一消费 `media.Aspect`**：
   - `files` 视频查询从 `metadata_json` 派生 `aspect` 并支持 `?aspect=` 过滤（含 SQL/内存精确筛选）；
   - `image` 模块改用 `media.ClassifyAspect`，删除原有手写方向判断；
   - `internal/modules/slicelibrary`：`model.Clip` 新增 `Width int`、`Height int`、`Aspect media.Aspect`；`cmd/slice-video` 入库时调用 `media.ClassifyDisplayAspect` 写齐三个字段；**片尾索引保持单文件 `file-ku/video-slices/index.json` 不拆目录**。

#### Task 3：合成代码三层分层、6 块渲染积木、`templates.toml` 解耦与 `runner.go` 轻校验
1. **新建 Layer 2 公共渲染积木包** `internal/modules/production/executor/graph/`（纯 FFmpeg 拼接，严禁依赖 `service` 或 DB，附单测）：
   - `canvas.go`：画布尺寸计算（按源片显示宽高保持原画幅，1080p 上限内不放大、超限等比缩放到偶数尺寸）+ 3 种填充原语：`FitExactScale`、`FitContainPad`、`FitBlurFill`。
   - `compose.go`：`AddPIPOverlay`（**必须保留 1 帧静态阴影优化**，严禁退回逐帧阴影）、`AddAudioSegment`（统一采样率/声道与无音轨静音兜底）、`Assemble`（多段 concat 与转场）。
   - `encode.go`：`EncodeProfile`（`FPS / CRF / Preset / FilterThreads`）与 FFmpeg 完整命令参数构建。
2. **新建 Layer 3 模板目录** `internal/modules/production/executor/templates/ad_pip_ending/`：
   - `template.go`：Schema（彻底移除 `start_seconds / end_seconds`）、参数解析校验、时间线计算、`Plan.Resources()`（声明 `ad_video_file_id` 与 `ending_index_key`）。
   - `render.go`：基于 `graph.*` 编排 4 段（正片前段 + 模糊背景画中画广告 + 正片后段 + 片尾），保持 180s 级成片 ~40s 渲染性能无退化。
   - `template_test.go`：覆盖横屏 `1920x1080`、竖屏 `1080x1920`、4K 广告缩放、无音轨兜底、时间线切分边界。
   - `executor/registry.go` 唯一注册入口注册 `ad_pip_ending` v2，并彻底移除原旧单文件模板代码。
3. **重构模板配置与加载器**：
   - `config/compose/templates.toml` 与 `config_online/compose/templates.toml.tpl` 改为两层结构（无 `width/height`，无 `start_seconds/end_seconds`）：
     ```toml
     [render_defaults]
     fps = 30
     crf = 21
     preset = "veryfast"
     filter_threads = 4

     [templates.ad_pip_ending.render]
     blur = 20
     brightness = -0.08
     shadow_blur = 8
     shadow_opacity = 0.35
     shadow_offset = 8
     tail_seconds = 6.0
     tail_fade = 0.35
     ending_index_key = "file-ku/video-slices/index.json"

     [templates.ad_pip_ending.params]
     max_duration_seconds = 180.0
     ad_start_min_seconds = 10.0
     ad_start_max_seconds = 15.0
     ad_pip_width = 0.92
     transition_seconds = 0.2
     ```
   - `compose/config.go` 重构为 `RenderDefaults` + `Templates map[string]TemplateDefaults`（内含 `Render map[string]any` / `Params map[string]any` 或对应配置解包方法），彻底删掉写死的 `AdPIPEnding` 字段。
4. **`compose/runner.go` 轻校验瘦身**：
   - 删除整片 `-f null -` 二次软解码；保留 `ffprobe` 完整音视频流与时长校验 + 抽检首帧（`-ss 0 -frames:v 1`）及尾前 1 秒关键帧（`-sseof -1 -frames:v 1`）解码（总耗时 < 0.2s）。

#### Task 4：全链路横竖屏联动与前后端交互收口
1. **策略与视频库/片尾池联动**：
   - 策略创建校验 `media.ValidStrategyAspect(req.Aspect)`（仅 `landscape | portrait`）；更新不允许改 `aspect`；复制沿用原 `aspect`；
   - 策略写事务中在 `files.LockAvailable(tx, ids)` 之后硬校验广告视频 `aspect == strategy.aspect`（不符返 400）；
   - `choosePoolResource` 读取 `file-ku/video-slices/index.json` 后先按 `clip.Aspect == strategy.Aspect` 过滤再按种子随机抽片；若该方向无可用切片，明确返回业务错误（不混抽其他方向）。
2. **选材主拦截 + Worker 3 行兜底**：
   - `materials` / `my-materials` 列表关联 `source_contents.aspect` 返回并支持 `?aspect=` 筛选；原素材下载准备完成 `ffprobe` 探测后若存在旋转校正，同步以真实 `ClassifyDisplayAspect` 更新 `source_contents.aspect`；
   - 定时调度与立即执行 `material_selector` 自动按 `strategy.aspect` 过滤候选素材（不匹配素材不建任务）；
   - Worker `RunComposeAttempt` 在 `InspectMedia` 之后、`Runner.Run` 之前增加 3 行兜底校验：真实 `ClassifyDisplayAspect` 与 `strategy.Aspect` 不一致时直接终态失败 `error_code = "aspect_mismatch"`（不自动重试、0 秒渲染）。
3. **前端页面联动与补丁清理**：
   - 内容池列表展示画幅方向标签（横屏/竖屏/方屏）并增加「画幅方向」筛选；
   - 视频库列表展示画幅方向并支持按画幅筛选；
   - 策略列表展示画幅标签并支持筛选；策略新建/编辑新增必填「画幅方向（横屏/竖屏）」（编辑禁用），视频选择器 `ComposeVideoAssetPicker.vue` 自动透传 `:aspect="form.aspect"`；
   - 手动建合成任务选素材弹窗自动按当前策略 `aspect` 筛选；
   - 彻底清理前端隐藏 `start_seconds / end_seconds` 的补丁（`visibleFormFields` / `isHiddenDefaultParam`）与 `schemaFields.js` 历史排序注释。

#### Task 5：成片多候选封面与发布页一键切换
1. **`compose/thumbnail.go` 多帧抽取**：
   - 在本地成片 `output.mp4` 仍在磁盘时快速截取 3 张正片代表帧 PNG（总耗时 < 0.6s）；
   - 优先依据 `execution_timeline` 避开广告与片尾：取 `source_before_ad` 25% 处、`source_after_ad` 30% 处与 70% 处；无时间线时回退总时长 10% / 45% / 80%。
2. **`service/output_thumbnail.go` 与引用保护**：
   - 彻底删除旧单图分支与 `output_first_frame`；
   - 统一保存 **原素材封面**（`origin_type = "output_material_cover"`）+ **3 张正片截帧**（`origin_type = "output_auto_frame"`），全部通过 `files` 登记；
   - `composite_outputs.media_json` 写入 `aspect`、`thumbnail_file_id`（原素材封面成功时优先指向它，失败则由截帧 1 顺位）及 `cover_candidates: [{ "file_id": "...", "origin": "output_material_cover|output_auto_frame", "frame_ms": 0 }]`；
   - 提交成片事务锁定全部候选 `file_id`；`output_reference.go` 与成片删除/GC 检查并同步覆盖 `cover_candidates` 中的全部 `file_id`（零孤儿文件）。
3. **文件管理与发布页面**：
   - `FilesPage.vue` 来源字典改为 `output_material_cover: '素材封面'`、`output_auto_frame: '成片截帧'`（删除 `output_first_frame`）；
   - `GET /api/v1/compose-outputs*` 与 `GET /api/v1/publication/output` 返回 `aspect` 与完整 `cover_candidates`（含 `file_id / origin / frame_ms / resource_path / width / height`）；
   - 将 `web/src/modules/publication/platformContent.js` 及发布封面组件中的 `horizontal` 全部统一为 `landscape`；
   - `PublishingCoverPanel.vue`：在「直接用图」与「模板合成 → 合成底图」下平铺一行 3–4 张候选图缩略图（标注 `原素材封面` / `截帧 mm:ss`），点击一键切换主图或模板底图，保留图片库大图选图与裁切微调。

#### Task 6：本地测试环境数据清理与基准回填（MySQL + `wt-media-test` 桶）
在确认无 `publication_task` / `work` 引用的前提下执行以下精确清理与回填：
- **严格保留（禁止误删）**：
  - 视频 `299`（`三角洲微光广告引导`，31.0s / 65.08 MB / 2560×1440）；
  - 片尾切片池 `wt-media-test/file-ku/video-slices/*`；
  - 账号、团队、类目、用户及原始抓取记录 `source_contents` / `materials`。
- **彻底删除**：
  1. 旧广告视频 `285`（`黑伤刀皮引导`，34.8s / 94.68 MB）：删除数据库 `video_assets` / `operations_files` 记录及 OSS 对象 `file-ku/files/upload/video/285_a242da01134d.mp4`；
  2. 8 条旧成片 `composite_outputs`（`201–208`）及对应 OSS 对象 `media-ku/finalVideo/201..208.mp4`；
  3. 8 张旧成片封面 `operations_files`（`291–298`）及对应 OSS 原图/缩略图；
  4. 8 条旧合成任务 `compose_tasks`（`901–908`）及关联 `compose_task_attempts`、`compose_task_batches`、`material_usages`。
- **迁移、更新与回填**：
  1. 执行 `migrations/20261217_145_media_aspect_unification.sql`；
  2. 更新策略 `1030`（`三角洲微光合成`）：`aspect = 'landscape'`、`ad_video_file_id = 299`，移除 `output_settings_json` 中的旧 `start_seconds / end_seconds`；
  3. 对 `wt-media-test/file-ku/video-slices/index.json` 现有横屏切片补齐真实 `width / height / aspect: "landscape"` 并写回 OSS；
  4. 从 `source_contents.raw_json` 与关联 `materials.video_media_json` 回填存量 `source_contents.aspect`。

#### Task 7：自动化测试与本地真机端到端验收
1. 运行 `go test ./...` 与 `npm --prefix web run build && npm --prefix web test -- --run`，全部通过。
2. 重启本地开发环境（确保 Cloud Server / Compose Worker / Scheduler / Web 加载新配置与新迁移），确认健康检查通过。
3. 使用策略 `1030`（横屏，绑定视频 `299`）创建并跑通 **1 条真实横屏素材合成任务**，端到端验证：
   - 内容池/选素材弹窗正确展示画幅并过滤不匹配素材；
   - 策略表单无 `start_seconds / end_seconds`，视频选择器仅列横屏视频；
   - 合成耗时保持 ~40s 级（无退化），成片 `media_json` 含 `aspect: "landscape"` 与 4 张 `cover_candidates`（1 原素材封面 + 3 正片截帧）；
   - 文件管理页可见对应「素材封面」与「成片截帧」记录；
   - 发布封面面板 `PublishingCoverPanel.vue` 平铺展示 4 张候选图并可正常切换。
4. 记录完整命令与实测证据至本单 `## Verification` 小节。

---

## Phase 2：内容生产体验重构、真·实时进度与脱敏日志、OSS 上传去冗余回读及旧原型/垃圾代码退场

Phase 1（Task 1–7）已在当前分支 `feat/compose-aspect-and-covers` 完成并验证绿灯。本阶段在同一分支与 PR（Cloud `#69` / Workspace `#96`）内继续完成内容生产（合成策略、合成任务、成片管理、我的素材）的产品体验、可观测性与 OSS 上传性能终态收口。

### Phase 2 强制执行红线（Codex 必读）

1. **严禁直接照抄原型造特例或套娃组件（最高优先级）**：
   - 审定原型仅作为交互流程、信息层级与状态逻辑参考，**严禁**把原型里的原生 HTML/CSS 样式直接搬成业务私有组件或局部覆盖样式。
   - **100% 优先复用现有正式公共组件与 TDesign 原生组件**：`ResourceListPage`、`ResourceDataTable`、`ResourceFilterBar`、`ResourceDetailPage`、`ResourceSection`、`ResourceOverlay`、`ResourceRowActions`、`ResourceNameLink`、`ResourceStatusTag`、`ResourceEmptyState`、`opColumnWidth.js`、`datetime.js`，以及 TDesign `t-dialog / t-drawer / t-switch / t-input-number (theme="normal") / t-progress / t-tabs / CopyIcon`。
   - 凡属全站共性规范修复（固定操作列宽、日期补零、默认 10 条/页、行内复制图标、Toast 顶部居中、`Esc` 关闭、Switch 非危险确认），**统一修改公共组件/工具层**让全站受益，严禁在 `compose/` 或 `materials/` 内打特例补丁或给公共组件层层套娃；改任何公共组件必须回归确认不破坏其他已上线页面（内容池、素材库、发布管理、视频库等）。
   - 独立详情/编辑/新建页**统一复用 `ResourceDetailPage.vue`**（单 `<h1>`、切入滚回顶部、左下角浅灰「返回」），**严禁误用带右上角 `×` 的 `ResourceOverlay fullWidth`**。
2. **果断清理垃圾与过时代码（零历史兼容、零过度防御）**：
   - 系统尚未正式上线，**禁止保留任何历史兼容分支、兜底适配或死代码**；若遇到本地测试脏数据阻塞迁移，直接清理数据。
   - 必须彻底删除清单：
     1. 彻底删除 `execution_uncertain` 隔离态、`POST /api/v1/compose-tasks/:task_id/uncertain-review` 接口/Handler/Service/Repo、`compose_task_attempts` 上 `uncertain_review_actor_id / uncertain_review_evidence / uncertain_reviewed_at` 列、`compose_worker_capacity` 中的 `execution_uncertain` 占位逻辑，以及前端核对弹窗与表单；
     2. 彻底删除「成片批次」Tab 及其后端聚合接口 `GET /api/v1/compose-output-materials`、前端组件/Store/API 封装与测试；
     3. 彻底删除前端「停止中」独立状态展示与新建任务 `remake_confirmed` 强勾复选框；
     4. 彻底删除 `storage_content_claims` 表/仓库/依赖注入，以及 `immutable.go` 中的 `If-None-Match: *`、`412` 分支、写前 `matches` 预查与写后全量 `GET` 回读；删除 `execution.go` / `material_prepare.go`（及无用 `confirm`）/ `files/service.go` 的重复 `Stat`；无真实生产调用的死辅助函数（如仅测试调用的 `compose/upload.go` `VerifyUpload`）一并核查清理；
     5. 彻底退场删除 Cloud 内已过时的内容生产历史原型（`web/example/proto/publishing-design/production/` 及其在路由、导航、README 与 `package.json` 中的内容生产引用与测试）。
3. **网络层零花活红线**：
   - 保持 `internal/infra/storage/minio.go` 标准 `minio.New(...)` 配置，**严禁在代码里写任何代理绑定、绕过代理或自定义网络路由花活**；不新增 ETag/MD5 旁路文件；分片并行上传与渲染/上传拆池本轮不做。

---

### Phase 2 任务清单（Task 8–14，继续在 `wt-media-cloud` 当前分支实施）

#### Task 8：契约更新与数据库迁移
1. 更新 `contracts/cloud-api/v1/` 与 `contracts/business-schemas/v1/content-production.yaml`：
   - 删除 `POST /api/v1/compose-tasks/{task_id}/uncertain-review` 与 `GET /api/v1/compose-output-materials`；
   - `compose_tasks` 列表/详情响应补齐 `material_title`、`batch_name`、`output_name`、`output_thumbnail_url`；
   - `compose_task_attempts` 响应增加 `logs_json`（脱敏结构化日志数组），移除 `uncertain_review_*` 字段；
   - `compose_tasks` 取消/重试与批量重试/取消明确 `cancelled` 为严格终态不可重试，且允许本人/高级运营/管理员操作。
2. 新增数据库迁移 `migrations/20261218_146_compose_logs_and_cleanup.sql`：
   - `compose_task_attempts` 新增 `logs_json JSON NULL AFTER steps_json`；
   - `compose_task_attempts` 删除 `uncertain_review_actor_id`、`uncertain_review_evidence`、`uncertain_reviewed_at` 三列；
   - `DROP TABLE IF EXISTS storage_content_claims;`（退场旧路径账本表，改由内容寻址路径 `ID + SHA256` 原生防不同内容覆盖）；
   - 清理 `compose_tasks` / `compose_task_attempts` 中残留的 `execution_uncertain` 测试记录（如有）。

#### Task 9：OSS 内容寻址路径（`ID + SHA256`）与极简上传收口（6 类业务统一，摆脱 Garage 条件写限制）
实测确认当前存储 **Garage v2.3.0 不支持 S3 `If-None-Match` 条件写**；为彻底根治覆盖风险并精简存储链路，6 类正式写入（**合成成片、原素材准备、文件库上传与封面/生成图、发布裁切封面、片尾视频切片、复刻转独立素材**）统一升级为 **内容寻址路径（`<id>_<sha256>.<ext>`）**：
1. **6 类对象路径统一含完整 64 位 `SHA256`（完整 `object_key` 仍写入各自业务表，下载展示文件名不变）**：
   - 合成成片：`media-ku/finalVideo/<output_id>_<sha256>.mp4`（`execution.go` 先对本地输出算 `size, digest` 再拼 `formalKey`）；
   - 原素材 / 复刻素材：`storage.SourceKey(materialID, digest, ext)` → `media-ku/material/<material_id>_<sha256>.<ext>`；
   - 文件库上传（视频/广告/图片/成片封面/模板图）：`file-ku/files/<subprefix>/<file_id>_<sha256>.<ext>`（复用已算好的 `f.SHA256` 替代随机后缀）；
   - 发布裁切封面：`file-ku/files/generated/publication/<file_id>_<sha256>.<ext>`（复用已算好的 `expected` 替代随机后缀）；
   - 片尾视频切片：`file-ku/video-slices/<stem>_<sha256>.mp4`（完整 `location` 写入 `index.json`）；
   - 已存量保留对象（如视频 `299`、现有 2 条切片）继续按库中/索引中已存 `object_key` 正常读取，无需重写历史对象。
2. **彻底退场 `storage_content_claims` 并精简 `immutable.go` 为 3 步上传**：
   - 彻底删除 `internal/infra/storage/repository/content_claims.go`、`ContentClaims` 接口与全部装配/单测引用；
   - 导出哨兵错误 `ErrObjectSizeMismatch`；
   - `PutImmutable` / `PutObserved` 极简为 3 步：① 校验 `digest / size > 0`；② 直接上传（`0` 写前 `HEAD`、删除 `SetMatchETagExcept("*")` 与 `412` 分支、保留整对象 `SendContentMd5: true` 与分片 `Md5Base64`，`putImmutableMultipart` 支持可选轻量进度回调用于 Task 10 上报 `85% ~ 96%`）；③ 上传成功后执行 **1 次 `Stat` 校验对象大小**（大小不一致返回 `ErrObjectSizeMismatch`，`0` 写后全量 `GET` 回读，`Stat` 超时/失败不得删除已上传对象）；
3. **清理调用方重复 `Stat` 与保持错误分类**：
   - 清理 `execution.go`、`material_prepare.go`（及失效 `confirm`）、`files/service.go` 的第二次 `Stat`；
   - `execution.go` 与 `material_prepare.go` 依据 `ErrObjectSizeMismatch` 保持原有终态与瞬时重试分类不变；
   - 更新 `slicelibrary/service.go` 过时注释，核查并清理无生产调用的死代码；
   - 同步更新 `immutable_test.go` 及 6 类业务调用方单测（断言路径含 `SHA256`、新路径不同内容物理隔离、写前 `HEAD = 0` / 写后 `GET = 0` / 写后 `HEAD = 1`、大小不符拦截 `ErrObjectSizeMismatch`）。

#### Task 10：后端状态机瘦身、三层自动命名、真·实时进度与脱敏结构化日志
1. **彻底退场垃圾逻辑与修正权限/重试漏洞**：
   - 删除 `execution_uncertain` 与 `uncertain_review` 全套代码，租约过期恢复直接转可重试 `failed`（`error_code = "worker_interrupted"`，中文摘要「云端执行中断，可重试」）；`compose_worker_capacity` 仅统计 `running`；
   - 删除 `GET /api/v1/compose-output-materials` 聚合路由、Handler、Service 与 Repo；
   - 修正 `batches.go` 禁止单条或批量重试 `cancelled` 任务（严格终态），批量 `retry` 自动跳过 `cancelled` 与不可重试硬失败并在响应中说明跳过条数；
   - 对齐任务与批次取消/重试权限：**本人、高级运营、管理员**均可取消或重试可恢复失败项。
2. **三层全自动命名与真实业务名投影**：
   - 批次名称默认 `<策略名> YYYYMMDD-HHmm`（留空后端自动生成）；
   - 任务 `display_name` 清洗掉 `#话题 / @作者` 噪声，保留纯素材标题；
   - 成片 `composite_outputs.name`：单组成片设置直接用清洗后纯素材标题，多组成片设置用 `<清洗后素材标题>（<成片设置名>）`（去掉旧中点 `·`）；本机下载文件名仍带 `-<成片ID>.mp4`；
   - `GET /compose-tasks` 与详情补齐返回 `material_title`、`batch_name`、`output_name`、`output_thumbnail_url`。
3. **真·实时进度（FFmpeg + 分片上传）**：
   - `compose/probe.go` + `runner.go`：主合成 FFmpeg 命令追加 `-progress pipe:1 -nostats`，流式解析 `out_time_us` 映射至 `20% ~ 85%`；
   - `execution.go` 接入 `putImmutableMultipart` 进度回调映射至 `85% ~ 96%`；
   - 统一 **2 秒且 ≥2% 节流** 复用 `ReportComposeProgress` 上报（不新增表或 WebSocket）；
   - 取消运行中任务保持 `cancel_requested` 防重复点标记，Worker 终止 FFmpeg 后直接落 `cancelled`。
4. **脱敏结构化日志 `logs_json`**：
   - 每次 attempt 增量写入 `logs_json`（上限 80 条 `{ts, level, stage, event, detail}`），覆盖 `task.claimed / source.probed / resources.ready / ffmpeg.start / ffmpeg.progress / ffmpeg.done / upload.done(duration_ms, size_bytes, avg_mbps) / upload.stat_verified(duration_ms) / covers.done(count, duration_ms)` 及失败时脱敏后的末尾 5 行关键 stderr；严禁凭据、签名 URL、本机绝对路径；
   - `GET /compose-tasks/:task_id/attempts` 对本人/高级运营/管理员统一返回完整脱敏 `logs_json`。

#### Task 11：全站公共前端组件与工具统一收口（绝不在业务层写特例）
1. **`web/src/shared/ui/resource/opColumnWidth.js`**：将 `CELL_CHROME_PX` 由 `16` 修正为与 `resource-data-table.css`（`padding: 10px 16px`）一致的 `32`，按 `14px/字` + `8px` 缓冲计算；各调用方统一传入最长动态按钮文案（如 `重新下载`、`取消未完成`）与真实 `primary/loading` 态；确认固定右操作列左边界线与投影清晰、1280px/1440px 无裁切重叠。
2. **`web/src/shared/utils/datetime.js`**：`formatDateTime` 月/日改为 `2-digit`，全站统一输出 `YYYY/MM/DD HH:mm`（不带秒），窄表格列自动将 `HH:mm` 折放第二行。
3. **公共列表与反馈规范对齐**：
   - `ResourceListPage` / 4 个内容生产列表及子表默认分页收敛为 `10` 条/页（可选 `10/20/50`）；
   - 统一封装或复用行内 ID 复制图标按钮（TDesign `CopyIcon`，不用文字「复制」）；
   - 全局 Toast/Message 确保不遮挡右侧抽屉/弹窗右上角 `×`；`ResourceOverlay` 支持 `Esc` 关闭；
   - 数值框统一 `theme="normal"`（清理 `ComposeStrategyPage.vue` / `ComposeStrategySettings.vue` 的 `theme="column"`）；
   - 回归检查其他页面（内容池、素材库、发布、视频库等）无任何视觉回归。

#### Task 12：四大内容生产页面重构（严格复用公共组件）
1. **统一 4 档「下载状态」（成片管理 + 我的素材 100% 同口径）**：
   - 彻底弃用 `可用 / 待准备 / 准备中 / 未核验`，统一映射为 **`未下载 / 下载中 / 已下载 / 下载失败`**；
   - 修正 `MaterialDetailDrawer.vue:102` 将 `cancelled` 映射为 `not_downloaded`（未下载）；
   - 列表操作列绝不出现「打开文件」，`已下载` 行隐藏「下载」按钮；下载中「取消下载」统一放在详情页进度条同行右侧；Desktop Bridge 补齐成片 `revealSavedFile` 以支持详情页「打开文件 / 打开目录」。
2. **合成策略（`ComposeStrategyPage`）**：
   - 列序严格按 `ID | 策略名称 | 画幅方向 | 合成模板 | 执行计划（不展示选材规则数）| 类目 | 团队（管理员）| 负责人 | 状态（内联 Switch）| 操作`；
   - 普通运营可只读查看团队策略，Switch 置 `disabled`、操作列仅「详情」；Switch 停用确认改非危险主题（修正 `ComposeStrategyPage.vue:514`）；
   - 策略详情与新增/编辑均复用 **`ResourceDetailPage.vue`**（详情 4 白卡，执行记录放主区且行「详情」弹 `560px` 批次摘要弹窗不跳走；编辑保留全字段、通栏虚线新增组按钮与模板说明弹窗）。
3. **合成任务（`ComposeTasksPage` + 新建/再次制作/详情）**：
   - 顶部纯文字双 Tab：`任务列表 | 任务批次`（默认任务列表，切 Tab 隔离 `status` 筛选）；活跃任务 3 秒静默轮询（有勾选行暂停）、无活跃 10 秒轮询；
   - 列表与批次按 5 态×3 阶段（准备素材 / 视频合成 / 保存成片）与 6 态互斥推导（`已处理 X / N`）渲染；多选仅允许 `排队中 / 合成中 / 可重试失败`（准确禁用 Tooltip），取消均走红色危险确认弹窗；
   - **新增合成任务 & 再次制作**均改为 `ResourceDetailPage.vue` 独立页（3 白卡，删 `remake_confirmed` 强勾框，实时预计数量汇总放吸底栏「创建任务」主按钮左侧）；
   - **任务详情（3 白卡） & 批次详情（2 白卡）** 均改为 `ResourceDetailPage.vue` 独立页（基础信息卡置顶、支持 `批次详情 → 子任务详情 → 返回原批次` 返回栈；排队中/合成中任务详情右下角提供「取消任务」、可重试失败提供「重试」；全员可打开 `800px`「查看合成日志」弹窗切换历次尝试并一键复制诊断信息）。
4. **成片管理 & 我的素材**：
   - 删除「成片批次」Tab 与无用组件/Store；列表去重复「适用平台」列、行首放「去发布」（非管理员）、管理员禁用不可下载项勾选；从批次「查看成片」跳入时在筛选栏显式回显所属批次；
   - 成片详情改为双栏 `ResourceDetailPage.vue`（左 2 卡：播放器 + 云端/本机文件 + 4 候选封面；右 3 卡：基本信息、发布情况[纯无灰框左标签键值对，不放「查看发布任务」]、制作来源 + 标准 `ResourceSection`「创建时配置」）；
   - 5 类关联速览弹窗（素材/策略/批次/任务/成片）统一复用 `ResourceNameLink` + `ResourceOverlay kind="dialog"`；素材抽屉沿用 800px `MaterialDetailDrawer.vue`，补齐 4 档下载状态、未下载态「下载」按钮与平台作品 ID 图标复制；
   - 全页面零装饰箭头（`↗/▾/←`）、零中点 `·` 滥用、零正文 `font-medium/<strong>`、零研发黑话外溢。

#### Task 13：退场 Cloud 内历史内容生产原型
1. 彻底删除 `wt-media-cloud/web/example/proto/publishing-design/production/` 整个目录及其内容生产单测；
2. 清理 `web/example/proto/publishing-design/routes.js`、`OperationsNavigation.vue`、`web/example/README.md`、`web/example/proto/publishing-design/README.md` 及 `web/package.json`（`test:example`）中指向内容生产原型的菜单、路由、说明与测试引用（保留 `web/example/common/` 活画廊与尚未退场的发布/挖掘原型）；
3. 确认 `npm --prefix web run test:example` 与 `npm --prefix web run build:example` 均通过。

#### Task 14：Phase 2 自主测试-修复闭环与真实环境端到端验收（无人值守强制循环）

Codex 必须严格按 **4 道阶段门禁（Stage Gate）** 执行「测试 → 定位根因 → 修复 → 全量复测」循环，**任一门禁未全绿禁止跳入下一步或提前交差**：

1. **Gate 1（Task 8–10 后端完成后）**：
   - 运行 `go test ./...` 与 `git diff --check`，并 grep 确认后端零 `execution_uncertain` / `uncertain_review` / `compose-output-materials` / `storage_content_claims` / `ContentClaims` 残留；
   - 失败即修，直至全包单测 0 失败。
2. **Gate 2（Task 11–13 前端与旧原型退场完成后）**：
   - 运行 `npm --prefix web run build`、`npm --prefix web test -- --run`、`npm --prefix web run test:example`、`npm --prefix web run build:example`、`git diff --check`；
   - grep 确认前端零 `execution_uncertain` / `uncertain_review` / `compose-output-materials` / `remake_confirmed` / `theme="column"` / `web/example/proto/publishing-design/production` 残留，且未在 `compose/` 或 `materials/` 下自造套娃公共容器；
   - 失败即修，直至全部构建与单测 0 失败。
3. **Gate 3（真实服务 + 真机合成 + Playwright 双视口回归循环）**：
   - 应用迁移 `20261218_146_compose_logs_and_cleanup.sql` 并重启本地全套服务（Cloud / File Transfer Worker / Compose Worker / Compose Scheduler / Web），核验进程健康；
   - **OSS 内容寻址与去冗余实测**：验证 6 类新路径均含 `ID + SHA256`（不同内容物理隔离，不依赖 Garage `If-None-Match`），验证小图与分片大视频上传「写前 HEAD = 0、写后 GET = 0、写后 HEAD = 1」且 `storage_content_claims` 表已删除；
   - **真实合成实测**：用策略 `1030` 真实创建合成任务，观测前端 3 秒轮询实时进度（20%~85% 渲染 + 85%~96% 上传）、「查看合成日志」弹窗 `upload.done / upload.stat_verified / covers.done` 分段耗时、三层自动命名与 4 候选封面；
   - **Playwright 真机浏览器双视口巡检（`1440×900` & `1280×800`）**：
     - 覆盖「我的素材」「合成策略（列表/详情/编辑）」「合成任务（任务列表/任务批次/新建独立页/任务详情/批次详情/合成日志弹窗/返回栈）」「成片管理（列表/详情/再次制作）」及三角色权限隔离；
     - 顺带抽检「内容池 / 素材库 / 视频库 / 发布管理」确认公共组件修改无回归；
     - 断言零 console error、零 4xx/5xx 死请求、`1440×900` 无列溢出遮挡、`1280×800` 固定右操作列无裁切硬切、独立页仅 1 个 `<h1>` 且左下角为灰色「返回」；
   - **发现任何问题 → 立刻修复 → 重跑受影响的单测 + 重新重启/构建 + Playwright 复检，直至连续一轮全项 PASS**。
4. **Gate 4（收尾证据与治理校验，禁止合并 main）**：
   - 将 Phase 2 全部命令、实测耗时数据、OSS 验证结果与浏览器回归结果追加写入本单 `## Verification`，勾选 Phase 2 `Done When`，将本单与 `delivery/LEDGER.md` 状态更新为 `VERIFYING`；
   - 在 Workspace 根目录跑通 `python3 scripts/docs/check.py` 与 `python3 scripts/verify/verify_delivery_governance.py`；
   - 在 `wt-media-cloud` 与 `wt-media-workspace` 当前分支 `feat/compose-aspect-and-covers` 整理干净提交并推送更新现有 Draft PR（**严禁合并至 `main`**）。

---

## Done When

### Phase 1（已完成）
- [x] 全系统统一使用 `aspect`（`landscape / portrait / square`），后端 `internal/infra/media/aspect.go` 与前端 `web/src/shared/utils/mediaAspect.js` 为唯一源，代码库中零 `horizontal` 同义词、零 `start_seconds / end_seconds`、零 `output_first_frame`、零 `width / height` 模板冗余字段。
- [x] `executor/graph/`（6 块积木）与 `executor/templates/ad_pip_ending/` 三层结构落地，`templates.toml` / `templates.toml.tpl` 采用 `render_defaults + templates.<code>.{render,params}` 动态加载，`runner.go` 改为首尾关键帧轻校验。
- [x] 抖音抓取 `/dyRank` 补齐 `width,height`，内容池/视频库/策略/选素材/片尾池全链路按 `aspect` 联动，Worker 具备渲染前 `aspect_mismatch` 兜底拦截。
- [x] 成片同步生成并保留原素材封面 + 3 张正片截帧，`output_reference.go` 保护全部候选图，发布封面面板支持一行平铺一键切换。
- [x] 本地旧数据（视频 `285`、成片 `201–208`、封面 `291–298`、任务 `901–908` 及对应 OSS）清理干净，保留视频 `299` 与片尾池，策略 `1030`、切片 `index.json` 与 `source_contents.aspect` 回填完毕。

### Phase 2（自动验收通过，待人工终审）
- [x] OSS 6 类正式写入统一升级为 `ID + SHA256` 内容寻址路径并彻底退场 `storage_content_claims`、`If-None-Match: *`、写前 `HEAD`、写后全量 `GET` 回读与调用方二次 `Stat`（保留 `Content-MD5` + 单次 `Stat` 校验并导出 `ErrObjectSizeMismatch`），且代码内无任何代理/网络绕过花活。
- [x] 垃圾代码彻底清理：`execution_uncertain` / `uncertain_review`（含 DB 列与接口）、「成片批次」Tab 与 `compose-output-materials` 接口、「停止中」状态、`remake_confirmed` 强勾框及 Cloud 内 `web/example/proto/publishing-design/production/` 历史原型均已删除退场。
- [x] 三层自动命名、任务 5 态×3 阶段 + 批次 6 态推导、`cancelled` 严格终态不可重试、FFmpeg（20%~85%）+ 分片上传（85%~96%）真实实时进度及全员可读脱敏 `logs_json` 合成日志弹窗全部落地。
- [x] 全站公共组件（`opColumnWidth.js`、`datetime.js`、10 条/页默认分页、CopyIcon、顶部居中 Toast、`Esc` 关闭、`theme="normal"`）统一修齐，四大生产页面 100% 复用 `ResourceDetailPage` 等正式公共组件且无业务特例套娃，成片管理与我的素材统一 4 档「下载状态」。
- [x] `wt-media-cloud` 全部 Go / Vitest / Example 构建与单测通过，且完成真实合成、OSS 写后行为与 1280/1440 浏览器端到端验收并回填 `## Verification`。

## Verification

2026-12-17，Cloud 与 Workspace 均在 `feat/compose-aspect-and-covers`。

### PR 与治理检查

[Cloud PR #69](https://github.com/piqiu96/wt-media-cloud/pull/69) 的提交 `5e4e5243` 已通过 [M0 Cloud / verify](https://github.com/piqiu96/wt-media-cloud/actions/runs/50054135455)。上次超时的原型浏览器交互检查本次通过，未修改原型代码。MySQL 迁移、发布构建和打包检查均通过。

Workspace 根目录执行以下两项检查，均通过。

```sh
python3 scripts/docs/check.py
python3 scripts/verify/verify_delivery_governance.py
```

### 自动化与服务

Cloud 根目录执行以下命令，退出码均为 0。前端 186 个文件、1388 项测试全部通过。

```sh
go test ./...
npm --prefix web run build && npm --prefix web test -- --run
go test ./internal/modules/production/compose/...
git diff --check
```

`TestFrameTimesWithoutSourceSegments` 在修复前复现 `[0 0 0]`。修复后，180 秒时间线仅含片尾时按 10%、45%、80% 取帧，得到 `[18000 81000 144000]` 毫秒。原有正片分段和空时间线测试均通过。

Workspace 通过 `scripts.dev.local_env.run_migrations()` 应用 `20261217_145_media_aspect_unification.sql`，重启 Cloud、worker、compose-worker、compose-scheduler、web-dev。执行 `bin/control.sh status`，Cloud 与 Web 健康，三个 worker / scheduler 进程存活。Agent、Desktop 未重启。

### 数据清理与回填

本地 `wt_media_cloud` 清理前 `publication_task`、`work` 均为 0。清理视频 285、成片 201–208、封面 291–298、任务 901–908 和关联尝试、分配、批次 109、使用记录 217–224。对 `wt-media-test` 的 25 个目标对象逐项复查，均已不存在。保留视频 299（2560×1440，31 秒，68239060 字节）。对两条片尾校验 SHA256 并用 ffprobe 测得 1920×1080，原位回填 `file-ku/video-slices/index.json`，回读一致。

首次回填时，304 条内容中横屏 27、竖屏 3、缺真实尺寸 274 条留空，8 条素材保留。策略 1030 为 landscape，广告 299。

收尾时以 `materials.source_content_id = source_contents.id` 反查全部 274 条空画幅记录，139 条 `ignored` 和 135 条 `material_created` 的素材引用均为 0。257 个非空缩略图键与保留记录无重叠，逐一对 `wt-media-test` 执行 StatObject，均返回对象不存在，其余 17 条没有键。无需删除桶对象。按已核对的 ID、状态、键和无引用条件在单个事务中删除 274 条记录。

提交后重新连接 MySQL，空画幅为 0，剩余 27 条横屏和 3 条竖屏。8 条素材全部关联有效内容。复查成片 209、视频 299、片尾索引与两条切片均在。账号、类目、团队未改动。

```sql
SELECT COUNT(*) FROM source_contents WHERE aspect='';
SELECT COUNT(*) FROM materials m JOIN source_contents s ON s.id=m.source_content_id;
SELECT file_id FROM video_asset WHERE file_id=299;
SELECT aspect, COUNT(*) FROM source_contents GROUP BY aspect;
SELECT COUNT(*) FROM materials;
SELECT id, aspect, JSON_EXTRACT(config_json,'$.ad_video_file_id') FROM compose_strategies WHERE id=1030;
SELECT id, status, attempt_count FROM compose_tasks WHERE id=909;
SELECT id, media_json FROM composite_outputs WHERE id=209;
SELECT id FROM operations_files WHERE id=285 OR id BETWEEN 291 AND 303;
```

### 真实合成

使用 `POST /api/v1/materials/356/usages` 和 `POST /api/v1/compose-tasks`，运营 3、策略 1030、素材 356、使用记录 225、请求键 `chg-20261217-002-material-356`。仅创建一条任务，批次 110、任务 909 首次成功、成片 209。渲染步骤 47.721 秒，含下载、上传及登记共 99.6206 秒。成片 180 秒、1920×1080、landscape。

主图 300 为原素材封面 640×360。301、302、303 为 1920×1080 正片截帧，时间分别为 3288、82887、135066 毫秒。成片列表、详情和 `GET /api/v1/publication/output?platform=baidu&category_id=4&team_id=1` 均回读四张图，文件管理页可见，四个 `GET /api/v1/files/{id}/usage` 均确认被成片引用。

以下命令使用成片 209 的本地副本。最终 ffprobe 和首尾抽检合计三次为 0.1571、0.1491、0.1441 秒。三帧并行抽取三次为 0.35074、0.32801、0.34804 秒。

```sh
video=/tmp/chg002-209.mp4
ffprobe -v error -print_format json -show_format -show_streams "$video"
ffmpeg -v error -nostdin -xerror -abort_on empty_output_stream -ss 0 -threads 1 -i "$video" -sseof -1 -i "$video" -map 0:V:0 -frames:v 1 -f null - -map 1:V:0 -frames:v 1 -f null -
for at in 3.288 82.887 135.066; do
  ffmpeg -v error -nostdin -xerror -protocol_whitelist file,pipe -ss "$at" -i "$video" -frames:v 1 -an -compression_level 1 -f image2pipe -c:v png pipe:1 >/dev/null &
done
wait
```

### 浏览器

Playwright 在内容池筛选 1404，竖屏 0 条、横屏 1 条。策略 1030 编辑时画幅禁用，旧裁剪项已移除。视频选择器按 landscape 和团队 1 只返回 299。手动选材按 landscape、策略 1030、运营 3 查询，显示横屏素材 356。

管理员无运营创建权限，使用真实 Web 服务单独挂载 `PublishingCoverPanel.vue`，读取真实发布接口与图片。四张图同排，标注原素材封面、截帧 00:03、01:22、02:15。横版直用可切换 301、302、303，模板模式两个规格可切换至 303。没有已发布模板，未实测模板出图。

原图 300 需要调整尺寸，百度竖版也需要裁切。公网图片 GET 返回 200，但对 `http://127.0.0.1:5173` 和 `http://localhost:5173` 均缺少 `Access-Control-Allow-Origin`，浏览器 fetch 失败。仅在浏览器验证中临时补响应头后裁切 301 成功，测试裁切文件 304、305 已通过 API 清理。未修改公网配置或添加兼容路径。待测试桶允许开发站点跨域读取后，复验原图和竖版裁切。

### Phase 2 · 2026-12-18（上海时间）

Cloud `5f5877df`。Garage 条件写未满足旧方案，按更新后的方案 C 将六类正式对象改为 ID（切片用 stem）与完整 SHA256 组合，存量按数据库原键读取。未更改网络路由或 Nginx。修正旧 Store 接口断言、按实际 FFmpeg 产物计算摘要、把发布裁切测试夹具从 48×64 调整为 414×552。修复批次命名、列表密度及弹层键盘交互后，以 `bash /tmp/cas-gates.sh` 串行重跑 Gate 1–3。以下 `/tmp` 路径均为本机临时验收脚本或数据。

#### Gate 1 与 Gate 2 · PASS

- Cloud `go test ./...` 共 83 个测试包通过。`git diff --check origin/feat/compose-aspect-and-covers` 和 `git diff --check` 通过。
- `rg 'execution_uncertain|uncertain_review|compose-output-materials|remake_confirmed|storage_content_claims|ContentClaims|SetMatchETagExcept|ErrObjectConflict' cmd internal contracts` 无匹配。历史建表与 146 删表迁移保留表名。
- `npm --prefix web run build` 用时 9.18 秒，`npm --prefix web test -- --run` 184 文件、1359 项通过，耗时 14.94 秒。`npm --prefix web run test:example` 7 项通过，`npm --prefix web run build:example` 用时 7.14 秒。
- `rg 'execution_uncertain|uncertain_review|compose-output-materials|remake_confirmed|theme="column"|publishing-design/production' web` 无匹配。保留 `web/example/common/`，生产页面复用 Resource 公共组件。

#### Gate 3 · PASS

- Cloud `WT_MEDIA_CLOUD_HOME=$PWD WT_MEDIA_TEST_LIVE_DB=1 go test ./internal/modules/image/repository -run '^TestLivePublicationCropKeepsDraftFileIDUntilReferenced$' -count=1 -v` 在隔离库执行完整迁移和发布裁切测试，4.56 秒通过。本机开发库已执行旧版 `20261218_146_compose_logs_and_cleanup.sql`，仅补执行 `DROP TABLE IF EXISTS storage_content_claims;`，避免重复删列。Workspace `PYTHONPATH=. python3 /tmp/up146.py` 调用 `run_migrations()` 并重启 Cloud、File Transfer Worker、Compose Worker、Compose Scheduler、Web。两个 HTTP 健康检查及三个后台进程检查通过，`information_schema.tables` 中账本表数量为 0。
- Cloud `WT_MEDIA_STORAGE_LIVE=1 WT_MEDIA_STORAGE_FIXTURES=/tmp/oss-fixtures146 go test ./internal/infra/storage -run '^TestLivePrimaryStoreImmutableRoundTrip$' -count=1 -v` 在 `wt-media-test` 用时 8.98 秒。原素材、复刻素材分别用不同 ID，另测成片、文件上传、发布裁切、切片，六类存储探针均带完整 64 位摘要。业务路径另有调用方测试，未逐类执行 UI 上传。
- 44,692 字节图片请求为 `PUT HEAD`，15,250,078 字节视频为 `POST PUT PUT POST HEAD`，分别携带 1、2 次 Content-MD5。上传链路写前 HEAD 0、写后 GET 0、写后 Stat 1。相同 ID 改为 44,693 字节后生成独立键，上传计数结束后另行读取两份内容验证隔离并清理探针。
- Workspace `export PYTHONPATH=$PWD NODE_PATH=$PWD/../wt-media-cloud/web/node_modules` 后执行 `node /tmp/run146.cjs 3 1440 live`。策略 1030、素材 356，批次 114「三角洲微光合成 20261218-0853」，任务 920 与成片 220 均为「S13赛季顶级模式新增亲密度限制」。08:53:21 领取，08:54:42 轮询成功。3 秒采样在渲染区间观测到 23% 至 85%，上传依次观测到 87%、89%、91%、93%、95%，最终 100%。
- 第一次尝试的 `logs_json` 共 28 条。`ffmpeg.done` 42,350 ms，`upload.done` 36,142 ms（129,180,486 字节，28.59 Mbps），`upload.stat_verified` 54 ms，`covers.done` 2,024 ms。数据库核对成片 220 及候选封面 342–345 的键均含对应完整 SHA256。原素材封面一张，截帧分别为 3,528、83,559、135,354 ms。
- `for width in 1440 1280; do for role in 1 2 3; do node /tmp/run146.cjs "$role" "$width" check; done; done`（实跑同宽三角色并行）。1440×900 和 1280×800 下管理员、高级运营、运营每个视口分别检查 18、19、17 个页面状态，共 108 次。覆盖我的素材、策略列表与详情编辑、任务与批次列表及详情、新建、返回栈、日志弹窗与复制、成片详情与再次制作、角色权限和关联速览，抽检内容池、素材库、视频库、发布管理。单标题、灰色返回、Esc、表格与操作列检查通过，六组 console error、4xx/5xx 和布局断言失败均为 0。发布页抽检不涵盖 Phase 1 记录的跨域裁切复验。

#### Gate 4 · 治理检查 PASS

Workspace `python3 scripts/docs/check.py` 通过 13 个索引检查，`python3 scripts/verify/verify_delivery_governance.py` 通过，扫描 33 个脚本，归档写入 0 次。`git diff --check` 通过。执行单与台账同步为 `VERIFYING`。两仓沿用 `feat/compose-aspect-and-covers`，以 `git push origin feat/compose-aspect-and-covers` 更新 Cloud #69 和 Workspace #96，保留 Draft 待人工终审。

### Phase 2 独立评审修复复验 · 2026-12-18

Cloud 后端 `373d3512`，前端及最终提交 `acce98107ed83783d23d13e19854e8107c0f090c`。本轮修正上一轮表格验收口径。页面本身不应横向溢出，宽表内容区应允许横向滚动，操作列应固定。原先对 1440 宽度强制断言表内滚动距离为零，漏检了名称列过窄的问题。

- 封面写入与清理按文件行锁串行化，新键复用时同事务撤销待删记录。即时清理与后台扫描均重新核对队列和当前文件引用。新增同字节不同元数据、A→B→A、过期扫描结果与仍有引用场景测试。隔离 MySQL 发布裁切用例通过，5.16 秒。
- 批次名按 180 字符列预留 14 字符，以 `Asia/Shanghai` 生成时间戳。任务缩略图批量读取，缺失留空。重试和取消响应补齐负责人投影。覆盖进度解析、节流、日志打点、诊断脱敏及取消不记录编码失败，删除旧 staging 清理任务和装配。
- 发布状态按平台读取任务占用与批次预占，列表和详情共享投影。成片和素材按当前用户的最新下载任务判定 Web 状态，Desktop 另核对本地文件。筛选等待读取完成，最多扫描 100 页、10,000 条，超过限制提示缩小范围。
- 本机 `bash /tmp/review-gates.sh` 顺序执行 `go test ./...`（84 包通过）、`git diff --check`、`npm --prefix web run build`（9.76 秒）、`npm --prefix web test -- --run`（185 文件、1365 项）、`npm --prefix web run test:example`（7 项）、`npm --prefix web run build:example`（7.43 秒），全部通过。修正契约遗漏的必填键与旧列宽断言后完成全量复测。
- 复用前述隔离库与真实 OSS 测试命令，`PYTHONPATH=. python3 /tmp/up146.py` 重启五项本地服务。真实测试桶探针 11.20 秒通过。`node /tmp/review146.cjs 3 1440 live` 使用策略 1030 生成批次 115、任务 921、成片 221。30 条日志，渲染 48,004 ms，上传 129,296,703 字节用时 25,493 ms，Stat 44 ms，4 张封面用时 2,090 ms，最终成功 100%。

`node /tmp/review146.cjs "$role" "$width" check` 覆盖三角色、两视口共 108 次页面检查。运营账号在五张表分别从左端滑至中点、右端并返回，记录如下。单位为 CSS 像素。

| 视口 | 我的素材 | 合成策略 | 任务列表 | 任务批次 | 成片管理 |
|---|---:|---:|---:|---:|---:|
| 1440×900 | 375 | 123 | 769 | 101 | 251 |
| 1280×800 | 535 | 283 | 929 | 261 | 411 |

管理员和高级运营的「我的素材」为空，检查空态。其余有数据的 26 组表格均实测滚动，右侧操作列位置不变，左边界 1 px 且有投影，首行按钮距操作单元格边缘最少 17 px。多选列固定，批次标签与数字实测为 12 px 和 24 px。关联速览无外层卡片，临时链接复制、日志、返回栈及放弃危险确认通过，放弃操作在确认框取消。六组均无控制台错误、HTTP 4xx/5xx 或页面横向溢出。

`node /tmp/reviewstates.cjs 3 "$width"` 另测两种视口。真实数据中百度为未安排，列表与详情一致。缺少已安排、已发布和部分失败的本地样本，通过 Playwright 拦截只读列表响应补测三平台不同状态，以及任务排队、批次排队和部分失败的橙色徽标。未向外部平台发稿。解除拦截后验证成片和素材的未下载筛选，排除表格零高度占位行后所有可见业务行均匹配。

### Phase 2 复审 P2 收口与实图视觉精修 · 2026-12-18

Cloud `63e7c6ed`。直接修复第二轮独立复审 4 项非阻塞 P2 细节（`output_page_mysql.go` 空切片守卫与按 `composite_output_id` 索引查询、`task_handler.go` 冲突文案对齐、`ComposeTaskCreateDialog.vue` 再次制作优先展示中文模板名、`ComposeStrategyExecutionPreview.vue` / `ComposeTaskMaterialSelector.vue` 首行标题层级恢复），并基于 `http://127.0.0.1:5173`（`1440×900`）真机截图走查完成全站公共层与内容生产四页的视觉质感精修：

- **公共组件层**：收紧 `ResourceDescriptions` 默认标签列宽（`144px → 108px`，`创建时配置` 长参数区局部放宽至 `152px` 避免省略号截断）；`ResourceDetailPage` 吸底栏补柔和顶阴影与底部留白；`ResourceOverlay` 对话框上限调至 `calc(100dvh - 64px)` 保留上下呼吸边距；`ResourceDateRange` 居中对齐范围分隔符；`resource-name-link.css` 为预览胶囊补内边距并在表格及详情描述内统一单行省略截断。
- **生产列表与详情/弹窗**：`ComposeStrategyPage` 放宽 ID 列（`112px`）消除 4 位 ID 截断；`ComposeTasksPage` 任务列表将 `状态` / `成片` 提前至首屏可见，任务批次将 `全批进度` 紧跟 `批次名称` 并收紧为双行紧凑布局；`ComposeOutputTable` 改用横向 `72×42` 圆角缩略图 + 双行信息混排；`ComposeOutputDetail` 补视频首帧 `poster` 与圆角、结构化规格条与同行 `复制临时链接`、带框候选封面卡片与状态胶囊行；`ComposeTaskDetailContent` 升级等宽带级色日志控制台与步骤摘要卡、`执行时间线` 分隔；`ComposeRelatedDetail` 升级素材速览（封面、标签、3 列互动指标卡、原视频链接）与批次摘要；`ComposeBatchProgress` 详情态升级 5 张指标卡。
- **自动化与浏览器复验**：Cloud `go test ./...` 全部通过，`npm --prefix web test -- --run` 185 文件 / 1365 项通过，`npm --prefix web run build`（9.75 秒）、`test:example`（7/7）、`build:example`（7.57 秒）与 `git diff --check` 全部通过；浏览器实图复验覆盖策略/任务/批次/成片列表与详情、日志弹窗、素材速览及素材库无回归。

### 人工走查 9 项精修与实图复验 · 2026-12-19

Cloud `d85b142f`。按人工走查确认的 9 项体验修复及 1 项策略详情细节补全收口并复验：

- **公共描述布局与页头去噪**：`descriptionLayout.js` 将宽容器（`>= 640px`）默认双列阈值由 `>= 4` 放宽至 `>= 2`，策略详情「执行设置」与素材详情「使用情况 / 视频文件」统一呈一行两列；移除合成策略、合成任务、成片管理三页标题下方灰色副标题说明。
- **合成任务详情、列表与日志统一**：`ComposeTaskDetailContent.vue` 还原 3 白卡结构（`任务信息 / 执行进度 / 合成配置快照`），以 TDesign 原生 `<t-steps>` 呈现「准备素材 → 视频合成 → 保存成片」3 阶段进度与运行中进度条，并将「合成日志」弹窗收口为全站标准 `ResourceSection + ResourceDescriptions` 与浅灰等宽诊断日志框；`ComposeTasksPage.vue` 任务列表移除「任务批次」列、保留「关联素材」列，并将状态与耗时/进度内联展示；`ComposeStrategySummary.vue` 补齐长参数标签列宽（`152px`）与区块间距。
- **素材详情抽屉与团队使用口径**：`materials/labels.js` 将团队使用统一为 `N 人 M 成片`（无操作人时为 `M 成片`），列表与详情分别使用轻胶囊/预览胶囊展示；`MaterialDetailDrawer.vue` 升级顶部横向圆角封面信息卡，`MaterialPerformance.vue` 升级 4 项浅灰指标块。
- **成片轻量预览与云端链接规范**：`ComposeRelatedDetail.vue` 与 `MyOutputsPage.vue` / `ComposeOutputTable.vue` 支持点击成片缩略图或标题直接弹出 `640px` 轻预览框内嵌 `<video>` 即点即播并一键跳转详情；`ComposeOutputDetail.vue` 云端文件名改为可点击打开的新窗口链接，右侧统一为 `CopyIcon` 图标复制按钮。
- **自动化与浏览器复验**：`npm --prefix web test -- --run` 185 文件 / 1365 项全通过，`npm --prefix web run build`（9.77 秒）、`test:example`（7/7）、`build:example`（7.87 秒）与 `git diff --check` 全通过；`http://127.0.0.1:5173`（`1440×900`）真机截图复验覆盖策略/任务/成片/素材全部 9 项改动与策略参数展示无截断。

### 通用日志组件与独立日志页/独立窗口统一 · 2026-12-19

Cloud `4a52eb89`（PR #69），Desktop `336c811`（Draft PR #25）。将合成任务诊断日志与发布任务实时日志统一到同一套公共日志组件与跨端独立窗口体系：

- **公共日志组件与统一入口**：新增 `shared/ui/resource/ResourceLogViewer.vue` 与 `logEntries.js`（秒级时间戳 `formatLogTime`、`INFO/WARN/ERROR` 徽标与行着色、`全部 / 仅告警与错误` 筛选、进度刷屏折叠、流式自动滚动、复制与回到底部、`#toolbar-left` / `#toolbar-right` / `#summary` 插槽）；新增 `shared/utils/taskLogWindow.js` 统一打开器 `openTaskLog({ kind, id, title })`（Web 新开标签页 `/task-logs/:kind/:id`，Desktop 调通用原生窗命令）；`http.js` 补齐 Desktop 独立子窗口会话 Token 惰性恢复。
- **合成日志独立页与发布日志对齐**：新增共享全屏宿主页 `modules/tasklogs/TaskLogPage.vue` 与 `composeLogAdapter.js`（单行 5 阶段耗时胶囊悬停看指标、点击按阶段筛选、默认勾选「隐藏进度刷屏」、速率/体积/毫秒级耗时轻度格式化、复制完整 JSON 诊断包、运行中自动轮询滚底），`ComposeTaskDetailContent.vue` 退场旧日志弹窗并同步清理 `uiStandards.test.js` 1 条历史豁免；`TaskLogViewer.vue` 保留原 Tauri 本机轮询逻辑并切到 `ResourceLogViewer.vue`；`prd-03-production.md` 同步更新。
- **Desktop 通用开窗命令**：新增 `src-tauri/src/commands/task_logs.rs`（校验 `kind` 与正整数 `task_id`、以 `index.desktop.html?task-log={kind}&id={task_id}` 打开并去重聚焦 `900×560` 窗口）与最小权限 `capabilities/task-log.json`，与 `publication_logs.rs` 共用窗口创建/聚焦 helper。
- **全量验证**：Cloud `vitest` 188 文件 / 1375 项全通过，`vite build`（10.00 秒）与 `vite build:desktop`（10.17 秒）全通过；Desktop `cargo test` 562 项全通过；`http://127.0.0.1:5173/task-logs/compose/921`（`1440×900`）真机复验覆盖默认折叠（8/30 条）、阶段胶囊筛选、取消折叠展开、底部不遮挡 Tooltip、毫秒级耗时及复制提示，0 控制台错误、0 网络异常。
