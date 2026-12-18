# M4-M5 Cloud 内容生产工程设计

> 产品基线：[PRD 第五章](../../product/modules/prd-03-production.md)。
> 存储与多级缓存底座见 [OSS 存储与多级缓存工程设计](infra-oss-storage.md)；OpenAPI 与 Schema 由 Cloud `contracts/` 维护；具体迭代实施记录归 Delivery。

---

## 1. 服务分层架构

M4 人工生产与 M5 自动生产共享同一套 Go + Hertz 模块化单体、MySQL、对象存储与独立 Worker/Scheduler 进程（不引入微服务、MQ 或工作流引擎），整体自上而下分为五层：

```mermaid
flowchart TD
    subgraph L1["1. 表现与端侧层"]
        Web["Cloud Web / Desktop WebView (共源 web/src/)"]
        Agent["Local Agent / Desktop (仅本机下载与文件核验)"]
    end

    subgraph L2["2. 接口与调度控制层"]
        API["cmd/server (HTTP /api/v1 · 鉴权 · 投影查询 · 业务命令)"]
        Sched["cmd/compose-scheduler (定时策略到期扫描)"]
    end

    subgraph L3["3. 生产领域服务层"]
        Svc["internal/modules/production/service (策略 · 批次/任务编排 · 成片 · 权限)"]
        FileSvc["文件与传输领域 (operations_files · file_transfer_task)"]
    end

    subgraph L4["4. 异步执行与媒体渲染层"]
        Worker["cmd/compose-worker (compose/ Runner + CAS · executor/ 模板与渲染积木)"]
        FTW["File Transfer Worker (云端源片懒加载准备)"]
    end

    subgraph L5["5. 基础设施层"]
        Media["internal/infra/media (aspect 画幅基准 · ffprobe)"]
        Storage["internal/infra/storage (OSS 不可变上传 · 20GB 本地 CAS)"]
        DB[("MySQL (12 张生产域业务表)")]
    end

    Web --> API
    Agent <--> API
    API --> Svc
    API --> FileSvc
    Sched --> Svc
    Svc --> DB
    FileSvc --> DB
    Worker --> Svc
    Worker --> Media
    Worker --> Storage
    FTW --> FileSvc
    FTW --> Storage
    Agent <--> Storage
```

| 边界维度 | Cloud 职责 | Desktop / Local Agent 职责 |
| :--- | :--- | :--- |
| **业务与调度** | 唯一事实源（`cmd/server` + `cmd/compose-scheduler`） | 只消费合同，不创建正式合成任务 |
| **合成与源片准备** | `Compose Worker`（FFmpeg）+ `File Transfer Worker` | 禁止运行 FFmpeg |
| **对象存储与凭据** | 唯一持有桶凭据；负责不可变上传、引用保护与清理 | 不持有凭据，仅凭短期授权下载 |
| **本机文件** | 保存 `file_transfer_task` 传输事实，不存本机绝对路径 | 写本机文件、回报进度/Hash、核验与打开目录 |

---

## 2. 领域模型总览（按产品功能域划分）

依据产品能力将内容生产拆为 **4 个内聚板块**，共承载 **12 张业务表**（不含用户、团队、类目、账号及审计共享表）：

```mermaid
erDiagram
    source_contents ||--o{ materials : "转正式素材"
    materials ||--o{ material_usages : "加入我的素材"
    compose_templates ||--o{ compose_strategies : "绑定模板版本"
    compose_strategies ||--o{ compose_schedule_runs : "策略选材记录"
    compose_strategies ||--o{ compose_task_batches : "创建批次"
    compose_schedule_runs }o--o| compose_task_batches : "关联真实批次"
    compose_task_batches ||--|{ compose_tasks : "按素材x组x份展开"
    materials ||--o{ compose_tasks : "生产输入"
    compose_tasks ||--o{ compose_task_attempts : "逐次执行与日志"
    compose_tasks ||--o| composite_outputs : "校验通过产出成片"
    materials ||--o{ file_transfer_tasks : "源片准备 / 本机下载"
    composite_outputs ||--o{ file_transfer_tasks : "成片本机下载"
```

