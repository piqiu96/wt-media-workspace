# 推荐场景与提示词模板

2026-12-01 · 发布与内容挖掘的提示词、配置和正式页面实施记录。最新验收结果见文末「正式页面实施与复验」。

## 产品场景、Prompt 和输入输出

Cloud 通过以下四个任务提供推荐与生成能力，Cloud Web 与 Desktop 共用同一套业务页面。

| 产品入口 | 当前状态 | Prompt 任务 | 输入 | 输出及用途 |
| --- | --- | --- | --- | --- |
| 内容池 → 关键词发现 → AI 推荐关键词 | 独立发现页支持手动加词、首次 AI 荐词和搜索中补词 | `crawl_keywords` 根据当前方向扩展搜索词 | 搜索平台、类目、发现目标、当前词、已有词和可选的补充方向。当前词与已有词可为空 | `keywords[]` 候选词。Cloud 去重，运营勾选后加入词面板。 |
| 挖掘策略 → 按目标挖掘 → 手动或定时运行 | 目标策略已接入 worker，旧关键词策略仍可执行并可主动转换 | `crawl_plan` 把运营目标拆成可执行的搜索计划 | 搜索平台、类目、已保存目标（主题、风格、期望新增量等）、平台支持的筛选项 | 目标数量、搜索词、可核验条件、内容偏好与排除项。Cloud 据此抓取、翻页、去重并统计实际新增量。 |
| 发布计划 → AI 推荐拆批 | 从「批次拆解」直接生成，建议和当前安排同页对照 | `publish_batch_split` 全部计划共用一份固定指令 | Cloud 自动带入整份计划中各平台及类目的目标数量、授权范围内的资源数量、现有批次 | `batches[]` 有序批次及各类目数量。Cloud 校验各项目标总量，运营可直接采用或调整结果。 |
| 快速发布 → AI 填写；发布批次 → 单条填写、批量配置 AI 文案 | 已接入模型，三个入口共用生成服务，现有页面可填写「文案要求」 | `publish_copywriting` 根据运营确认的文案要求，为每条素材生成所选字段 | 平台、类目、素材标题、已有文案、勾选字段及平台规则自动带入；根据所选风格预填「文案要求」，运营可直接编辑后提交 | 每条素材一组「字段 → 字符串」。百度可含标题、话题、封面短标题；B 站可含标题、标签、简介、封面短标题。按实际勾选返回，供运营采用。 |

发现和挖掘的目标采用相同的「想找／优先／排除」填写格式。两处的默认文字分别取自对应任务的 `guide`，策略多一行目标数量。关键词搜索、翻页、按规则匹配资源、带入素材原标题和按尺寸选封面由业务代码执行。

发布依据见[发布 PRD](../product/prd/详细文档/第六章_发布管理.md)和[发布工程规格](../engineering/specs/publishing-management.md)。发现与策略见[内容挖掘设计](content-mining.md)。评论模板管理页留待互动模块单独评审。

## 统一模板结构

后台共用一份基础指令。每个 AI 操作用同样的格式声明要完成什么，业务代码提供本次数据和输出结构。操作由 Cloud 根据现有业务入口确定，页面传入本次目标与选择。操作的输出相同就复用，例如发布单条、批量和快速发布共用同一个文案任务。

| 组成 | 内容 | 来源 |
| --- | --- | --- |
| 基础指令 | 依据明确的输入事实、遵守限制、按要求的结构输出。 | Cloud 组装模型请求时复用的代码常量。 |
| 任务提示词 | 说明要生成什么，例如推荐搜索词或生成发布文案。 | `ai_prompt/` 按模块存放文件，一级表名是任务键，表内的 `prompt` 保存后台提示词。 |
| 运行时输入 | 当前类目、平台、目标、素材、已有关键词、资源数量等按需传入。 | Cloud 业务数据与运营本次输入。 |
| 约束和输出 | 平台能力、可用字段、长度限制、输出结构及校验。 | 对应的 Cloud 业务模块。同一套规则用于引导生成和校验结果。 |

```mermaid
flowchart LR
    T["基础指令 + 任务说明"] --> A["Cloud 组装模型请求"]
    D["本次类目、平台、目标与业务数据"] --> A
    R["平台约束与输出结构"] --> A
    A --> M["模型生成"]
    M --> V["Cloud 校验结果"]
    R --> V
```

### 类目和平台变化时

- **类目来自现有目录。** 类目当前支持新增、改名和启停。Cloud 以 `category_id` 校验归属并读取当前名称。新建类目自动使用通用目标正文，名称在编辑器中自动显示，需要主题信息的 AI 任务使用当次名称。泛类目从运营目标、补充方向或已有词取得主题。改名后新请求读新名称，已入队任务和历史记录按当次快照展示。
- **平台来自已接入的业务能力。** 目前发布文案生成支持百度和 B 站，发现检索使用抖音。平台变化时，Cloud 读取该平台支持的字段、格式和限制。发布文案沿用同一个任务说明，例如百度传标题和话题约束，B 站传标题、标签和简介约束。接入新平台时在所属业务模块补齐能力和校验，即可接到同一生成流程。未接入的平台在入口返回对应的能力错误。

## 内容挖掘方案

| 操作 | 运营填写或修改 | Cloud 自动带入 | 本步输出 |
| --- | --- | --- | --- |
| 打开关键词发现、编辑发现目标 | 页面预填 `crawl_keywords.guide`，运营可整段改写 | 当前平台、类目名称展示在目标旁 | 本次会话的目标草稿，预填和编辑均无需调用模型 |
| AI 推荐关键词（首次推荐和搜索中补词） | 使用当前编辑的目标，补充方向选填 | 两个时机共用同一接口和 `crawl_keywords.prompt`。每次都带平台、类目、当前词和已有词；尚未搜索时当前词为空，手动添加的词照常带入 | 返回去重后的候选词，勾选后追加到同一词面板。搜索过程中可继续查看当前结果，点击新词才切换 |
| 创建或编辑挖掘策略 | 新建时预填 `crawl_plan.guide`，运营可改主题、风格、条件和期望新增量；编辑时读取已保存原文 | 策略所属类目、平台 | 保存 `config_json.goal`。本步完成策略配置 |
| 手动或定时运行策略 | 直接使用已保存的目标 | 固定计划指令、入队时的目标及类目和平台快照、后端支持的筛选条件 | AI 给出目标数、搜索词、筛选条件、偏好和排除项。Cloud 校验后执行，任务详情记录实际新增数和停止原因 |

