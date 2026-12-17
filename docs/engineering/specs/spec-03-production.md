# M4-M5 Cloud 内容生产工程设计

> 产品基线：[PRD 第五章](../../product/modules/prd-03-production.md)，2026-11-05 按已确认原型回写。
> 状态：当前 Cloud 内容生产实现，覆盖人工、立即、定时创建、多组展开、任务恢复及成片管理。代码实施不代表生产环境已上线；次日人工与原生 Desktop 签收以 Delivery 记录为准。
> Cloud 维护迁移、OpenAPI 和运行代码。交互走查见[素材库](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/README.md#素材库)、[我的素材](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/README.md#我的素材)和[成片管理](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/README.md#成片管理)。验收证据归对应 CHG。

## 1. 设计目标

本设计为 M4 人工内容生产与 M5 自动内容生产提供同一套 Cloud 执行底座：

```text
Web / Desktop WebView
→ Cloud API
→ material / material_usage / compose_strategy / compose_task_batches / compose_task
→ Compose Worker Pool
→ FFmpeg
→ Object Storage
→ composite_output
```

首版继续使用 Go + Hertz 模块化单体、MySQL、对象存储和独立 Cloud CMD。不引入微服务、MQ、工作流引擎或动态插件。

人工与定时生产共用 Cloud 的资源和恢复机制，Desktop 离线时仍可执行。Cloud 承担 FFmpeg 版本、编码所需 CPU、内存、带宽、临时磁盘和存储完整性。

## 2. 职责边界

| 能力 | Cloud | Desktop / Local Agent |
| --- | --- | --- |
| 业务对象与权限 | 唯一事实源 | 只消费合同 |
| 合成任务创建 | 负责 | 不创建正式任务 |
| 策略调度 | Scheduler | 不参与 |
| 视频合成 | Compose Worker + FFmpeg | 禁止 |
| 原素材合成前准备 | Cloud File Transfer Worker | 不参与 |
| 对象存储 | 上传、校验、引用、生命周期 | 不直接管理 |
| 下载到运营电脑 | 签发受控下载信息并保存任务事实 | Local Agent 写本地文件并回报进度 |
| 发布 | 保存发布结果与公开作品事实 | 浏览器自动化与本机执行 |

Cloud Web 与 Desktop WebView 复用同一业务页面。只有“选择保存目录、打开文件、写本地文件”等本机能力通过 Tauri / Local Agent。

## 3. 领域模型

### 3.1 `material`

保留正式素材语义，增加视频准备投影：

```text
video_status = not_downloaded | downloading | ready | failed
```

`material` 保存源链接、必要元数据、业务范围与当前可生产性；不保存某个用户的领取关系，也不保存传输进度明细。

`video_status=ready` 是投影，不是对象存在的证明。合成、用户下载与预览在消费前必须对 `source_object_key` 执行 `Stat`；不得仅凭状态直接开始合成或签发下载地址。

从内容池转为素材时保存源链接，用户请求下载或合成需要输入时才准备视频。每次准备重新解析临时播放地址，在隔离的本地目录下载、探测并计算摘要，再按 §6.3 写入与素材 ID 绑定的正式位置。平台临时播放地址不持久化。

`ready` 且对象确认丢失时，消费方用 `MarkVideoRepreparing` 把状态回退为 `downloading`。该 CAS 只匹配调用方观察到的 `source_object_key` 与 `video_prepared_at`（NULL-safe），并发准备刚成功时不会误回退新结果。`MarkVideoPreparing` 同时接受 `ready` 但 `source_object_key` 为空的残缺记录。

### 3.2 `material_usage`

唯一“我的素材”关系，同一用户与同一素材最多一个有效关系，移出不删除历史任务或成片。

独立页面归当前登录人；人工任务中的选材归任务负责人。管理角色代办须核验团队、类目、负责人及策略，不能继续用请求人代替关系所属人。从库“使用所选”才加入／恢复该负责人的关系并准备输入；公共素材库“加入我的素材”只写关系。

“我的使用”按登录人的成功成片计算，“团队使用”包含本人；负责人工作集上下文不改变此口径。普通运营只取得团队计数，使用人姓名仍限管理角色。个人关系、策略任务历史、成功产出计数分别返回，不用一个 `used` 代替。原素材本机下载继续要求当前下载人的关系，不因代办权限放开。

### 3.3 `compose_template` 与 `compose_strategy`（可扩展 Schema 驱动体系）

四层依次为 `compose_template`（可扩展技术执行能力）、`compose_strategy`（业务配置）、`compose_task`（冻结的执行输入）和 `composite_output`（已校验的真实产出）。

1. **模板注册与扩展机制**：
   - 模板以 `(code, version)` 唯一标识，版本为递增整数；可执行集合以 Cloud `internal/modules/production/executor/registry.go` 的 `DeployedDefinitions()` 为唯一权威。
   - 新增任何模板只需实现 `executor.Executor` / `Plan`、发布对应 JSON Schema 并在 `DeployedDefinitions()` 注册即可，前端策略表单、策略保存校验、文件引用防删保护与 Worker 资源拉取自动复用，无需改写业务骨架。
   - 停用模板拦截新策略与新任务；未下线执行器的在途任务按原版本跑完。当前部署样例表（实际可用列表以 `DeployedDefinitions()` 与 `compose_templates` 目录为准）：

| 模板 `(code, version)` 示例 | 定位与画幅特点 | 资源依赖类型 |
| :--- | :--- | :--- |
| `ad_pip_ending` v2（当前现行） | 横/竖屏共用同一模板代码，按原片画幅保持输出（正片 + 插入点动态模糊背景画中画 + 同方向片尾切片）；已移除 `start_seconds / end_seconds` 与无效 `width / height` | 视频库资产（`ad_video_file_id`，`resource_type: "video"`，强校验与策略 `aspect` 一致）+ 单索引片尾池（`file-ku/video-slices/index.json`，按 `strategy.aspect` 自动筛片） |

2. **全系统媒体画幅基准（`aspect`）与横竖屏分流**：
   - **唯一变量与枚举**：前后端全链路（Go、MySQL、HTTP Query/JSON、Vue）统一使用字段名 **`aspect`**，枚举值为一级方向 `landscape`（`w > h`）/ `portrait`（`h > w`）/ `square`（`w == h`）；二级平台比例规格（`16:9`、`4:3`、`9:16`、`3:4`）归属在一级 `aspect` 下，禁止同义词（如 `orientation`、`horizontal`）。
   - **单一代码真相源**：后端收敛于 `internal/infra/media/aspect.go`（`Aspect`、`ClassifyAspect`、`ClassifyDisplayAspect`、`ValidStrategyAspect`、`ValidAssetAspect`），供 `files`、`image`、`contentpool`、`slicelibrary`、`production` 共用；前端收敛于 `web/src/shared/utils/mediaAspect.js`。
   - **全链路横竖屏分流**：
     - 抓取入池：抖音抓取客户端全接口（含 `/dyRank` `props` 补齐 `width,height`）返回真实视频宽高，写入 `source_contents.aspect`；内容池支持展示与 `?aspect=` 筛选（竖屏内容保留不丢弃）；
     - 策略与资产：`compose_strategies.aspect` 必填且仅允许 `landscape | portrait`（无 `any`，横竖屏各自建策略）；视频库返回派生 `aspect` 并支持 `?aspect=` 筛选；策略选广告弹窗按策略 `aspect` 过滤，保存时硬校验广告视频 `aspect == strategy.aspect`；片尾池保持单索引 `file-ku/video-slices/index.json`，每条 `Clip` 记录 `width / height / aspect`，`choosePoolResource` 按 `strategy.aspect` 过滤选片（无对应方向切片直接报错）；
     - 双重门禁：人工建任务选素材与定时/立即选材均按 `strategy.aspect` 过滤（主拦截）；Worker 执行 `InspectMedia` 探测真实 `DisplayWidth / DisplayHeight` 后、启动 FFmpeg 前执行 3 行兜底校验，不匹配立即终态返回 `aspect_mismatch`（0 秒渲染浪费）。

3. **三层合成执行架构与模板配置层级**：

```text
internal/
├── infra/media/                      # 层1：跨模块纯媒体工具（ffprobe.go + aspect.go）
└── modules/production/
    ├── service/                      # 业务层：策略/任务/权限/状态机/多封面落库（禁止拼 FFmpeg）
    ├── compose/                      # 运行层：Runner 执行、CAS 缓存、首尾关键帧轻校验、多帧抽取
    └── executor/
        ├── registry.go               # 唯一模板注册入口（code + version -> 模板实例）
        ├── contracts.go              # 通用契约（Executor / Plan / MediaInput / RenderResult）
        ├── graph/                    # 层2：6 块可复用 FFmpeg 渲染积木
        │   ├── canvas.go             # 画布计算 + 3 种填充（FitExactScale / FitContainPad / FitBlurFill）
        │   ├── compose.go            # 画中画+1帧静态阴影 / 音轨归一化 / 多段拼接与转场
        │   └── encode.go             # EncodeProfile 编码预设与命令行组装
        └── templates/                # 层3：1 模板 = 1 独立目录
            └── ad_pip_ending/        # 现行模板（Schema + timeline + 调用 graph.* 编排）
```

   - **配置层级（`config/compose/templates.toml`）**：采用两层结构——顶层 `[render_defaults]`（全局共享编码参数：`fps / crf / preset / filter_threads`）与各模板 `[templates.<code>]` 下的两个平级分组 **`render`**（技术渲染视觉细节，研发维护，可覆写编码默认值）和 **`params`**（运营表单业务默认值，不含已删除的 `start_seconds / end_seconds` 与无效 `width / height`）。`config.go` 通过 `RenderDefaults + map[string]TemplateDefaults` 动态加载，新增模板无需改写 `config.go`。

4. **Schema 参数类型与资产引用协议**：
   - Schema 通过显式字段属性声明交互形态与校验规则（严禁按 `format: "uri"` 一刀切误判为视频）：

| Schema 声明 | 存储值类型 | 前端渲染组件 | 服务端写校验 & Worker 读取方式 |
| :--- | :--- | :--- | :--- |
| `type: "integer"`, `resource_type: "video"` | 整型 `file_id` | 视频库选择器（零手填 ID，按策略 `aspect` 自动过滤，支持搜索、时长/分辨率/画幅展示与预览，无上传按钮） | 策略写事务内 `files.LockAvailable(tx, ids)` 并校验属于 `video_asset`、符合权限且 `aspect == strategy.aspect`；Worker 按 `ResourceRequest.FileID` 走 `files.ReadSavedReference` 私有读 OSS + 本地 CAS 缓存 |
| `type: "integer"`, `resource_type: "image"`（预留） | 整型 `file_id` | 图片库选择器 | 校验属于 `image_asset`；Worker 按 `FileID` 私有读 OSS + CAS |
| `type: "string"`, `format: "uri"`（无 `resource_type`） | HTTPS URL 字符串 | 普通 URL 文本输入框 | 限制公网 HTTPS、跳转与体积，供非托管外部资源按需使用 |
| `number` / `integer` / `boolean` | 数值 / 布尔 | 数字框 / 开关 | 按 `minimum` / `maximum` / `editable` / `maximum_from_strategy` 校验 |

   - 策略读取与任务详情返回只读 `video_assets` 摘要映射（`file_id -> {id, name, filename, duration, width, height, aspect, size_bytes, resource_path}`），**禁止暴露短期签名 URL**；视频播放经由永久路由 `/api/v1/file-resources/<token>` 按需 307 签发。
   - 全局文件删除保护（`internal/bootstrap/routes.go` `ConfigureFileReferences()`）接入 `productionservice.CheckStrategyFileReferences`，策略引用中的视频禁止在视频库或文件管理删除：

```mermaid
sequenceDiagram
    participant Strategy as 策略保存 / 更新
    participant Delete as 视频库 / 图片库删除
    participant DB as MySQL（operations_files 行锁）
    participant OSS as 对象存储

    par 并发互斥（基于 operations_files FOR UPDATE）
        Strategy->>DB: BEGIN -> LockAvailable(file_ids) -> 校验 video_asset 与 aspect -> 写 compose_strategies -> COMMIT
    and
        Delete->>DB: BEGIN -> LockAvailable(file_id) -> 全量引用检查（含 compose_strategies）
        alt 被策略或下游业务引用
            DB-->>Delete: ROLLBACK + 409 ErrInUse
        else 无任何引用
            Delete->>DB: 删 video_asset / image_asset + 标 operations_files.deleted_at -> COMMIT（短事务释放锁）
            Delete->>OSS: Remove(原对象 + 缩略图)
            Delete->>DB: 硬删 operations_files 行
        end
    end
```

5. **策略多组成片与选材调度**：
   - 策略保存团队、类目、有效负责人、模板版本、成片设置数组（`output_settings_json`，每组含稳定 key、名称、适用平台、份数和完整参数默认值）、选材规则、执行方式和额度；不建设置子表或策略版本表。
   - 策略状态 `enabled | disabled`，执行方式 `manual | scheduled`；手动只校验每次素材上限，定时校验每次与每日上限；定时的立即执行共用每日额度但不移动下一计划时间。人工选材创建不计策略额度。
   - 选材先应用全部排除，再按优先级选入；`all | any` 的缺失指标不补零，只有已知谓词足以定论时可短路，否则记录缺失原因。策略执行跳过本策略任何任务历史；人工明确新制作不受该永久拦截。

### 3.4 任务、批次、尝试与执行记录

`compose_task` 是 Worker 最小执行单位：一条素材、一组成片设置的一份产出。任务保存创建人、负责人、团队／类目、执行来源、素材、可空个人关系、策略及最终不可变快照，状态仍为 `pending | running | success | failed | cancelled`，保留租约、领取代次、阶段、错误与输出关联。

转组或策略变更不改写任务和成片的归属快照，未知历史负责人不以创建人补填。

`compose_task_batches` 仅组织同次创建任务，不替代任务执行和恢复。最小事实：ID、名称、团队／类目／负责人、策略、触发来源、创建人、整次请求幂等键及请求摘要、必要创建配置快照、创建时间。批次有实际任务才存在；受理／拒绝结果与后续任务执行结果分开。

任务扩展 `batch_id`、成片设置稳定 key／名称／平台快照、份序号。组数、顺序、名称、适用平台与份数继承策略，只有模板显式开放的参数可在创建时覆盖。任务数按每条素材展开各组份数，适用平台数不参与乘算。创建时冻结负责人、模板代码及版本和最终配置。唯一性为 `(batch_id, material_id, setting_key, copy_index)`；整次重放同键同内容返回既有结果，同键异内容拒绝。人工再次制作创建新批次及新任务；重试保留原任务、批次和配置，历史尝试不删。

触发来源区分人工创建、立即执行、定时执行，与策略执行方式、attempt 的自动／人工恢复来源分开。提供方契约与共享页面统一使用 `manual | immediate | scheduled`，分别表示人工创建、立即执行和定时执行；与策略 `manual | scheduled` 两种执行方式分开。

`compose_schedule_runs` 保存一次策略选材／创建结果及可空 `batch_id`；零任务记录不建批次，人工创建不伪造成策略运行。统一分页查询，按 ID 关联批次，不按 `schedule_slot` 猜身份。

`compose_task_attempts` 保留逐次步骤与错误；每次 attempt 至多一次的人工核实人、依据、时间已并入此记录，独立核实表已迁移删除。核实是受保护的处置事件，不建审批产品；记录随执行历史返回，普通运营不取得核实依据，写入权限、两项确认、审计与恢复事务不因合表放宽。

批次进度从授权范围内全部任务聚合，结束率与成功率分开；局部任务筛选不改全批统计。阶段常量百分比不是逐帧合成进度，不能假装 0／1 已完成。

### 3.5 `composite_output`

仅保存校验通过的成功产出，继承任务负责人；关联素材、可空个人关系、任务与策略创建时快照。补齐可供显示的视频文件名、时长、宽高、大小、Hash 与对象键；未知信息不推算，名称、参数和平台不能从当前策略反推。

`composite_outputs.name` 与 `file_name` 为资产字段，在成功提交事务内写入；名称在首次成功提交时由素材标题与已冻结任务组名生成，此后不随素材改名变化，视频文件名经过路径／控制字符清理并保留实际扩展名。旧记录未知时保持空值，不推造历史。`media_json` 只存真实输出探测的时长、宽高等媒体参数，大小与 Hash 沿用上传校验事实。任务、批次、组、平台及模板参数通过已冻结任务关联读取，不重复建立资产配置表。

生产 Worker 在成片输出校验通过后、趁本地成片仍在磁盘时（< 0.6 秒，零额外下载），同步准备**多候选封面**（不再二选一）：① 保留**原素材封面**（`origin_type = output_material_cover`）；② 按 `execution_timeline` 避开广告与片尾片段，从正片前段 25% 及后段 30%、70%（无时间线时回退 10%/45%/80%）自动抽取 **3 张正片截帧**（`origin_type = output_auto_frame`）。所有候选 PNG 均经文件服务登记，负责人继承成片负责人（未分配时为创建人），文件元信息保留成片 ID、视频 SHA256 与图像来源。`composite_outputs.media_json` 记录 `aspect`、`thumbnail_file_id`（默认指向原素材封面，原封面失败时由第 1 张正片截帧自动顺位）及 `cover_candidates`（`[{file_id, origin, frame_ms}]`）。成功事务锁定全部候选文件后写入引用，`output_reference.go` 与成片清理同步保护/回收 `cover_candidates` 中的全部 `file_id`。列表/详情及发布选片在现有授权内返回默认 `thumbnail` 及完整 `cover_candidates` 摘要（含文件 ID、来源、截帧毫秒数、授权访问路径与宽高）。此能力不新增任务表或图片历史表。

再次制作复用 `POST /compose-tasks`，可选 `source_output_id` 与普通 `material_ids/items/config_override` 互斥。服务器从受权源成片与原任务读取原素材、原组稳定 key／名称／平台、原模板版本及最终参数，固定只生成该组一份；客户端不能提交替代的固定参数。仅原版本 Schema 的开放参数可覆盖。原策略须仍启用、原负责人仍有效并匹配策略与原团队／类目，且原模板版本已部署可用；任一缺失明确拒绝，不切换到当前默认组或新负责人。历史无完整快照或无负责人时引导普通新建，不猜补。源成片文件丢失不妨碍利用可获取原素材再制作。

`source_output_id` 纳入整次请求摘要；重放优先返回已保存受理结果，新命令才重新核验当前授权、原负责人关系与输入可获取性。批次保留源成片／原任务关联供追溯，不建立第二套创建接口或新表。

“成片批次”按 `material_id` 聚合实际成片，**不建表**；先授权，再聚合、计数、排序和分页。查询通过精确 `material_id`／`batch_id` 关联，不能用混合搜索替代。

视频可用性、当前用户与设备的传输状态、逐平台发布安排分开投影。不存在成片全局 `downloaded` 布尔值，历史下载不证明当前文件仍在。成片成功提交时在同一事务记录视频可用和校验时间。列表、按素材聚合和状态筛选直接读取最近一次记录。预览、下载和发布获取成片地址前执行 `Stat`，确认存在或缺失时回写状态和校验时间，临时存储错误保留上次结论。文件状态变化不改变原合成任务的成功事实。发布已安排／已发布必须来自发布领域真实任务与结果，现有单个全局发布字段不能充当逐平台依据；本轮无归档产品入口。

### 3.6 `file_transfer_task`

统一承载原素材与成片传输：

| 维度 | 取值 |
| --- | --- |
| `asset_type` | `material`、`composite_output` |
| `purpose` | `compose_input_prepare`、`user_download` |
| `execution_scope` | `cloud`、`local_agent` |
| `status` | `pending`、`running`、`success`、`failed`、`cancelled` |

进度字段包括总字节、完成字节、瞬时/平滑速度、预计剩余秒数、尝试次数和错误。正式业务表不保存本机绝对路径；Local Agent 按租约 `category_name` 命名文件，字段缺失时兼容旧 `game_name`；本地路径由 Local Agent / Desktop 在本机可信存储中管理，Cloud 只保存请求用户、领取审计、文件名和完成事实。

## 4. 进程模型

### 4.1 HTTP Server

`cmd/server` 负责：

- 权限与参数校验；
- `material_usage`、`compose_strategy`、`compose_task`、`file_transfer_task` 查询和命令；
- 返回任务事实和签发受控下载信息。

HTTP 请求创建任务后立即返回，不等待下载或 FFmpeg 完成。

### 4.2 Compose Scheduler 与统一创建服务

独立 Scheduler 只读取到期启用策略并调用生产创建服务，不下载、不调用 FFmpeg。到期调度、立即执行与人工创建共享配置展开和快照校验，但分别执行其选材、防重和额度规则，不能复用同一永久素材锁。

创建服务：核验权限与负责人 → 校验输入／规则 → 按素材确定受理集合 → 按组和份数展开 → 幂等建立批次／任务／结果。策略与每日额度在事务内同步校验并扣计实际受理素材，不能按展开后的任务数计。单项创建失败要说明实际产出与计额结果，不把部分创建标为全成功。定时执行使用稳定周期键；展开唯一键另含组与份序号。

立即执行预览是只读服务，与真实命令共用候选判定：先检查同策略未完成任务，再返回选材依据、实际读数、数量及额度。不创建个人关系、准备任务、预览表或长时间额度锁。确认时重新核验未完成状态、配置、素材与额度；实质变化返回新预览供确认，不静默换素材／配置。创建中的同策略并发由事务和幂等保护；不将此入口规则擅自扩展为定时重叠政策。

历史数据没有批次时保持无批次关联，可追原任务，不按名称、时间或虚构“历史批次 ID”补造。尚未上线可重建开发数据库；保留的开发数据须有明确迁移，删除建表代码不等于已迁移。

### 4.3 Compose Worker

独立 `cmd/compose-worker`，核心循环：

```text
原子领取 pending / 可恢复任务
→ 创建租约
→ 确认输入对象可用（ready + Stat）；否则按 §5.6 自愈或等待 Cloud 文件准备任务
→ 准备隔离工作目录
→ 执行 FFprobe 输入校验与画幅方向（aspect）兜底匹配校验（不匹配直接终态 aspect_mismatch）
→ 执行 FFmpeg（通过 executor/graph 积木组装）
→ FFprobe 流/时长校验 + 首帧及尾前 1 秒关键帧轻解码抽检（< 0.2s，不做整片空跑解码）
→ 预留成片 ID，向正式位置上传不可变内容（Content-MD5）
→ 核对对象大小、生成多候选封面（原素材封面 + 3 张正片代表帧）
→ 在同一事务锁定全部候选封面文件并提交 composite_output 与 compose_task = success
→ 清理临时文件
```

Worker 不直接处理 HTTP，不跨模块写其他业务表；通过生产模块 Service 和 Repository 完成事务。

### 4.4 File Transfer Worker

Cloud 侧处理 `execution_scope=cloud` 的输入准备；Local Agent 处理 `execution_scope=local_agent` 的用户下载。

若 Cloud 输入准备与 Compose Worker 共进程，仍必须通过 `file_transfer_task` 状态边界协作，不允许在 Scheduler 调用栈内下载。只有观测到传输成功并把 `material.video_status` 投影为 `ready` 后，合成任务才能进入 FFmpeg 阶段。

输入准备的重试边界：平台地址解析或下载失败（`codeDetailFailed`、`codeFetchFailed`）时，同一任务内重新解析地址并再下载一次，只重试一次；`codeAddressMissing`、租约丢失、探测/暂存/提交/写 `ready` 失败不重试。上下文取消不写终态，任务留给租约到期后的重新领取。

失败写入顺序为 `FailTask`（带 worker/attempt 守卫）→ `MarkVideoFailed` → `FailDependents`；`FailTask` 未生效时不得写素材状态或等待者，避免旧进程覆盖新进程结果。`FailDependents` 失败由周期对账兜底。

用户下载在对象确认丢失且素材有 `source_url` 时，创建 `purpose=user_download` 的本地传输任务，并以 `dependency_task_id` 指向一次 Cloud 准备；下载任务保持 `pending` 直到准备成功。Cloud 不中转文件字节，只在准备完成后签发对象下载信息。

原素材对象确认缺失且无源链接可重新准备时，下载请求返回 409。预览遇到对象缺失直接拒绝，不能向用户签发指向缺失对象的地址。

下载按用户、资产与传输代次去重，仅复用仍为 `pending/running` 的请求。终态后的显式下载创建下一代，旧成功事实不改写，也不能证明当前设备仍有文件；不增加设备归属、强制下载接口或本机路径列。创建下载的事务使用 READ COMMITTED，唯一去重键仲裁同代并发，冲突请求可读到已提交的同一任务；其他业务事务隔离级别不变。

## 5. 领取、并发与恢复

### 5.1 原子领取

Repository 用单条条件更新或数据库锁保证：

```text
pending
→ running + worker_id + lease_expires_at + heartbeat_at
```

更新影响行数为 1 才算领取成功。进程内锁不能代替数据库领取。

每次领取递增任务的领取代次（`attempt_count`）；续租、进度、取消确认、失败、成片提交与重排等全部生命周期写入都条件更新到当前代次，旧执行即使复用同一 node_id 也不能覆盖新结果。

### 5.2 并发限制

配置位于 `config/scheduler`，不绑定 App 名称。至少支持：

- Worker 总并发；
- 单任务超时；
- heartbeat 间隔；
- 租约时长；
- 最大重试次数；
- 临时目录容量阈值。

总并发是跨进程的系统上限。当前使用 `compose_worker_capacity` 的单行锁，在同一事务内校验容量、统计占用、领取任务及建立 attempt。占用包括 `running`，以及当前尝试尚未核实的 `execution_uncertain`；尝试记录缺失时保守占用，旧尝试的核实不能释放新尝试。当前初始容量为 2，正式值以部署资源与配置校验为准；配置缺失、非法或与数据库不一致时拒绝启动，不以无限并发降级。磁盘低于阈值暂停领取。

现有 Repository 生命周期接口覆盖领取、续租、结束与恢复，是未来并发实现的内部替换边界，不另建只包装 `max_running` 读取的接口；不新增 HTTP 配置接口、通用锁平台或 Redis 空实现。未来 Redis 适配须原子申请唯一名额令牌、续期、按持有者释放；数据库领取失败补偿释放，任务代次守卫与提交仍在 MySQL。TTL 过期不证明旧 FFmpeg 已停止，Redis 不可用时停止新领取，不自动切回另一套同时生效的控制。

Redis 服务部署后仍需实现适配、验证崩溃／过期／数据丢失和切换全部 Worker，不能只配地址即替换。短期停 Worker 切换，避免双实现并行；完成替换后再删除容量表。

### 5.3 Heartbeat 与租约

Worker 在运行期间周期续租。恢复扫描只处理 `running` 且租约已过期的任务：租约失效不证明旧执行已停止，因此不自动重排，也不做部分输出的完成或清理判断，而是按错误码 `execution_uncertain` 记为失败事实，留给人工处置，不启动第二个 FFmpeg。

`execution_uncertain` 保留原尝试与错误事实。同团队高级运营或管理员核实旧 FFmpeg 已停止且未提交成片、填写核对依据后，可从任务详情发起受保护的同任务人工重试；原 attempt 的核实字段、审计及重新排队在单事务中写入，同时建立下一次待执行记录；其 `started_at` 仅在后续真实领取时填写，未领取不计为已执行。存储已存在成片、状态变化、重复处置或无法核实时，仍维持失败待处置。普通运营在可见范围内仍不能提交核对，跨团队高级运营按不可见处理。界面展示核对人声明及脱敏的阶段、时间、错误类别，不将声明表述为系统自动核实。

### 5.4 超时和取消

取消 `pending` 任务可直接改为 `cancelled`。取消 `running` 任务先写取消请求，Worker 向 FFmpeg 发送受控终止并等待退出；只有进程已退出、临时文件已处置后才确认 `cancelled`。

任务超时使用同一终止流程，不能只改数据库状态而遗留 FFmpeg 进程。

### 5.5 重试

- 网络抖动、临时对象存储错误及已经确认旧执行结束的 Worker 失败：允许在上限内退避重试；单凭租约到期无法确认旧执行结束，仍按 §5.3 隔离；
- 输入不存在、模板参数非法、不支持的编码器：业务失败，不自动重试；
- 修改策略或参数后重做：创建新的 `compose_task`，不覆盖旧任务；
- 所有重试保留尝试次数、上次错误和时间。普通人工重试沿用当前完整 3 次自动容错配额，即 `max_attempts = attempt_count + 3`，编号不回退；原错误保留在旧 attempt 中，当前任务摘要按重排规则更新。

可重试任务将下一次领取时间持久化在 `compose_task.next_attempt_at`，所有 Worker 只领取到期任务；退避按尝试次数从 30 秒倍增，封顶 15 分钟。达到最大尝试次数后明确失败，不留下永远不可领取的 `pending`。

普通人工重试继续拒绝 `execution_uncertain`；高级运营／管理员的人工核对使用单独的受保护入口，不改变自动重试分类。任务和尝试记录的 API 错误文本仅返回固定类别摘要，不返回原始 FFmpeg 命令、路径、凭据或签名地址。任务 API 的参数快照对读者隐藏引导视频下载地址，数据库内的执行快照保持原值供 Worker 使用。

### 5.6 合成输入自愈

2026-10-22 走查中，任务 319/320/321 的输入素材 154/160/159 虽有 `ready` 投影和对象键，实际对象已缺失。Worker 因此在使用前核实对象，按本次领取处理缺失。

每次任务领取创建一份只属于该次领取的 `ComposeInputGate{PrepareRequested, PrepareObserved, RequestedKey}`，在本次领取的所有 `waiting_input` 轮询间复用；人工重试产生新领取，得到新的一份，因此每次领取最多自愈一次。

| 素材状态 | 闸门 | 动作 | 结果 |
| --- | --- | --- | --- |
| ready + key，Stat OK | 任意 | 预签名并下载 | 继续合成 |
| ready + key，Stat 404 | 未请求 | 请求准备 + `MarkVideoRepreparing` | `waiting_input` |
| ready + key，Stat 404 | 已请求未观测 | 不重复请求 | `waiting_input` |
| ready + key，Stat 404 | 已请求且已观测 | 一次自愈后仍缺失 | 终态 `input_missing` |
| failed / not_downloaded | 未请求 | 请求准备 + `MarkVideoPreparing` | `waiting_input` |
| failed / not_downloaded | 已请求且已观测 | 准备结束仍未产出 | 终态 `input_invalid` |
| failed / not_downloaded | 已请求未观测 | 排队或未落地 | `waiting_input`（任务超时兜底） |
| downloading | 任意 | 去重确保准备；记已观测 | `waiting_input` |
| ready + 空 key | 未请求 | 请求准备 + `MarkVideoPreparing` | `waiting_input` |
| ready + 空 key | 已请求且已观测 | 仍未补全 | 终态 `input_invalid` |
| 其他状态 / 素材不存在 | 任意 | — | 终态 `input_invalid` / `input_missing` |

需要重新准备但 `source_url` 为空时，不创建必然失败的准备任务：ready 但对象缺失立即终态 `input_missing`，其他未就绪状态立即终态 `input_invalid`。`Stat` 报非 404 存储错误按 `storage_error` 失败，不触发准备。

等待中的任务保持 `running` + 阶段 `waiting_input`，页面文案为“等待素材准备”；不改回 `pending`。

### 5.7 准备完成与下载任务插入的竞态

准备任务成功与用户下载任务插入之间存在一个时间窗：下载行插入时可能错过“把文件事实交给等待者”的一步，导致行永远停在 `pending`。两条兜底：

- 下载行插入后立即尝试 `AttachCompletedDependency`：仅当依赖已完成且 key、大小、完整性 hash 齐全时，复制事实并清空 `dependency_task_id`；
- 周期对账对同一 join 做批量版本 `ReconcileCompletedDependencies`，计为独立计数。

`file_transfer_task` 完成时写入 `source_object_key`，供上述挂接与后续消费使用。

## 6. FFmpeg 与存储

### 6.1 运行组件

FFmpeg / FFprobe 固定在 Cloud Worker 镜像或受控部署产物：

- 使用绝对路径；
- 启动时检查可执行文件、配置版本及必需编码器；配置 SHA256 pin 时同时核对 Hash，开发配置可不设 pin；
- 当前启动器不单独探测 CPU 架构或 Filter，部署制品须为对应架构并通过实际模板执行验证；
- 版本不兼容时 Worker 健康检查失败，不领取任务；
- 版本、编译信息与许可证进入发布清单。

### 6.2 临时目录

每个任务使用独立目录，目录名只使用内部任务 ID。输入、输出和日志文件名不得直接拼接用户标题。清理规则只删除本任务可再生临时文件，不触碰对象存储正式键或其他任务目录。

### 6.3 对象存储提交与 Worker 资源准备链路

存储凭据仅由 Cloud 持有，桶名与公开域完全由配置驱动（严禁硬编码桶名，生产桶与开发测试桶物理隔离，详见 [OSS 存储与多级缓存工程设计](infra-oss-storage.md)）。持久化引用记录 `s3://<bucket>/<key>`。

```mermaid
flowchart LR
    Task["compose_task 领取"] --> Plan["Executor Plan.Resources()"]
    Plan -->|"FileID > 0（视频库/图片库资产）"| Ref["files.ReadSavedReference(file_id)"]
    Plan -->|"PoolIndexKey（片尾切片池）"| Pool["读取 video-slices/index.json\n按 strategy.aspect 与种子选片"]
    Ref --> CAS{"命中本地 20GB BlobCache\n(sha256 + size)?"}
    Pool --> CAS
    CAS -->|"是"| Link["os.Link() 硬链接进 runDir\n（0 远端下载）"]
    CAS -->|"否"| OSS["私有读 OSS -> 校验 SHA256/Size -> 写入 CAS -> 硬链接"]
    Link --> FFmpeg["FFmpeg 合成 + FFprobe 校验"]
    OSS --> FFmpeg
    FFmpeg --> Upload["Content-MD5 上传正式成片 + 提交事务"]
```

成片 ID 在上传前分配，成功记录在校验后与任务成功一并提交。Cloud 将正式位置与 SHA-256 及字节数永久绑定：重放相同内容可复用，不同内容即使并发也必须拒绝；防覆盖由数据库绑定保证。上传完整性由 `Content-MD5` 与 `Stat` 字节数双重校验。任务结束只清理本次可再生临时文件。

### 6.4 运营文件三层模型与配乐切片池

- **三层文件模型**（统一落入 `operations_files`，按配置桶的规范前缀存储，无历史兼容目录）：
  - **图片库（`image_asset`）**：唯一业务图片上传入口；公开直连读取；无引用删除时短事务打 `deleted_at` 围栏并同步物理删除 OSS 原图与缩略图。
  - **视频库（`video_asset`）**：唯一业务视频上传入口（`POST /api/v1/video-library` 原子上传入库，自动将 `ffprobe` 探测的 `duration / width / height / format` 写入 `metadata_json` 并派生统一 `aspect`，支持 `?aspect=` 筛选）；无引用删除时短事务打围栏并同步物理删除 OSS 原视频；受 `compose_strategies` 等全量引用保护。
  - **文件管理（`operations_files`）**：底层全量文件台账（检索、预览、下载、引用保护删除与 OSS 失败重试删除，成片封面来源区分 `output_material_cover` 与 `output_auto_frame`），不再提供重复传图/传视频入口。
- **配乐切片池**：由 Cloud 抖音客户端及 `cmd/slice-video` 工具获取和入库至单索引 `file-ku/video-slices/index.json`（每条 `Clip` 记录 `width / height / aspect`）；日常合成只读索引并按 `strategy.aspect` 与随机种子选用，不启动常驻模型任务。

## 7. API 与 Contract

Cloud 为正式提供方，完整前缀 **`/api/v1` 保留**。最终 Schema、路径参数和错误由 Cloud 的 `contracts/` 定义，Workspace 只维护映射与职责。业务列表使用服务端分页、总数、稳定排序及受权过滤；模板／负责人候选按自身目录合同返回，不冒充全量业务列表。策略分页默认20、最大100；策略页、任务筛选和新建选择器共享远程分页搜索，已选 ID 单独读取完整详情。

### 7.1 当前接口清单

当前有 **36 个 production 接口**；关联的 7 个文件传输接口另计，发布领域不计入。

| 方法与完整路径 | 用途 |
| --- | --- |
| `GET /api/v1/materials` | 团队素材分页及使用投影；可带策略上下文返回该策略任务历史 |
| `GET /api/v1/materials/:material_id` | 素材详情 |
| `GET /api/v1/materials/:material_id/video-url` | 核验后的视频访问 |
| `POST /api/v1/materials/:material_id/usages` | 加入或恢复个人素材；任务选材的受权代办需显式校验目标负责人 |
| `GET /api/v1/my-materials` | 个人工作集分页；代办上下文不扩成通用跨人读取 |
| `DELETE /api/v1/material-usages/:usage_id` | 移出关系 |
| `POST /api/v1/material-usages/:usage_id/restore` | 恢复关系 |
| `POST /api/v1/materials/:material_id/downloads` | 当前用户原素材下载 |
| `GET /api/v1/compose-templates` | 模板目录、指定绑定版本说明与参数定义，包括只读历史版本 |
| `GET /api/v1/compose-operators` | 按团队与类目返回有效负责人候选 |
| `GET /api/v1/compose-strategies` | 策略分页查询 |
| `POST /api/v1/compose-strategies` | 新建策略及多组成片设置 |
| `GET /api/v1/compose-strategies/:strategy_id` | 当前策略详情 |
| `PUT /api/v1/compose-strategies/:strategy_id` | 校验不可变归属后更新配置 |
| `POST /api/v1/compose-strategies/:strategy_id/copy` | 复制为新策略 |
| `PATCH /api/v1/compose-strategies/:strategy_id/status` | 启停策略 |
| `POST /api/v1/compose-strategies/next-run-preview` | 计算下一计划时间，不能充当选材预览 |
| `POST /api/v1/compose-strategies/:strategy_id/execution-preview` | 只读选材、未完成任务检查、预计产量及依据 |
| `POST /api/v1/compose-strategies/:strategy_id/run-now` | 确认后真实创建，重新校验预览与并发 |
| `GET /api/v1/compose-strategies/:strategy_id/runs` | 统一分页／时间／触发筛选的执行记录，返回可空真实批次 ID |
| `GET /api/v1/compose-task-batches` | 人工及策略任务的统一批次分页 |
| `GET /api/v1/compose-task-batches/:batch_id` | 批次主体与全批统计 |
| `GET /api/v1/compose-tasks` | 任务分页，支持精确 batch_id |
| `POST /api/v1/compose-tasks` | 人工创建／再次制作；返回批次及逐项受理结果，重放幂等 |
| `GET /api/v1/compose-tasks/:task_id` | 任务主体、快照与允许动作 |
| `GET /api/v1/compose-tasks/:task_id/attempts` | 分次执行记录；核实事件对受权角色附带依据 |
| `POST /api/v1/compose-tasks/:task_id/retry` | 重试原任务 |
| `POST /api/v1/compose-tasks/:task_id/cancel` | 取消排队任务或请求停止执行 |
| `POST /api/v1/compose-tasks/:task_id/uncertain-review` | 受保护的核实并恢复，不混入普通重试 |
| `POST /api/v1/compose-tasks/batch-retry` | 受权整批或明确所选任务重试 |
| `POST /api/v1/compose-tasks/batch-cancel` | 受权整批或明确所选任务取消 |
| `GET /api/v1/compose-output-materials` | 先授权、按素材 ID 聚合成片并分页 |
| `GET /api/v1/compose-outputs` | 成片分页及素材／批次精确过滤 |
| `GET /api/v1/compose-outputs/:output_id` | 成片与创建时来源、视频及真实发布关联 |
| `GET /api/v1/compose-outputs/:output_id/video-url` | 先核验对象，再签发访问地址 |
| `POST /api/v1/compose-outputs/:output_id/downloads` | 当前用户下载到本机 |

模板读取应精确匹配绑定版本，不因目录只列启用版本而无法查看历史。我的素材、公共素材可复用查询实现，但保留不同业务语义。访问视频与创建本机下载分别承担打开／传输，不能机械合并。按钮能力和原因随现有读取返回，不为每个按钮新增状态查询接口。

### 7.2 读取与受保护处置

策略执行记录统一由分页 `runs` 返回，带可空真实批次 ID；任务步骤与核实事件统一由 `attempts` 返回。没有独立的 runs/history、runs/tasks、material-states 或 uncertain-review GET，也没有成片归档命令。素材的策略历史通过素材查询上下文读取，与“我的使用／团队使用”分别表达。

核实**写**入口独立保留：管理员或同团队高级运营，且仍为结果不明确的旧尝试、无已提交成片、两项确认成立、依据有效时才能恢复。合并读取及合表不放宽条件，普通运营不取得核实依据。

### 7.3 批量与跨端合同

批量重试／取消的批次范围与所选 ID 必须二选一；服务端固定并重新核验实际操作集合，逐项返回受理、跳过及失败。运行中取消返回请求已受理，不提前返回已取消；不因前端只加载一页漏掉整批剩余任务。再制作复用创建接口，无独立 regenerate API 或另一套批次写 API。

Cloud Web 与 Desktop 共用业务源码、同一能力投影；Local Agent 只领取本机传输任务并上报进度／Hash，不取得合成参数和 FFmpeg 控制权。关联接口维持：

- `GET /api/v1/file-transfer-tasks`
- `POST /api/v1/file-transfer-tasks/:task_id/cancel`
- `POST /api/v1/file-transfer-tasks/:task_id/hide`
- `POST /api/v1/cloud-agent/file-transfer-tasks/claim`
- `POST /api/v1/cloud-agent/file-transfer-tasks/:task_id/heartbeat`
- `POST /api/v1/cloud-agent/file-transfer-tasks/:task_id/progress`
- `POST /api/v1/cloud-agent/file-transfer-tasks/:task_id/complete`

## 8. 安全与可观测性

- 对象存储凭据只在 Cloud 受控配置中；Local Agent 使用受会话有效期约束的最小范围下载授权；
- 日志包含 `trace_id`、`request_id`、`module`、任务 ID 和 Worker ID，不记录凭据或完整签名 URL；
- 生产指标至少包括队列长度、领取延迟、执行时长、成功率、重试率、超时数、FFmpeg 退出码分布、临时磁盘与对象存储失败；
- 审计记录策略启停、人工创建/取消/重试和下载任务创建；
- 角色和团队可见范围见[PRD 第五章 §5.10](../../product/modules/prd-03-production.md#510-权限与验收要求)，个人工作集与受权代选材见 [§3.2](#32-material_usage)。

## 9. 配置与本地运行

Cloud 从 runtime home 下的 `config/` 加载配置；发布配置由既有打包流程提供。`config/scheduler/compose.toml` 管理 Compose Worker 节点、并发、磁盘阈值、租约、心跳、超时与轮询；`config/scheduler/scheduler.toml` 管理调度周期。媒体二进制和对象存储使用现有媒体／存储配置，不创建第二套容量来源。

Workspace `bin/control.sh` / `scripts/dev/local_env.py` 是统一环境入口：管理 Cloud、文件准备 Worker、Compose Worker、Compose Scheduler、Web、Desktop 开发页面及 Agent，使用固定开发数据库；Scheduler 纳入 PID、停止与新鲜度检查，发现挖掘的 Discovery Scheduler 仍不自动启动。Agent 使用正式 `wt_media_agent.local_main`，并通过受支持配置启用文件传输循环；仅启动 Local API 健康服务不能代替执行器。正式 Desktop 使用其自身 Sidecar 与凭证交接。

来源平台仅抖音；成片目标为 B站、百度、小红书。目标枚举不等于已具备发布执行能力，发布任务、账号与结果继续由发布领域承接。



## 12. 当前数据库模型

### 12.1 表清单

内容生产关联 **12 张业务表**，不含用户、团队、类目、账号及审计等共享表。

| 表 | 作用 |
| --- | --- |
| `source_contents` | 上游来源内容与原始指标 |
| `materials` | 团队正式素材、准备状态和输入对象事实 |
| `material_usages` | 个人素材工作集；移出保留制作历史 |
| `compose_templates` | 按 code/version 发布的固定能力和参数 Schema |
| `compose_strategies` | 负责人、模板、成片设置 JSON、规则、计划和额度 |
| `compose_task_batches` | 一次真实创建命令的身份、幂等摘要和必要快照 |
| `compose_tasks` | 单素材、单组、单份的任务与最终参数、领取租约 |
| `composite_outputs` | 校验通过的成片、名称、媒体与对象事实 |
| `compose_schedule_runs` | 一次策略选材及创建结果，零任务也保留原因 |
| `compose_task_attempts` | 逐次执行步骤、错误、核实和暂存清理记录 |
| `compose_worker_capacity` | MySQL 跨进程并发准入的单行锁 |
| `file_transfer_tasks` | 统一 Cloud 输入准备与 Local Agent 本机下载 |

成片设置、按素材聚合的成片批次、使用统计、预览和批次进度均不建表。`compose_uncertain_reviews` 已合并删除；不新建 Redis 占位表或发布领域数据表。

### 12.2 辅助事实字段与必要性

| 表 | 实际字段 | 保留原因 |
| --- | --- | --- |
| `compose_schedule_runs` | `run_key`（主键）、`compose_strategy_id`、`trigger_type`、`schedule_slot`、`candidate_count`、`created_count`、`skipped_json`、`created_at`、可空 `batch_id`、`request_hash` | 解释策略为什么创建或没有创建任务；不是任务最终结果，也不覆盖人工批次 |
| `compose_task_attempts` | `id`、`task_id`、`attempt`、`source`、`started_at`、`finished_at`、`outcome`、`stage`、`error_code`、`error_message`、`steps_json`、`staging_cleaned_at`、`created_at`、`updated_at`；可空 `uncertain_review_actor_id`、`uncertain_review_evidence`、`uncertain_reviewed_at` | 重试不覆盖旧事实；核实归原尝试，没有额外审批生命周期 |
| `compose_worker_capacity` | `id`（固定1）、`max_running`、`updated_at` | 多 Worker 原子领取必须有实际协调；未来 Redis 完整适配后可删除，当前不能用进程内计数代替 |

核实的两项确认是写入门禁，不存冗余布尔列；依据20–2000字且禁止 URL，读取和写入保持原有管理权限。Redis 替换涉及全生命周期与失效处理，见 §5.2，部署 Redis 服务本身不会切换实现。