| 产品功能板块 | 核心业务模型（表） | 板块职责 |
| :--- | :--- | :--- |
| **一、素材与个人工作集** | `source_contents`、`materials`、`material_usages` | 团队正式素材、云端源片准备投影、个人工作集与使用统计 |
| **二、合成策略与模板** | `compose_templates`、`compose_strategies`、`compose_schedule_runs` | 画幅分流、Schema 驱动模板、多组成片设置、选材与自动调度 |
| **三、合成任务与执行** | `compose_task_batches`、`compose_tasks`、`compose_task_attempts`、`compose_worker_capacity` | 统一创建幂等、跨进程并发领取、FFmpeg 渲染进度与脱敏日志 |
| **四、成片与文件传输** | `composite_outputs`、`file_transfer_tasks` | 正式成片与 4 候选封面、再次制作、云端准备与本机下载传输 |

---

## 3. 分板块详细设计

### 3.1 素材与个人工作集板块

- **源片懒加载与 `video_status` 投影**：`materials.video_status`（`not_downloaded | downloading | ready | failed`）仅为状态投影，消费前须核验远端对象存在；确认缺失且有源页地址时经 CAS 安全回退重新准备，防止覆盖并发刚落盘的新对象。
- <a id="32-material_usage"></a>**个人工作集与权限边界**：`material_usages` 约束同一用户与素材至多一条有效关系，移出保留历史任务与成片。管理角色代选材经受权写入任务负责人工作集，但**本机下载严格校验当前下载人本人的有效关系**。
- **实时使用投影**：「我的使用」「团队使用」由成功 `composite_outputs` 实时聚合，不回写冗余字段；普通运营服务端只返回团队计数不返回使用人姓名。

### 3.2 合成策略与可扩展模板板块

- **统一画幅基准（`aspect`）**：前后端唯一使用 `aspect`（`landscape | portrait | square`），由 `internal/infra/media` 与 `web/src/shared/utils/mediaAspect.js` 唯一定义；策略 `aspect` 必填且限 `landscape | portrait`，全链路（内容池 → 视频库/片尾池单索引 `file-ku/video-slices/index.json` → 策略 → 选素材 → Worker 渲染前校验）强隔离。
- **合成执行器三层代码结构**：

```text
internal/
├── infra/media/                      # 层1：跨模块纯媒体工具（ffprobe + aspect）
└── modules/production/
    ├── service/                      # 业务层：策略/任务/批次/权限/成片落库（禁止拼 FFmpeg）
    ├── compose/                      # 运行层：Runner、进度解析、CAS、关键帧轻校验、多帧抽取
    └── executor/
        ├── registry.go               # 唯一模板注册入口（code + version -> Executor）
        ├── contracts.go              # 通用契约（Executor / Plan / MediaInput / RenderResult）
        ├── graph/                    # 层2：可复用 FFmpeg 渲染积木（画布 / 画中画 / 编码）
        └── templates/                # 层3：1 模板 = 1 独立目录（如 ad_pip_ending/）
```

- **动态配置与资产防删围栏**：`config/compose/templates.toml` 按 `[render_defaults]` + `[templates.<code>.{render,params}]` 动态加载；Schema 通过 `resource_type: "video" | "image"` 关联整型 `file_id`，读取经永久资源路由 307 播控。策略写事务与资产删除共享 `operations_files FOR UPDATE` 互斥：