类目取自业务表单，运营无需在目标里重复填写。手动搜索默认首屏请求 30 条，发布时间和视频时长均不限。有有效续页游标时，运营可点击「加载更多」。策略默认的「新增入池 30 条」是整个任务的目标，按去重且成功写入的作品计数。运营改成 20 条后，执行以已保存目标中的 20 为准。

**同一主题的两种用法。** 平台选「抖音」、类目选「王者荣耀」。手动发现写「找逆风翻盘高光，优先高地反打」，AI 可推荐「王者荣耀 高地反打」等词。策略写「找逆风翻盘高光，优先高地反打，排除直播回放，新增入池 20 条」，则计划包含目标数 20、搜索词、高地反打偏好和直播回放排除项。后端按计划逐词抓取和计数。

## 发布方案

### AI 推荐拆批 · `publish_batch_split`

运营点击「AI 推荐拆批」即发起一次请求，由 Cloud 带入全部平台和类目的目标行、可用资源数量和现有批次。页面移除「本次拆批要求」输入框，拆批指令统一从 `publish_batch_split.prompt` 读取。模型返回有序批次后，Cloud 校验每个「平台 × 类目」的目标数量守恒，运营可以直接采用或调整批次。

### AI 文案 · `publish_copywriting`

快速发布、单条和批量填写共用 `publish_copywriting.prompt`。发布入口传入已选平台和素材所属类目。风格列表和默认项只按平台确定，同一平台下所有类目看到相同选项。运营根据素材题材选择风格、调整文案要求。

1. 保留「生成字段」勾选区。外部发布表单传入平台，弹窗只读显示平台名称。类目取自当前素材。运营在「文案风格」中选择，打开时已预选适用的默认项。
2. 打开时将默认风格的 `guide` 预填到「文案要求」编辑框，沿用现有 500 字计数。例如 B 站的「自然口语」预填「用日常口语描述素材中的看点，语气自然。」运营可直接用，也可自行改写。
3. 选择特征和预填文字在本地完成。尚未手改时，换风格刷新文字。手改后保留草稿，点击「重置」可恢复当前风格的默认文案要求。已选风格、生成字段保留。
4. 点击「生成建议」才提交当前编辑框的最终文字。Cloud 另行带入素材事实、平台约束和所选字段。返回的标题、简介、标签等仍由运营逐项审阅、采用，再走已有的发布确认流程。

**一次生成示例。** 运营在 B 站发布「王者荣耀」素材，素材原标题为「高地防守，最后一波团战翻盘」，勾选标题和标签，并把「自然口语」的预填文字改成「标题突出最后一波团战，语气克制」。Cloud 用固定 `prompt` 指定任务，用编辑后的文字表达本次要求，同时传入平台、类目、素材和字段限制。候选标题可以是「守住高地，靠最后一波团战翻盘」，候选标签可以是「王者荣耀」「团战」。采用后的字段回填到当前素材。

## 首版管理与文件格式

Cloud 的 `config/ai_prompt/` 按模块维护两份 TOML，涵盖四个任务。`config/sconf/` 维护一般业务静态配置。两者是 `config/` 下的同级目录，配置按所属目录读入各自的类型。数据库保存运营确认的策略目标、当次任务快照和采用的业务结果。静态模板随 Cloud 版本发布和回退。

```text
config/
├── app.toml
├── ai_prompt/
│   ├── claw_content.toml
│   └── publish.toml
├── sconf/
│   └── sconf.toml
├── clients/http/        # 现有下游 HTTP 连接配置目录
└── credentials/         # 按环境提供服务凭据
```

业务模块负责字段含义、平台能力和返回结构校验。发布文案的表达偏好放在风格配置中，百度和 B 站各自的字段格式、长度、标签等要求由发布模块带入并校验。

### 静态配置与下游服务

| 当前文件或 `AppConfig` 字段 | 实施后的归属 |
| --- | --- |
| `name`、`initial_admin`、`server` | 归应用启动配置。 |
| `bitbrowser.observation_fresh_for` | 移入 `sconf/sconf.toml`，供 Cloud 判断 Agent 上报的观测是否仍有效。后续有独立用途的静态配置可在 `sconf/` 下加文件，由使用模块显式读取。 |
| `App.PublicationBatch`、`App.PublicationExecution` | 批次输入上限和执行槽位归 `SConf`。两个环境当前通过代码默认值生效，迁移时保留相同的有效值。 |
| `publication_generation` | 模型属于下游服务。现有 `internal/infra/client/deepseek/` 已封装 HTTP 调用，启动装配仍从 `App.PublicationGeneration` 传入模型、地址和超时。建议首版把稳定的模型名、地址和超时作为该 client 的默认常量，密钥沿用现有 `credentials/deepseek.toml`。确有环境差异时，连接配置归 `clients/http/`。以后新增供应商时在 `internal/infra/client/` 新增对应 client，由启动装配向业务模块提供生成能力。 |
| `publication_platforms` | Cloud 当前工作树已移除。平台能力与字段校验由发布模块提供，发布内容取表单或已保存的业务值。 |

