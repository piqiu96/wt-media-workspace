---
name: wt-env-up
description: 确定性拉起并校验 WT Media 本地全端运行环境（Cloud、Local Agent、BitBrowser、Desktop 开发服务或打包 DMG），消除陈旧残留进程与错库隐患。
---

# WT Media 本地全端环境确定性拉起（WT Env Up）

在开始跨端联调、真实浏览器/桌面端走查或安装包验收前使用，确保所有运行进程均基于**最新源码、唯一固定数据库、无僵尸旧进程**。

---

## 1. 前置不变量检查

1. **四仓齐全**：通过 `config/repository-map.yaml` 确认 `wt-media-cloud`、`wt-media-agent`、`wt-media-desktop`、`wt-media-workspace` 路径有效。
2. **唯一固定数据库 DSN**：核对 Cloud `config/database/primary.toml`，始终使用唯一固定库 `wt_media_cloud`（严禁切往 `wt-media-cloud`、`wt_media_acceptance` 等历史库）。
3. **BitBrowser 连通性**：核对 Agent `config/agent.toml` 中 `bitbrowser.api_url`，确认本机比特浏览器已启动且 Local API 监听可达。

---

## 2. 确定性拉起与新鲜度门禁（Freshness Gate）

日常可通过根目录 `bin/control.sh start` / `bin/control.sh status` / `bin/control.sh verify` 操作；当代码刚更新或出现“接口通但界面报错”时，必须强制执行新鲜度核验：

1. **清理陈旧进程**：不要因为 `/health` 返回 200 就信任旧进程！比对运行进程启动时间与所属仓 `git log -1 --format=%ci`，凡早于最新源码提交的 Cloud / Worker / Local Agent / 旧挂载 `wt-media-desktop-shell` 进程一律先停止清理。
2. **按序从最新源码拉起**：
   - Cloud 数据库迁移（`wt-media-cloud/scripts/migrate.sh`）与主服务（`go run ./cmd/server`）及 Compose Scheduler / Worker；
   - Local Agent 正式入口（`wt_media_agent.local_main`，带 `WT_MEDIA_AGENT_RUN_RUNNER=true`，勿仅起健康占位服务）；
   - 前端开发服：在 `wt-media-cloud/web/` 启动 Web（`npm run dev`）与 Desktop（`npm run dev:desktop`）；
   - 如需验证桌面安装包：执行 `bash scripts/build-desktop-frontend.sh` 构建复制前端产物，再运行 `cargo tauri build --bundles dmg --no-sign` 并挂载新生成的 DMG（卸载旧挂载时仅清理当前任务私有挂载点，勿误卸用户无关镜像）。
3. **必过验证门禁**：
   - Cloud `GET /api/v1/health` 返回 `{"errcode":0}`；
   - Agent `GET /healthz` 与 `GET /api/v1/status` 中 `bitbrowser_status == "normal"`；
   - 打包版 Desktop 静态资源不含硬编码回环 API 地址（运行源由 `desktop.production.toml` 的 `cloud.base_url` 经 `get_public_config` 注入，且与 `csp_connect_src` 及 Cloud CORS 一致）；
   - 登录冒烟：`POST /api/v1/auth/login`（带 `replace_existing: true`）返回 `errcode 0`。

---

## 3. 常见桌面端故障速查

- **界面报 `服务器返回格式错误`**：打包版未拿到 `get_public_config` 注入的 `cloud.base_url`，误将相对 `/api/v1` 发往 Tauri 静态资源协议。
- **报 `errcode 11001 请先登录或凭证已过期`**：账号密码错误或被停用（非单纯会话超时），通过管理员重置密码接口恢复。
- **报 `errcode 20010 当前账号已在其他位置登录`**：正常单会话互斥保护，前端确认后带 `replace_existing: true` 重发即可。
- **curl 通但桌面包不通**：核查桌面包 `csp_connect_src`、WebView Origin 预检 CORS 头，以及后台是否挂着未重启的旧 `go run` 进程。
