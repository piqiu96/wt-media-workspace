<!-- governance: class=stable default_load=task -->

# 运行与部署导航

## 本地启停与监听

在 Workspace 根运行 `bin/control.sh start` 重建并启动本地环境，`bin/control.sh status` 查看进程、探针地址与结果，`bin/control.sh stop` 停止本轮服务。按启动输出找到 Cloud Web，在 `/home` 查看官网，在 `/` 登录业务端。桌面开发窗口使用自己的前端服务，安装包加载随包静态资源。

根据状态和启动日志找到本次 PID。macOS 用 `lsof -nP -a -p <PID> -iTCP -sTCP:LISTEN`，Linux 用 `ss -ltnp`，分别核对 IPv4、IPv6 的绑定接口与端口。通配地址会接受来自其他接口的连接。HTTP 探针只能证明该请求路径可达，还要确认响应来自预期实例。

| 服务 | 配置归属与实际核验 |
| --- | --- |
| Cloud API | Cloud `config/app.toml` 和发布模板 `config_online/app.toml` 的 `server.http_addr` 配置回环监听。用服务 PID 核对绑定，再从该地址检查 `/healthz` 与 `/api/v1/health`。线上另查站点转发和业务授权。 |
| Cloud Web 与 Desktop 开发前端 | 在 Cloud `web/` 分别运行 `npm run dev` 和 `npm run dev:desktop`。两者的回环监听和 `/api` 代理分别归 `web/vite.config.js`、`web/vite.config.desktop.js`。按 Vite 输出访问，Desktop 的 `src-tauri/tauri.conf.json` 中 `build.devUrl` 应匹配桌面服务。 |
| Cloud 公共组件活画廊与原型预览 | 从 Workspace 根执行 `python3 scripts/wt.py dev example`，按输出打开公共组件活画廊（`/example/common/`）。Cloud `web/vite.config.example.js` 定义独立开发及预览监听，`web/example/preview.mjs` 限定本地文档挂载并拒绝 `/api`。画廊直接运行正式 `src/shared/ui/` 并使用模拟数据。 |
| 独立 Local Agent | Agent `config/agent.toml` 中 `local_api.host/port` 默认绑定回环。`src/wt_media_agent/runtime/config.py` 处理覆盖，`bootstrap/local.py` 使用有效配置启动。按本机隔离要求检查独立进程的监听、`/healthz` 和受保护操作的身份与权限。 |
| Desktop 受管 Sidecar | Desktop `src-tauri/src/config.rs` 按构建环境选端口并校验回环 host。`src-tauri/src/sidecar/mod.rs` 传递实际地址和本次 token。核对桌面实例、子进程监听、就绪报告与受控桥的鉴权结果。Sidecar 仅向本机开放，诊断记录不含 token。 |
| BitBrowser | Agent `config/agent.toml` 的 `bitbrowser.api_url` 及其环境覆盖指定客户端连接目标。本地接法使用回环。检查 BitBrowser 自身的本机 API 设置和进程监听，再用 Agent 状态确认连接。仅能访问探针时，局域网暴露情况待核实。 |
| MySQL | Cloud `config/database/primary.toml` 维护本地数据库连接。核对该配置、数据库监听和迁移结果。脚本中的环境变量声明需要与服务启动日志及实际配置分别核对。 |

## 排障

| 症状 | 核对顺序 |
| --- | --- |
| 本地启动失败 | 先看 `bin/control.sh status` 和失败服务的启动日志，再按上节核对监听 PID、接口与端口，最后向该实例发健康请求。Worker 查进程状态，受管 Agent 通过 Desktop 检查带鉴权的就绪结果。 |
| 线上 Cloud 不可达 | 从[Cloud 部署手册](https://github.com/piqiu96/wt-media-cloud/blob/main/deploy/DEPLOYMENT.md)的「部署后验收」检查现场进程与有效 profile 的 `health_url`，再从外部按站点配置访问 `/home` 和 `/api/v1/health`。内侧健康而外侧失败时查域名、TLS 与站点转发。生产实际监听和进程以现场状态为准。 |
| 登录被拒绝 | 按 Cloud 部署手册「路径解析与环境变量」定位有效日志目录。在 `app.log` 内按请求路径查看登录失败的 `module=identity action=login result=failed` 或受保护请求的 `module=auth result=denied`，结合 `reason=` 区分凭据缺失、失效与权限拒绝。启动阶段查进程管理器标准输出。 |
| 官网下载 404 | 从站点回读 `/desktop-downloads.json`，将版本与目标产品 Tag 对齐。按[发布说明](../../scripts/release/README.md#官网桌面安装包下载清单)核对 Release 已公开、三项 URL 的资产名称及实际下载，再决定重新部署清单或恢复指定版本。 |
| 安装包连不上 Cloud | 核对已安装的产品版本、相应 Manifest 的 `cloud_origin`，再查 Desktop 启动日志所选 TOML 的 `cloud.base_url` 和实际请求目标。先验 Cloud 健康，再用该平台 WebView 的真实 Origin 做预检，核对 Cloud `internal/middleware/cors.go` 返回的允许来源与凭据头，以及 Desktop `src-tauri/src/bootstrap.rs` 生效的 CSP 连接限制。最后检查登录与业务权限；版本不符时安装对应产品包。打包操作见 Desktop README。 |

## 监听或代理目标变更

按连接方向逐项核对，部署站点或版本公开 origin 仅在对应入口也发生变化时调整。

- Cloud 核对两套 `app.toml`、两个正式 Vite 服务的代理目标，以及 `scripts/local-env.sh`、`scripts/verify-health.sh`、`scripts/dev/build-release-linux.sh` 的探针。原型使用自己的监听入口。
- Desktop 核对有效 TOML 的 `cloud.base_url`、`browser.csp_connect_src`，以及 `src-tauri/src/bootstrap.rs` 和 `config.rs` 的相关测试。Agent 核对 `config/agent.toml`、发布替换源 `config_online/agent.toml` 和 `src/wt_media_agent/runtime/constants.py` 中的连接回退。
- Workspace 核对 `scripts/dev/local_env.py`、`scripts/verify/verify_m3_acceptance.py`、`config/release-matrix.yaml`、环境启动 Skill 和 `tests/test_release_stage_config.py` 的探测及构建消费。运行 `bin/control.sh restart` 后复查 `status`、监听 PID、代理请求及安装包连接。

## 发布与现场部署

[Workspace 发布工具](../../scripts/release/README.md)负责 Manifest、Tag、制品校验及下载清单恢复。[Cloud 部署手册](https://github.com/piqiu96/wt-media-cloud/blob/main/deploy/DEPLOYMENT.md)负责现场 profile、制品预检、切换、验收与回退。发布版本的公开 origin、服务器上当前安装的版本和站点实际转发目标需分别核对。