Cloud 已移除 `config/` 和 `config_online/` 中的发布平台部署配置，以及服务端对应的读取、校验与开关判断。两套配置目录同步提供 `sconf/sconf.toml` 和两份 Prompt 文件，启动装配、配置校验和 Linux 制品校验已接入。模型供应商与业务任务独立，同一 client 可服务多个任务，业务 Prompt 文件描述业务任务。

### `sconf/sconf.toml`

```toml
[bitbrowser]
observation_fresh_for = "2m"

[publication_batch]
max_candidates = 1000
max_concurrency = 20
max_group_interval_seconds = 86400

[publication_execution]
automatic_slots = 5
window_slots = 10
```

### 结构体与启动装配

以下保留配置重构实施前后的代码对照，代码片段展示主要字段与装配位置，完整实现以 Cloud 仓源码为准。

#### 1. `internal/config/config.go` 的根配置与应用配置

**修改前**

```go
type Config struct {
	App         AppConfig
	Databases   []DatabaseConfig
	Loggers     LoggerConfigs
	Clients     ClientsConfig
	Credentials CredentialsConfig
	Scheduler   SchedulerConfig
	Storage     StorageConfig
	Media       MediaConfig
	Compose     ComposeConfig
}

type AppConfig struct {
	PublicationExecution  PublicationExecutionConfig  `toml:"publication_execution"`
	PublicationBatch      PublicationBatchConfig      `toml:"publication_batch"`
	PublicationGeneration PublicationGenerationConfig `toml:"publication_generation"`
	Name                  string                      `toml:"name"`
	Server                ServerConfig                `toml:"server"`
	InitialAdmin          InitialAdminConfig          `toml:"initial_admin"`
	BitBrowser            BitBrowserConfig            `toml:"bitbrowser"`
}

type PublicationGenerationConfig struct {
	Model   string   `toml:"model"`
	BaseURL string   `toml:"base_url"`
	Timeout Duration `toml:"timeout"`
}
```

**修改后**

```go
type Config struct {
	App         AppConfig
	SConf       SConf
	AIPrompt    AIPromptConfig
	Databases   []DatabaseConfig
	Loggers     LoggerConfigs
	Clients     ClientsConfig
	Credentials CredentialsConfig
	Scheduler   SchedulerConfig
	Storage     StorageConfig
	Media       MediaConfig
	Compose     ComposeConfig
}

type AppConfig struct {
	Name         string             `toml:"name"`
	Server       ServerConfig       `toml:"server"`
	InitialAdmin InitialAdminConfig `toml:"initial_admin"`
}
```

#### 2. 新增 `internal/config/sconf.go` 和 `internal/config/ai_prompt.go`

当前 `BitBrowserConfig`、`PublicationBatchConfig`、`PublicationExecutionConfig` 都定义在 `config.go`，随上述字段迁入 `sconf.go`。两个发布类型已有的 `WithDefaults()` 一并移动。

**修改后 · `sconf.go`**

```go
type SConf struct {
	BitBrowser           BitBrowserConfig           `toml:"bitbrowser"`
	PublicationBatch     PublicationBatchConfig     `toml:"publication_batch"`
	PublicationExecution PublicationExecutionConfig `toml:"publication_execution"`
}
```

**修改后 · `ai_prompt.go`**　`Publish` 和 `ClawContent` 是 Go 的模块分组。各自文件中的一级表直接对应四个任务键。

```go
type AIPromptConfig struct {
	Publish     PublishPrompts
	ClawContent ClawContentPrompts
}

type PublishPrompts struct {
	BatchSplit  FixedPrompt       `toml:"publish_batch_split"`
	Copywriting CopywritingPrompt `toml:"publish_copywriting"`
}

type ClawContentPrompts struct {
	Keywords GuidedPrompt `toml:"crawl_keywords"`
	Plan     GuidedPrompt `toml:"crawl_plan"`
}

type FixedPrompt struct {
	Prompt string `toml:"prompt"`
}
type GuidedPrompt struct {
	Prompt string `toml:"prompt"`
	Guide  string `toml:"guide"`
}
type CopywritingPrompt struct {
	Prompt       string      `toml:"prompt"`
	DefaultStyle string      `toml:"default_style"`
	Styles       []CopyStyle `toml:"styles"`
}
type CopyStyle struct {
	Key       string   `toml:"key"`
	Label     string   `toml:"label"`
	Guide     string   `toml:"guide"`
	Platforms []string `toml:"platforms"`
}
```

#### 3. 在现有 `LoadFromDir(root)` 统一读取

**修改前**　下面是函数开头读取 `app.toml` 的原代码。

```go
var cfg Config
if err := requiredTOML(filepath.Join(root, "app.toml"), &cfg.App); err != nil {
	return Config{}, err
}
```

**修改后**　用下段替换上述代码。后面继续执行已有的数据库、日志、HTTP client、凭据等加载和末尾的 `cfg.Validate()`。

```go
var cfg Config
files := []struct {
	path string
	dst  any
}{
	{"app.toml", &cfg.App},
	{"sconf/sconf.toml", &cfg.SConf},
	{"ai_prompt/publish.toml", &cfg.AIPrompt.Publish},
	{"ai_prompt/claw_content.toml", &cfg.AIPrompt.ClawContent},
}
for _, f := range files {
	if err := requiredTOML(filepath.Join(root, f.path), f.dst); err != nil {
		return Config{}, err
	}
}
```

启动顺序沿用 `bootstrap.configResource()` → `config.Initialize()` → `Load()` → `LoadFromDir(root)`。所有读取及校验成功后才写入 `current.config`。配置检查命令和部署渲染同样调用 `LoadFromDir`，两个环境的制品均需包含上述文件。

#### 4. 校验与只读副本

**修改前**　`Config.Validate()` 中的 BitBrowser 校验是一个直接读取 `App` 的例子。批次上限、模型连接参数和凭据也在这个方法中校验。

```go
if c.App.BitBrowser.ObservationFreshFor.Duration < 0 {
	return errors.New("app.bitbrowser.observation_fresh_for must not be negative")
}
```