```mermaid
sequenceDiagram
    participant Strategy as 策略保存 / 更新
    participant Delete as 视频库 / 图片库删除
    participant DB as MySQL (operations_files 行锁)
    participant OSS as 对象存储

    par 并发互斥 (FOR UPDATE)
        Strategy->>DB: BEGIN -> LockAvailable -> 校验资产与 aspect -> 写策略 -> COMMIT
    and
        Delete->>DB: BEGIN -> LockAvailable -> 全量引用检查 (含策略)
        alt 存在引用
            DB-->>Delete: ROLLBACK + 409 ErrInUse
        else 无引用
            Delete->>DB: 删业务资产 + 标 deleted_at -> COMMIT (释放行锁)
            Delete->>OSS: Remove(原对象 + 缩略图)
            Delete->>DB: 硬删 operations_files
        end
    end
```

- **选材与调度**：人工（`manual`）、立即（`immediate`）、定时（`scheduled`）共享展开与快照校验，分别执行防重与额度规则（立即执行提供只读预览，确认重验幂等提交；无命中时记录 `compose_schedule_runs` 不建空批次）。

### 3.3 合成任务与云端执行板块

- **批次与三层自动命名**：按 `(batch_id, material_id, setting_key, copy_index)` 唯一展开并带请求幂等键；批次 6 态纯由子任务统计实时推导（零存储列）；批次名 `<策略名> YYYYMMDD-HHmm`、任务名取清洗后纯素材标题、成片名按单组纯标题 / 多组 `标题（设置名）` 固化。
- **Compose Worker 单次尝试生命周期与实时进度**：

```mermaid
stateDiagram-v2
    [*] --> Claimed : 跨进程单行锁原子领取 (attempt_count + 1)
    Claimed --> Prepare : 0%~20% 输入核验 / 最多自愈1次 / 拉取 CAS 资源
    Prepare --> AspectCheck : 校验真实显示画幅
    AspectCheck --> FailedTerminal : 画幅不符 (aspect_mismatch, 0s 渲染)
    AspectCheck --> Cutting : 20%~85% FFmpeg 流式上报进度
    Cutting --> Verify : FFprobe + 首尾关键帧轻抽检
    Verify --> Save : 85%~100% 不可变上传 (含分片进度) + 4 候选封面
    Save --> Success : 单事务锁封面提交 composite_output
    Prepare --> Cancelled : cancel_requested (终止清理)
    Cutting --> Cancelled : cancel_requested (停 FFmpeg 清理)
    Cutting --> FailedRetry : 租约过期 (worker_interrupted) / 临时存储错误
    Save --> FailedRetry : 临时网络或 OSS 抖动
    Verify --> FailedTerminal : 输出损坏 / 大小校验不符
```

| 执行机制 | 设计约束 |
| :--- | :--- |
| **并发与代次守卫** | `compose_worker_capacity` 单行锁限制跨进程 `running` 总量（磁盘不足暂停领取）；所有状态写入均带 `attempt_count` 代次守卫防旧执行覆盖 |
| **租约、取消与超时** | `running` 租约过期直接记为可重试 `failed (worker_interrupted)`；取消 `running` 先标 `cancel_requested` 锁按钮，停 FFmpeg 并清临时目录后落 `cancelled`（严格终态不可重试） |
| **重试与输入自愈** | 临时错误按指数退避自动重试（30s~15m），配额耗尽后本人/高级运营/管理员可手动重试；硬失败禁止重试；每次领取至多触发 1 次 Cloud 源片准备自愈 |
| **实时进度与脱敏日志** | 渲染与分片上传按节流上报进度；`compose_task_attempts.logs_json` 记录上限 80 条脱敏结构化 KV 日志（含渲染/上传/封面耗时与失败关键 stderr），全员授权可读 |

### 3.4 成片资产与文件传输板块

