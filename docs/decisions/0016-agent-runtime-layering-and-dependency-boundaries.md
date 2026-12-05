# ADR-0016：Agent 运行时分层、平台能力与配置

- Status: Accepted
- 决策沿革：2026-09-23 确立运行时分层与配置；2026-11-19、11-24 的平台能力、发布与原稿核验决议修订了原第 1–3、5 条。下列条款已合并这两次修订。
- 范围：本机 Agent 的装配、执行、协议与配置。Cloud 维护正式业务事实及对外合同。

## Decision

1. **依赖方向。** `bootstrap` 显式装配组件，可直接装配平台和公共服务。`runner` 可直接使用 `platforms`、`services`、`clients`、`executors` 和 `storage`。`platforms` 仅可依赖 `clients`、`services`、`runtime`、`utils`；`services` 可调用 `clients`。`clients` 和 `services` 均不得反向依赖 `platforms` 或 `executors`。允许直接调用所需能力，无逐层转发要求。
2. **职责。** `bootstrap/` 管进程初始化与生命周期；`runtime/` 管 Agent 自身的配置、日志、健康、环境与版本；`local_api/` 提供本机 HTTP/SSE 控制面。`runner/` 管所属领域的领取、身份、授权、Profile 互斥、心跳、恢复和上报；`executors/` 编排具体执行操作；`storage/` 管本地 SQLite、迁移与持久化。`utils/` 只放纯函数。
3. **机器校验。** Agent 的 `tests/test_dependency_boundaries.py` 用 AST 检查层间依赖、逐文件例外及新增依赖边。executor 经 client/service/storage 访问外部系统和存储，不直接调用 HTTP、socket、子进程或 SQLite。平台能力不导入 runner、executor、storage、bootstrap、local_api、Cloud 任务客户端或底层 HTTP/数据库模块。新增能力应通过现有校验，例外不得泛化为整层许可。
4. **协议与公共服务。** `clients/` 封装 Cloud、BitBrowser 与第三方平台的真实协议，返回协议事实或错误。`services/browser/` 管通用会话、CDP 与 Cookie；`services/files/` 管文件落盘及完整性。Agent 自身环境探测归 `runtime/environment.py`。M3 服务端内容发现归 Cloud。
5. **平台业务能力。** `platforms/` 按发布、指定原稿核验等独立能力定义接口，按平台组织完整实现。真实 API 调用仍经 `clients/`。执行控制、依赖限制与恢复边界见下文「平台执行边界」。这取代 2026-09 的“撤销 platforms 目录”。
6. **配置目录。** 运行时只读 `config/`。发布源 `config_online/` 与其文件布局、键集合对应；打包时以发布源替换产物的 `config/`。运行代码不引用发布源，不提供切换目录的环境变量或参数；目录注入限于测试和打包校验。
7. **凭据部署约束。** 2026-09 的决定允许私有发布替换源携带发布凭据，分发限于受控 Agent 产物，凭据不得进入公开产物或日志。此许可不代表加载器会读取 TOML 中的敏感字段。Agent 当前忽略这些字段，`runtime_token` 仅从环境注入；登录会话换取的 Agent Token 仅在 Tauri/Agent 内存中传递，不随包分发，也不落盘。配置目录说明与加载器分别核对部署约束和实际取值。
8. **配置值优先级。** 对支持覆盖的普通配置项，环境变量 > 配置文件 > 默认值。环境变量由 `runtime/config.py` 统一读取；仅环境注入的敏感字段遵循第 7 条。值的覆盖不改变第 6 条的唯一运行时目录。
9. **数据位置。** 持久数据、日志与版本状态按运行时数据目录布局管理；配置随产物交付。用户数据与应用配置独立。
10. **健康检查。** 保留 `/healthz` 的既有响应；`GET /api/v1/health` 提供 Agent 版本、运行及 Cloud、BitBrowser、存储状态。探测不得向外部系统写入或发送心跳。
11. **装配范围。** 使用显式有序装配；不引入通用工作流、插件系统、事件总线、DI 容器或服务定位器。

## 平台执行边界

- **发布。** `platforms/publish.py` 定义 `Publisher`、`PublishPayload`、`PublishReceipt`、`PublishControl`。能力输入不暴露 Playwright Page、Cloud Token、任务模型或 SQLite。以百度为例，`platforms/baidu/publisher.py` 组织上传、文案与表单校验、提交及回执，内部实现可以组合 API 和浏览器。浏览器发布使用 `PublishMethod.BROWSER`，不支持的方法在外部动作前拒绝。新能力单独定义协议，不向 Publisher 添加无关操作。
- **提交与恢复。** runner 注入必填的准备完成、提交前许可回调。初次实读 UID 匹配后才持久化并报告 ready，上传后再次核对 UID。一次最终提交须先通过 Cloud 提交屏障。Playwright 操作留在同一执行线程，心跳传递停止信号。runner 负责现场关闭核实、保存原结果与恢复补报；浏览器断开不能证明现场关闭，旧检查点不授权重放，未知结果不自动重试或切换投稿通道。
- **指定原稿核验。** `platforms/publication_check.py` 是独立接口。以百度为例，`platforms/baidu/publication_check.py` 组织 API 查询、浏览器降级及匿名公开证据。通道选择归平台实现；runner 提供受控资源入口并保留授权、互斥、持久化和上报。`services/browser/session.py` 在打开只读 Profile 前清除旧关闭证据；打开结果不明时不得接管或盲目关闭。可复用真实共享的身份读取；单项内部解析、校验不要求另设对外能力。

正式发布状态、回执与公开作品的区别见[发布工程设计](../engineering/specs/publishing-management.md)。分层调整不改变 Cloud 提供方合同。