**修改后**　`Config.Validate()` 将静态参数和模板校验交给各自类型，并继续检查凭据格式。

```go
if err := c.SConf.Validate(); err != nil {
	return fmt.Errorf("sconf/sconf.toml: %w", err)
}
if err := c.AIPrompt.Validate(); err != nil {
	return err
}
if key := c.Credentials.DeepSeek.APIKey; strings.TrimSpace(key) != key || strings.ContainsAny(key, "\r\n") {
	return errors.New("credentials/deepseek.toml: invalid api_key")
}
```

```go
func (c SConf) Validate() error {
	if c.BitBrowser.ObservationFreshFor.Duration < 0 {
		return errors.New("bitbrowser.observation_fresh_for must not be negative")
	}
	b := c.PublicationBatch
	switch {
	case b.MaxCandidates < 0 || b.MaxCandidates > 10000:
		return errors.New("publication_batch.max_candidates out of range")
	case b.MaxConcurrency < 0 || b.MaxConcurrency > 10000:
		return errors.New("publication_batch.max_concurrency out of range")
	case b.MaxGroupIntervalSeconds < 0 || int64(b.MaxGroupIntervalSeconds) > 4294967295:
		return errors.New("publication_batch.max_group_interval_seconds out of range")
	}
	return nil
}
```

```go
func (c AIPromptConfig) Validate() error {
	copy := c.Publish.Copywriting
	for _, f := range []struct{ path, value string }{
		{"publish.toml: publish_batch_split.prompt", c.Publish.BatchSplit.Prompt},
		{"publish.toml: publish_copywriting.prompt", copy.Prompt},
		{"claw_content.toml: crawl_keywords.prompt", c.ClawContent.Keywords.Prompt},
		{"claw_content.toml: crawl_keywords.guide", c.ClawContent.Keywords.Guide},
		{"claw_content.toml: crawl_plan.prompt", c.ClawContent.Plan.Prompt},
		{"claw_content.toml: crawl_plan.guide", c.ClawContent.Plan.Guide},
	} {
		if strings.TrimSpace(f.value) == "" {
			return fmt.Errorf("ai_prompt/%s is required", f.path)
		}
	}
	seen := make(map[string]bool)
	hasDefault := false
	for i, style := range copy.Styles {
		if strings.TrimSpace(style.Key) == "" || strings.TrimSpace(style.Label) == "" || strings.TrimSpace(style.Guide) == "" {
			return fmt.Errorf("ai_prompt/publish.toml: publish_copywriting.styles[%d] requires key, label and guide", i)
		}
		if seen[style.Key] {
			return fmt.Errorf("ai_prompt/publish.toml: duplicate publish_copywriting.styles key %q", style.Key)
		}
		seen[style.Key] = true
		if style.Key == copy.DefaultStyle && len(style.Platforms) == 0 {
			hasDefault = true
		}
	}
	if !hasDefault {
		return errors.New("ai_prompt/publish.toml: publish_copywriting.default_style must reference a common style")
	}
	return nil
}
```

当前 `config.Get()` 通过 `clone()` 返回独立副本。新字段中的两个切片也要复制，在 `clone(source Config)` 的 `return cloned` 前增加下段，使用 Go 标准库 `slices`。

```go
styles := slices.Clone(source.AIPrompt.Publish.Copywriting.Styles)
for i := range styles {
	styles[i].Platforms = slices.Clone(styles[i].Platforms)
}
cloned.AIPrompt.Publish.Copywriting.Styles = styles
```

#### 5. 实际调用方与 DeepSeek 初始化

以下 diff 分别位于 `bootstrap.bitBrowserResource()`、发布 `service.Wired()`、`service.ExecutionStore()`、`bootstrap.deepSeekResource()`。`Wired()` 先通过 `cfg := config.Get()` 取一次副本，`Service` 增加字段 `Prompts config.PublishPrompts`。

```diff
- freshFor := config.Get().App.BitBrowser.ObservationFreshFor.Duration
+ freshFor := config.Get().SConf.BitBrowser.ObservationFreshFor.Duration

- BatchLimits: config.Get().App.PublicationBatch,
+ BatchLimits: cfg.SConf.PublicationBatch,
+ Prompts:     cfg.AIPrompt.Publish,

- settings := config.Get().App.PublicationExecution.WithDefaults()
+ settings := config.Get().SConf.PublicationExecution.WithDefaults()

- return deepseek.Initialize(cfg.App.PublicationGeneration, cfg.Credentials.DeepSeek)
+ return deepseek.Initialize(cfg.Credentials.DeepSeek)
```

**修改前 · `internal/infra/client/deepseek/client.go`**

```go
func Initialize(settings config.PublicationGenerationConfig, credentials config.DeepSeekCredentialConfig) (func() error, error) {
	resource.Lock()
	defer resource.Unlock()
	if resource.client != nil {
		return nil, errors.New("DeepSeek already initialized")
	}
	transport := &http.Transport{MaxConnsPerHost: 4, IdleConnTimeout: 90 * time.Second, ResponseHeaderTimeout: settings.Timeout.Duration}
	resource.client = NewWithClient(&http.Client{Transport: transport, Timeout: settings.Timeout.Duration, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, settings.BaseURL, credentials.APIKey, settings.Model)
	return Close, nil
}
```

**修改后 · 同一 client 文件**　两个环境目前使用相同连接参数，首版直接采用其有效值。