- **正式成片与多候选封面**：校验通过后趁本地成片在盘，同步生成并保存**原素材封面 + 3 张正片自动截帧**写入 `composite_outputs.media_json`，并在成功事务与引用清理链路中保护/回收全部候选文件。
- **再次制作**：通过 `POST /compose-tasks` 传入 `source_output_id` 复用统一创建服务，锁定原归属、策略、模板版本与原素材，仅开放模板可调参数。
- **横向传输与 4 档下载投影**：`file_transfer_tasks` 统一承载云端输入准备与本机下载（`READ COMMITTED` 按用户/资产/代次去重；写入即挂接 + 周期对账防依赖竞态）；前端成片与我的素材统一映射为 `not_downloaded | downloading | downloaded | failed`（取消下载归 `not_downloaded`）。
- **内容寻址上传与本地缓存**：6 类正式对象写入统一采用 `<id>_<sha256>.<ext>` 内容寻址路径 + `Content-MD5` + 单次 `Stat` 校验（0 写前 HEAD、0 全量回读、不依赖存储条件写），Worker 资产读取复用 20GB 本地 CAS，详见 [OSS 存储与多级缓存工程设计](infra-oss-storage.md)。

---

## 4. API 契约与运行约束

### 4.1 接口清单（`/api/v1`，34 个 production + 7 个文件传输）

前端业务列表默认分页 **10 条/页**（`10/20/50`，上限 100）；权限、按钮可用性与原因随读取接口投影返回。

| 所属板块 | 接口清单 |
| :--- | :--- |
| **素材与我的素材 (8)** | `GET /materials`、`GET /materials/:material_id`、`GET /materials/:material_id/video-url`、`POST /materials/:material_id/usages`、`GET /my-materials`、`DELETE /material-usages/:usage_id`、`POST /material-usages/:usage_id/restore`、`POST /materials/:material_id/downloads` |
| **策略与模板 (12)** | `GET /compose-templates`、`GET /compose-operators`、`GET /compose-strategies`、`POST /compose-strategies`、`GET /compose-strategies/:strategy_id`、`PUT /compose-strategies/:strategy_id`、`POST /compose-strategies/:strategy_id/copy`、`PATCH /compose-strategies/:strategy_id/status`、`POST /compose-strategies/next-run-preview`、`POST /compose-strategies/:strategy_id/execution-preview`、`POST /compose-strategies/:strategy_id/run-now`、`GET /compose-strategies/:strategy_id/runs` |
| **批次与任务 (10)** | `GET /compose-task-batches`、`GET /compose-task-batches/:batch_id`、`GET /compose-tasks`、`POST /compose-tasks`（含再次制作）、`GET /compose-tasks/:task_id`、`GET /compose-tasks/:task_id/attempts`（含脱敏 `logs_json`）、`POST /compose-tasks/:task_id/retry`、`POST /compose-tasks/:task_id/cancel`、`POST /compose-tasks/batch-retry`、`POST /compose-tasks/batch-cancel` |
| **成片与传输 (11)** | `GET /compose-outputs`、`GET /compose-outputs/:output_id`、`GET /compose-outputs/:output_id/video-url`、`POST /compose-outputs/:output_id/downloads`；`GET /file-transfer-tasks`、`POST /file-transfer-tasks/:task_id/{cancel,hide}`、`POST /cloud-agent/file-transfer-tasks/{claim, :task_id/heartbeat, :task_id/progress, :task_id/complete}` |

### 4.2 运行配置与安全边界

- **运行配置**：FFmpeg / FFprobe 绝对路径运行并启动校验；每任务使用独立内部 ID 临时目录，结束仅清理本次可再生文件；并发/租约/超时由 `config/scheduler/compose.toml` 管理，调度周期由 `config/scheduler/scheduler.toml` 管理；本地统一经 Workspace `bin/control.sh` 与 `scripts/dev/local_env.py` 启停。
- **安全与权限边界**：存储凭据仅留 Cloud；日志带 `trace_id / request_id / task_id / worker_id` 且严禁输出凭据、签名 URL 或本机绝对路径；角色授权见 [PRD 第五章 §5.8](../../product/modules/prd-03-production.md#58-权限与设计原则)。
