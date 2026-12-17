---
id: CHG-20261217-002
parent: none
status: VERIFYING
depends_on: []
affected_repos: ["wt-media-cloud", "wt-media-workspace"]
risk: M
verify_scenarios: ["fast", "repo", "real"]
---

# CHG-20261217-002: 全系统媒体画幅 `aspect` 基准统一、合成三层积木抽象与成片多候选封面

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

## Done When

- [x] 全系统统一使用 `aspect`（`landscape / portrait / square`），后端 `internal/infra/media/aspect.go` 与前端 `web/src/shared/utils/mediaAspect.js` 为唯一源，代码库中零 `horizontal` 同义词、零 `start_seconds / end_seconds`、零 `output_first_frame`、零 `width / height` 模板冗余字段。
- [x] `executor/graph/`（6 块积木）与 `executor/templates/ad_pip_ending/` 三层结构落地，`templates.toml` / `templates.toml.tpl` 采用 `render_defaults + templates.<code>.{render,params}` 动态加载，`runner.go` 改为首尾关键帧轻校验。
- [x] 抖音抓取 `/dyRank` 补齐 `width,height`，内容池/视频库/策略/选素材/片尾池全链路按 `aspect` 联动，Worker 具备渲染前 `aspect_mismatch` 兜底拦截。
- [x] 成片同步生成并保留原素材封面 + 3 张正片截帧，`output_reference.go` 保护全部候选图，发布封面面板支持一行平铺一键切换。
- [x] 本地旧数据（视频 `285`、成片 `201–208`、封面 `291–298`、任务 `901–908` 及对应 OSS）清理干净，保留视频 `299` 与片尾池，策略 `1030`、切片 `index.json` 与 `source_contents.aspect` 回填完毕。
- [x] `wt-media-cloud` 的 `go test ./...`、`npm --prefix web run build`、`npm --prefix web test -- --run` 全部通过，且本地真实跑通 1 条横屏成片全链路验收并记录至 `## Verification`。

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