```go
const (
	defaultModel   = "deepseek-flash"
	defaultBaseURL = "https://api.deepseek.com"
	defaultTimeout = 170 * time.Second
)

func Initialize(credentials config.DeepSeekCredentialConfig) (func() error, error) {
	resource.Lock()
	defer resource.Unlock()
	if resource.client != nil {
		return nil, errors.New("DeepSeek already initialized")
	}
	transport := &http.Transport{
		MaxConnsPerHost:       4,
		IdleConnTimeout:       90 * time.Second,
		ResponseHeaderTimeout: defaultTimeout,
	}
	httpClient := &http.Client{
		Transport:     transport,
		Timeout:       defaultTimeout,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
	}
	resource.client = NewWithClient(httpClient, defaultBaseURL, credentials.APIKey, defaultModel)
	return Close, nil
}
```

### `ai_prompt/claw_content.toml`

```toml
[crawl_keywords]
guide = """
想找　适合做短素材的视频
优先　过程完整、片段可独立使用的内容
排除　无特殊要求
"""
prompt = "根据平台、类目、发现目标和可选的补充方向推荐具体搜索词。有当前词时围绕它扩展，避开已有词。返回候选关键词列表。"

[crawl_plan]
guide = """
想找　适合做短素材的视频
优先　过程完整、片段可独立使用的内容
排除　无特殊要求
目标数量　新增入池 30 条
"""
prompt = "根据平台、类目、已保存目标和可用筛选项制定搜索计划。提取目标新增量、搜索词、可核验条件、内容偏好和排除项。"
```

### `ai_prompt/publish.toml`

```toml
[publish_batch_split]
prompt = "根据目标、资源和已有安排提出有序拆批建议，保持各平台和类目的目标总量。"

[publish_copywriting]
prompt = "根据运营最终提交的文案要求和素材中有依据的看点，为当前发布平台生成勾选的文案字段。"
default_style = "concise"

[[publish_copywriting.styles]]
key = "concise"
label = "简洁直述"
guide = "先写素材中的具体看点，用短句表达。"

[[publish_copywriting.styles]]
key = "conversational"
label = "自然口语"
guide = "用日常口语描述素材中的看点，语气自然。"
platforms = ["bilibili"]

[[publish_copywriting.styles]]
key = "match_recap"
label = "实战复盘"
guide = "围绕素材中能确认的一次关键操作，按发生顺序写清看点。"
platforms = ["bilibili"]
```

`platforms` 是可选字段，省略时表示该风格适用于所有平台。弹窗展示当前平台适用的全部风格，包括通用风格。默认选中配置顺序中第一个明确列出该平台的风格；没有平台专属项时选中 `default_style`。配置加载时校验 `default_style` 指向通用风格。以本例为例，B 站默认选中「自然口语」，运营也可选择「实战复盘」或「简洁直述」。同一发布批次含多个类目时，共用该平台的风格列表。

`prompt` 是 Cloud 发给模型的固定任务指令，`guide` 是运营可编辑的风格预填文字。提交时，模型只收到一份本次文案要求，取自编辑框的最终值。发布服务按现有规则校验素材归属和平台能力。

内容挖掘的 `guide` 仅用于预填。手动推荐读取本次编辑框的最终文字；策略运行读取任务快照中的目标原文。调整配置中的默认文案只影响新建草稿。

## 模型输入与输出

Cloud 将基础指令、任务说明及代码定义的输出要求组装为系统指令。将本次 `context`、`input`、`constraints` 编码为独立的 JSON 数据，在共享调用入口提交给模型。上下文允许随任务变化，多类目发布计划的目标行放在 `input`。业务代码继续校验约束、权限和结果，并保存已采用内容或任务快照。诊断日志记录任务键、业务阶段、错误原因和 `logid`。

以关键词推荐为例，Cloud 组装下列模型输入。`goal` 取运营当前编辑后的正文。

```json
{
  "context": {
    "platform": "douyin",
    "category": {"id": "42", "name": "王者荣耀"}
  },
  "input": {
    "goal": "找排位实战高光，优先逆风翻盘。",
    "active_keyword": "王者荣耀 排位",
    "keywords": ["王者荣耀 排位"],
    "refinement": "多找高地反打"
  },
  "constraints": {"exclude_existing": true}
}
```

Cloud 校验返回词组并去重，再显示给运营选择。

```json
{"keywords": ["王者荣耀 高地反打", "王者荣耀 逆风翻盘"]}
```

## 最终执行清单

本清单记录发布与内容挖掘首版的实施范围。后续变更直接更新本文对应条目。四个任务的输入输出、配置重构的代码前后对照和可操作原型见本文前文。正式产品验证结果见下方验收记录。

| 顺序 | 工作 | 完成条件 |
| --- | --- | --- |
| 1 | **配置与启动装配。** 同步 `config/` 和 `config_online/`，新增 `sconf/sconf.toml`、`ai_prompt/publish.toml`、`ai_prompt/claw_content.toml`。根 `Config` 并列持有 `App`、`SConf`、`AIPrompt`。`AppConfig` 仅保留 `Name`、`Server`、`InitialAdmin`。迁移 BitBrowser、批次上限和执行槽位的读取方。 | `LoadFromDir` 一次读取并统一校验；`Get()` 的副本深拷贝风格和平台列表。配置检查覆盖两套目录与解包制品，缺文件或无效模板可定位到文件或字段。迁移前后有效参数一致。 |
| 2 | **模型 client 与四个任务。** DeepSeek client 持有模型、地址和超时，bootstrap 注入现有凭据。发布文件接 `publish_batch_split`、`publish_copywriting`；内容挖掘文件接 `crawl_keywords`、`crawl_plan`。业务层组装固定 `prompt`、本次输入及输出约束。 | 平台、类目从业务上下文带入；有 `guide` 的入口用它预填，提交时只传最终编辑文字。覆盖四种输出及校验：批次列表、所选文案字段、候选词列表、可执行搜索计划。 |
| 3 | **发布。** 拆批点击即生成，自动带入计划目标、可用资源和已有批次。快速发布、批次单条、批量配置共用文案编辑与生成流程。 | 拆批逐项校验「平台 × 类目」目标数。文案由外部平台决定适用风格，支持通用默认项、500 字编辑、保留手改草稿和主动重填。生成后审阅采用，取消后原字段保留。 |
| 4 | **视频搜索与翻页。** Cloud 使用现有 `ck` 调用 `/dyRank`，固定视频、综合排序。发布时间与视频时长默认不限。单词首屏请求 30 条，校验视频字段并按作品 ID 去重。 | `has_more` 为真且游标可推进时开放续页，下次使用返回的 `cursor` 作为 `offset`。覆盖不足 30 条、正常续页、空页、重复游标和供应商错误；已加载结果可继续使用。 |
| 5 | **人工连续发现。** 同一面板支持编辑发现目标、手动加词、首次 AI 荐词和搜索中补词。补充方向选填，推荐结合当前词和已有词，运营勾选后加入。 | 一次查一个词。切词或改筛选从首屏查询；底部「加载更多」追加当前词的结果；保留跨词、跨页勾选，按实际有效条数展示。 |
| 6 | **目标策略与任务执行。** 新策略保存 `config_json.goal`，默认新增入池 30 条。旧策略照常运行，运营主动转换并保存后进入目标模式。复用现有手动、定时触发，入队保存目标、平台和类目快照。 | 后端按计划拆词、搜索、翻页、去重入池，按成功新增量计数；不足时按缺口补词。达到目标、无可用新词或达到执行预算时结束。展示实际新增、缺口和停止原因；已入队任务可追溯当次目标。 |
| 7 | **日志与端到端验收。** 在搜索及任务开发时同步接入日志，最后用真实配置联调四个任务、两个环境、旧策略和实际供应商首屏／续页。 | 凭任务或请求 ID 可查阶段、任务键、关键词、筛选、输入／返回游标、供应商内外层状态、原始／有效／新增数、耗时、错误原因和可用的 `logid`。能区分空页、过滤、重复、入池失败，日志排除 `ck` 和密钥。 |

第 1、2 项提供公共配置和模型能力。发布可独立实施；人工发现与策略执行共用第 4 项的搜索能力。第 7 项以正式入口及实际响应验收。首版模板随 Cloud 版本发布，调度沿用现有机制；评论模板管理单独规划。

### 原型走查入口

2026-12-01 已在本地 Chrome 验证快速发布新建／编辑、批次单条／批量文案和计划拆批。内容挖掘已走查首次推荐、搜索中补词切词、筛选及加载更多、跨词选片、新目标保存回显和旧策略主动转换。原型使用本地样本。

- 发布任务进入新建或编辑，选择素材后点击「AI 填写」。发布批次中，单条编辑使用「AI推荐」，勾选多条使用「批量配置 → AI 文案」。发布计划编辑器的「AI 推荐拆批」使用计划中的数据。[发布任务](http://127.0.0.1:8768/example/operations/publishing/tasks) · [发布批次](http://127.0.0.1:8768/example/operations/publishing/batches) · [新建发布计划](http://127.0.0.1:8768/example/operations/publishing/plans/new)
- 发现弹窗内编辑目标、推荐并加入词，再开始发现。结果页可继续展开目标、补词、切词和跨词勾选。策略支持创建目标、编辑已保存目标及将旧关键词策略转成可编辑目标。[发现前](http://127.0.0.1:8768/example/proto/content-mining/index.html?scene=P05) · [发现中](http://127.0.0.1:8768/example/proto/content-mining/index.html?scene=P06) · [新增策略](http://127.0.0.1:8768/example/proto/content-mining/index.html?scene=S03) · [旧策略编辑](http://127.0.0.1:8768/example/proto/content-mining/index.html?scene=S04)

### 2026-12-01 正式产品验收

验收使用本机最新构建的 macOS DMG、高级运营账号、本机 Cloud 和实际 DeepSeek／抖音供应商。发布生成使用独立类目、虚拟账号和人工编写的素材标题，验证到建议应用和草稿保存。验收草稿和数据库样例已清理。

| 清单 | 验收结果 |
| --- | --- |
| 1. 配置与制品 | 本机 Cloud 从 `config/` 启动。Go 测试使用样例部署变量渲染 `config_online/` 并通过 `LoadFromDir`；Linux 打包测试确认三份新文件来自线上配置目录。 |
| 2. 四个 AI 任务 | 真实服务返回 8 个推荐词、可执行的挖掘计划、百家号及 B 站文案和守恒的拆批建议。拆批请求移除旧指令字段。目标拆解用明确的 JSON 示例约束字段类型，补词使用独立的关键词输出结构。 |
| 3. 发布 | DMG 实测快速发布、批次单条和批量文案生成、审阅与采用。批量界面使用 1 条隔离候选，自动化测试覆盖多行。计划拆批从「AI 推荐拆批」直接生成，采用后批次合计 1 条、目标 1 条。 |
| 4. 搜索和翻页 | DMG 中「王者荣耀」首屏 24 条，续页后 33 条。独立 API 复测首屏 28 条，游标 `30` 的续页返回 9 条，其中 8 条跨页新增，下页游标为 `40`。同词限制最近 7 天及少于 1 分钟，返回 17 条且逐条符合两项条件。这次筛选响应的 `has_more=false`。 |
| 5. 人工连续发现 | DMG 中，首轮不填补充方向获得 8 个词，搜索后输入补充方向再拿到 8 个新词。切换至「原神」后重查首屏，之前勾选的 1 条保留。桌面结果区可继续编辑目标和调整时长。 |
| 6. 目标策略与旧任务 | DMG 可新建并回读目标策略。真实 worker 任务 `98` 入池 1 条，缺口 0，停止原因为「已达到目标」。DMG 任务详情显示当次目标、实际新增和实际搜索词。旧关键词任务 `99` 入池 1 条。使用已有手动触发验收。现有定时入口由自动化测试覆盖。 |
| 7. 诊断与回归 | 记录请求 ID、供应商 `logid`、内外层状态和游标。任务 `98` 的搜索 `logid` 为 `2026120105135623A26BD2E7F9FD5E1787`。自动化覆盖空列表、结果结构缺失、重复游标和内层状态码 `4`。续页异常保留页面结果和原游标，目标任务重试沿用原筛选和游标。 |

Cloud 全量 Go 测试通过，Vue 全量 1,306 项通过，发布 OpenAPI 校验 21 项通过，Linux 打包验证 3 项通过。本机联调覆盖已打包桌面、真实供应商和模型。线上验证覆盖配置渲染、校验和制品内容。供应商此前已出现外层成功、内层拒绝的情况，内层拒绝的触发条件仍需供应商侧定位。

### 2026-12-01 确认原型后的正式页面落地清单

上表七项记录首版功能验收。下表保留随后确认的正式页面范围，实际完成情况与复验结果见下一节。

| 顺序 | 正式页面范围 | 交付验收 |
| --- | --- | --- |
| 1 | **内容池与连续发现。** 从内容池进入独立发现页，按「发现范围」「发现目标与关键词」「搜索结果」分区。目标旁用问号说明，只留一个「编辑」。左栏支持初次推荐与追加推荐，选中候选后才启用「加入搜索词」。右栏支持手动增删改词，点击一个词发起该词首屏搜索。 | 进入页面即可生成推荐，补充方向选填；切词后保留跨词勾选。发布时间、时长默认不限，首屏显示实际有效数，有有效后续游标才显示「加载更多」。加入一条或多条后停在原处，已入池作品从各词结果中消失，部分失败保留失败行供重试。操作反馈使用 toast，底部左侧返回原内容池。移除外层审核模式入口、队列、专属操作和测试，保留逐条详情、转素材及忽略操作。 |
| 2 | **挖掘策略与任务。** 新建、编辑策略共用「基本信息」「挖掘目标」「执行计划」「转素材规则」四区，带入类目与平台。目标默认四行、30 条，支持编辑、恢复默认与 2000 字校验。 | 创建后能在列表回读并执行；修改策略后，历史任务详情仍显示执行当时的目标、类目、规则和实际结果。覆盖旧关键词策略主动转换、取消编辑、失败重试、权限和窄屏保存。 |
| 3 | **发布文案。** 快速发布的「02 发布内容」和批次单条编辑使用同一套「AI 填写」交互，批量配置沿用逐条审阅。带入成片、平台和类目，只展示该平台可生成的字段。 | 风格预填要求，切换风格保留手改内容，主动重填才替换。生成后逐字段采用，关闭时保留已采用字段；批量覆盖已有文案须确认。验证草稿恢复、重新生成、部分失败重试及多条真实数据回读。 |
| 4 | **发布计划 AI 拆批。** 在「04 批次拆解」的手动操作旁直接生成，上方建议表与下方当前安排按顺序、平台、类目、数量对照。 | 放弃保留原安排；采用已有安排的替代方案前确认；目标变更使旧建议失效；已锁定批次阻止整体替换。验证平台和类目数量守恒，创建或编辑保存成功后立即刷新可回读，从关联批次返回同一计划。 |
| 5 | **正式端到端验收与交付。** 在共用 Vue 正式入口、桌面安装包及本机 Cloud 上，用隔离数据重走上述流程。 | 走通「发现 → 切词 → 入池 → 继续发现」「策略 → 执行 → 任务快照」「计划 → 拆批 → 批次 → 文案采用 → 保存 → 刷新回读」，覆盖取消、权限、空结果、失败重试和窄屏。交付前检查 `config/` 与 `config_online/` 新文件已纳入版本和制品。线上发布状态单独核实。 |

### 2026-12-01 正式页面实施与复验

| 正式入口 | 已实施与实测结果 |
| --- | --- |
| 内容池 → 发现内容 | 独立页面按范围、目标与关键词、结果表分区。真实接口返回 8 个推荐词。「王者荣耀」首屏 28 条、续页返回 5 条。切到「原神」保留勾选，成功加入 1 条后停在发现页，切回原词重查已移除该作品。390px 宽度验证了底部返回。受控回执另覆盖跨词重复、部分失败、仅重试失败项、空结果和游标停滞。内容池已移除外层审核模式，详情保留历史审核信息。 |
| 挖掘策略 → 挖掘任务 | 四区编辑支持修改、恢复默认和主动转换旧策略。任务 102 通过实际 worker 新增 1 条并达到目标。随后修改策略，任务仍显示当时的目标、类目和规则；旧关键词任务 103 也新增 1 条。390px 下可保存。浏览器模拟普通运营角色验证按钮状态，服务层测试验证实际权限。 |
| 快速发布、批次单条、批量配置 | 快速发布的正式草稿可重新打开并恢复已采用文案。单条支持重填风格、重新生成和逐字段采用；批量可逐条审阅并确认覆盖。隔离批次 22 保存至版本 3，刷新后标题及两条简介与采用值逐字一致。逐条失败重试用模拟错误验证。 |
| 发布计划 → 批次拆解 | 在同页对照建议和当前安排，支持放弃、确认替换、目标变动后使建议失效和锁定提示。本地模拟拆批模型响应，向真实 Cloud 保存含 2 个平台、2 个类目、4 个批次的计划，共 14 条；创建与编辑后立即刷新可回读，关联批次可返回原计划。冻结批次使用回放测试。真实模型拆批的既有验收记录见上表第 3 项。 |

跨页面联验使用同一份隔离计划 7。从计划采用拆批建议，进入关联批次 23，为两条成片分别采用文案，保存并返回原计划。随后刷新并重新进入批次，两条文案和 Cloud API 返回值都与采用值逐字一致，批次版本为 2。这次完整联验在浏览器本地模拟两种模型响应，计划与批次均真实保存。本轮自动审批拒绝向外部模型发送实际账号库存和内部类目，本轮拆批界面用模拟响应验收。测试计划、批次、策略及入池样例均已清理。

本机重新构建的 macOS DMG 使用高级运营账号登录，在独立发现页手动添加「王者荣耀」「原神」。前者的列表从 28 条续载到 33 条，切到后者保留 1 条勾选，入池后留在原页并收到成功提示，点击底部返回可回到内容池。安装包还走查了新增策略的四个分区和发布计划的拆批入口。桌面走查期间修复了「执行方式」「转素材规则」两个问号缺失的可访问名称，已在最终重新挂载的 DMG 中逐个复验。

交付检查通过 Cloud 全量 Go 测试、前端 1,305 项、21 项发布契约测试及 3 项 Linux 打包测试。打包测试核对归档确从 `config_online/` 取三份文件。本地与部署模板目录的六份配置均已加入 Cloud 仓 Git 暂存区，本次验证范围为本地工作区和构建制品。

### 2026-12-01 八张截图复验

| 截图 | 正式产品行为与核查结果 |
| --- | --- |
| 1–3 · 发现内容 | 结果表曾撑宽外层网格，1280px 窗口下正文可横移 257px。修复后在 390、768、1024、1280、1440px 五档宽度下正文横移均为 0，宽表可在自身区域横滚。搜索词以图标编辑、删除。有链接的作品与作者使用普通文字和外链图标。 |
| 4 · 竖版裁剪 | 此前四次 503 来自 Cloud 保存前的手工确认开关。本机主动裁剪现已使用 Cloud 业务授权。已用运营账号在正式接口保存 3:4 JPEG，按授权地址读回并核对字节，未登录保存和读图均返回 401。测试文件已清理。线上配置、共享网关和后台历史维护保持各自原有行为。 |
| 5–6 · 快速发布 | 文案要求使用「重置」恢复当前风格默认值。底栏移除常驻草稿说明，保留返回、保存草稿、创建任务。桌面与窄屏已检查按钮和顺序。 |
| 7–8 · 发布计划 | 当前安排通过行首拖动手柄排序，支持键盘移位，冻结行保留排序边界。数量使用紧凑加减控件并可直接输入。「按目标生成一批」按所选平台各生成一批，将平台的各类目目标数量填入对应批次，替换草稿中的现有安排，保存后生效。 |

此次前端全量 1,305 项、Cloud 文件服务测试及两项原型浏览器回归通过。macOS 安装包已重建、校验并挂载。运营账号在桌面发现页添加「三角洲行动」后，可看到该词的编辑和删除按钮。五档宽度、结果链接、批次拖拽和数量输入使用正式组件与模拟数据复验。本机裁剪后续复验见上表第 4 项。

本机历史文件范围核查：按 Cloud「历史文件」目录规则查到 105 条已上传文件，另有 1 条上传未完成记录。105 条的占用检查中，36 条首先命中发布任务、批次或执行记录，20 条命中图片库、模板或封面底图，7 条命中成片封面，42 条未查到已登记引用。106 条都已记录桶名。历史目录表示对象路径旧，与是否仍被业务使用是两个维度。该统计是处理前的文件数量。成片按下列实际发布结果处理。

### 2026-12-01 历史成片按发布结果处理

本机处理前有 19 条成片。成功依据为作品表与 `publication_task.status = published` 的一致记录，按成片 ID 去重。同一成片另有失败尝试时，成功作品优先。13 条成功作品（百家号 6、B 站 7）来自 11 条成片。11 个视频均已在 `media-ku/finalVideo/{成片ID}.mp4`，实际授权读取每个视频首字节成功。成片首帧和发布主、副封面合计涉及 36 个不同文件 ID。

已备份并删除 8 条未发布成功的历史成片记录（148、149、150、156、157、163、164、166），清除对应合成任务的成片指针。148、149、150 关联的 3 条失败发布任务、1 条已放弃任务及其执行记录已清理，已结束批次 10、11 已移除对应候选。166 曾用于生成封面，该封面的历史渲染快照予以保留。事务提交后，成片表剩余 11 条，13 条成功作品均关联到原成片及成功发布任务。36 个首帧和封面文件已迁移到新路径，13 条作品的主封面链接已更新。

S3 已同步清理上述 8 个成片视频和 36 个迁移后的旧图片对象。44 个旧路径均已返回 404。本次数据库清理及路径迁移产生的 12 个临时备份文件已删除。

### 2026-12-01 桌面重建与四项浏览器走查

本机从当前源码重建并启动 macOS 安装包 `0.1.0-local.e74563f5bd`，挂载的前端版本为 `0.1.0+244466b.dirty`。`senior01` 在安装包内登录并打开独立发现页。发布时间、视频时长均显示「不限」，未选择推荐词时「加入搜索词」禁用，底部可返回。四项业务流程在可见 Chrome 的正式业务页面验证，使用本机 Cloud、实际搜索供应商和配置的 AI 服务。

| 流程 | 本轮结果 |
| --- | --- |
| 发现内容 | AI 返回 8 个词。「王者荣耀」首屏 24 条、续页 9 条，切到「原神」保留勾选，成功入池 1 条。支持返回原词继续搜索。 |
| 挖掘策略 | 按目标任务 105 和旧关键词任务 106 分别新增 1 条。修改目标、类目和规则后，任务详情仍显示执行当时的快照。验证了旧策略转换的取消与保存。 |
| AI 填写 | 快速发布生成、采用及草稿重开通过。批次单条切换风格、重置、重新生成和逐字段采用通过。批量覆盖确认后保存，刷新回读的两条描述均与采用值一致。 |
| AI 拆批 | 在专用测试类目中设定 2 条目标，真实模型返回 1 批共 2 条。采用并保存计划 8，刷新后进入对应批次 25，计划关联一致。 |

走查结束后已清理本轮写入的测试数据。数据库复核剩余 11 条业务成片，13 条作品均能关联成片。
