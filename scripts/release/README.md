# 人工提交 Tag 并发布产品 RC

在 Workspace 根目录执行以下命令。先将需要更新的 Cloud、Agent 或 Desktop 源码提交到各自仓库，并推送对应分支；记下准备发布的完整 40 位 commit SHA。已有且无需更新的组件 Tag 可以直接写入产品 Manifest。

## 1. 推送新组件 Tag

脚本按 `config/repository-map.yaml` 找到组件仓库，检查指定 commit 在本地和 GitHub 都存在。预检只读；`--push` 才创建 annotated Tag、推送并回读远端 Tag 对象。以下以 Agent 为例，Cloud、Desktop 将第一个参数分别改为 `cloud`、`desktop`。

```bash
AGENT_COMMIT='在此填写完整40位Agent提交SHA'
uv run scripts/release/submit_component_tag.py agent v0.2.2-rc.4 "$AGENT_COMMIT"
uv run scripts/release/submit_component_tag.py agent v0.2.2-rc.4 "$AGENT_COMMIT" --push
```

若 Tag 已在远端且与本地对象一致，脚本会报告已发布。若 Tag 名称已被其他对象使用，脚本拒绝覆盖。Git 推送超过 45 秒或失败时，脚本会使用已登录的 `gh` 通过 GitHub API 创建相同的 Tag 对象，并再次回读其 SHA。只更新确实变更的组件。

## 2. 推送产品 Tag 并等待发布

把 `releases/manifests/<产品Tag>.yaml` 提交到 Workspace 分支并推送。Manifest 固定三个组件 Tag；产品 Tag 推送会触发唯一的 `.github/workflows/release.yml`，由 CI 构建、打包并发布 Pre-release。

```bash
git push origin HEAD
uv run scripts/release/submit_tag.py v0.1.0-rc.19
uv run scripts/release/submit_tag.py v0.1.0-rc.19 --push --verify
```

产品脚本预检 Manifest 结构、三个远端组件 Tag、当前分支已推送到 origin 和重复 Tag；正式版还要求当前分支为 `main`。`--push` 创建并推送 annotated 产品 Tag；Git 推送失败时也使用相同的 GitHub API 备用路径。`--verify` 等待该 Tag 的 `release.yml` 成功，再从 GitHub Release 下载全部六项资产，检查资产清单、`SHA256SUMS`、`build-info.json` 的产品 Tag，并输出 Windows 安装包 SHA-256。发布任务失败或任一资产不符时命令返回非零。

如果 Tag 已推送而本机等待或下载中断，仅重做只读发布校验：

```bash
uv run scripts/release/submit_tag.py v0.1.0-rc.19 --verify
```

脚本不会自动部署 Cloud 或代替 Windows 真机验收。对 RC17 已发布资产可用 `v0.1.0-rc.17 --verify` 回读校验。

## 版本差异 Review（GitHub Compare）

完整产品差异由四个 GitHub Compare 页面组成。GitHub 的 Compare 和自动生成的 Release Notes 都是单仓能力，没有跨仓聚合页面；发布分支与产品 Tag 指向同一 commit，不增加 diff 信息。

先取两个 Manifest 的组件 Tag：基线用 `git show <上一个产品Tag>:releases/manifests/<上一个产品Tag>.yaml`，本次用工作树中的 `releases/manifests/<本次产品Tag>.yaml`。然后打开：

```text
https://github.com/piqiu96/wt-media-workspace/compare/<上一个产品Tag>...<本次产品Tag>
https://github.com/piqiu96/wt-media-cloud/compare/<上一个cloud组件Tag>...<本次cloud组件Tag>
https://github.com/piqiu96/wt-media-agent/compare/<上一个agent组件Tag>...<本次agent组件Tag>
https://github.com/piqiu96/wt-media-desktop/compare/<上一个desktop组件Tag>...<本次desktop组件Tag>
```

产品 Tag 尚未推送时，Workspace 一栏用 `compare/<上一个产品Tag>...main`；组件 Tag 已在产品 Tag 之前推送，可直接对比。推送产品 Tag 后把 `main` 换成产品 Tag，得到不可变链接。例如 `v0.1.1 → v0.1.2`：

```text
https://github.com/piqiu96/wt-media-workspace/compare/v0.1.1...v0.1.2
https://github.com/piqiu96/wt-media-cloud/compare/v0.1.1-rc.1...v0.1.2-rc.1
https://github.com/piqiu96/wt-media-agent/compare/v0.2.2-rc.3...v0.2.2-rc.4
https://github.com/piqiu96/wt-media-desktop/compare/v0.1.0-rc.8...v0.1.0-rc.9
```

## 官网桌面安装包下载清单

清单 `desktop-downloads.json` 由 CI 在构建期自动生成：正式版（`channel: stable`）的 `release.yml` 在 vite 产出 `web/dist-cloud` 之后、打入 Cloud 包之前，按产品 Tag 生成清单覆盖 `web/dist-cloud/desktop-downloads.json`，随后随 Cloud 包部署到 `current/web/` 生效。RC/预览构建不执行该步骤，预览包保留仓库初始清单。清单仅保存公开 GitHub Release 的 URL，访客下载时直接前往 GitHub；不会下载安装包到 Cloud 服务器。

正式版 CI 校验资产后公开 Release。下载返回 404 时，先从实际站点回读 `/desktop-downloads.json`，对比目标产品 Tag 和三项 URL。用 `gh release view "$PRODUCT_TAG" --repo piqiu96/wt-media-workspace --json isDraft,isPrerelease,assets` 核对正式版已公开、资产名与 URL 相符，再从目标用户网络分别验证下载。

该版本的公开 Cloud origin 见 `releases/manifests/<产品Tag>.yaml` 的 `cloud_origin`。`scripts/release/stage_config.py` 将它写入打包用的 Desktop 和 Agent `cloud.base_url`，并更新 Desktop 的 `browser.csp_connect_src`。现场 profile 决定安装布局和健康探针，站点配置决定 HTTPS 入口。部署和回退见 [Cloud 部署手册](https://github.com/piqiu96/wt-media-cloud/blob/main/deploy/DEPLOYMENT.md)。

RC 与正式包分别取目标环境的 Cloud origin，本机 Agent 与 BitBrowser 连接保留回环边界。使用不可连接的测试地址时，只能验收打包链。数据库、对象存储和平台凭据由 Cloud 服务器受控配置提供，不进入 Manifest、制品或客户端。FFmpeg/FFprobe 只随 Cloud 分发，须记录来源、许可证和 SHA-256。联合构建读取私有组件时只授予所需读取权限。

### 手动兜底

只更新桌面端而不重新部署 Cloud 包，或回滚后需要钉住指定版本时，在服务器上直接运行生成脚本（单文件、纯标准库、无需 `gh`）：

```bash
python3 desktop_downloads.py --tag "${PRODUCT_TAG:?请指定已公开的正式版 Tag}" \
  --output "${WEB_DIR:?请核实当前实际 Web 目录}/desktop-downloads.json"
```

`desktop_downloads.py` 位于 Workspace 仓 `scripts/release/`。执行前从有效 profile 取得 `deploy.install_root`，用 `readlink -f "$INSTALL_ROOT/current"` 和该目录的 `release-info.json` 确认正在提供服务的版本，再按 Cloud 进程启动日志核对 `WEB_DIR`。脚本原子替换清单，Tag 非正式版或目录不存在时保留旧文件。

## 正式版

人工验收确认后，增加 `releases/manifests/vX.Y.Z.yaml`，`channel: stable`，记录固定组件 Tag 和生产环境 Cloud origin。提交并推送 Manifest 后，先按上一节 Review 四个 Compare 页面，再用 `submit_tag.py vX.Y.Z --push --verify` 触发相同的构建和资产校验。

正式版只能从 `main` 提交：`--push` 先创建并推送 `release/vX.Y.Z`（与产品 Tag 同一 commit），再创建并推送产品 Tag。分支或 Tag 已存在且指向同一 commit 时重试幂等；指向不同 commit 时拒绝。发布分支不移动、不删除、不触发工作流；RC 不建发布分支。Tag 仍是唯一发布触发器。正式版工作流先创建 Draft Release 并复验资产名与 SHA256，校验全部通过后**自动公开发布**（`publish-release` job 内 `gh release edit --draft=false --prerelease=false` 并回读断言状态），无需人工执行公开命令；`submit_tag.py --verify` 只核对资产与摘要、不区分草稿与公开状态。正式版从 Tag 重新构建，不把 RC 附件改名；构建期已把对应版本的官网下载清单烙入 Cloud 包，CI 绿即公开，按上一节部署即可。

## 客户端产品版本同步

`release.yml` 仅将已校验的产品 Tag 注入 Desktop 构建：`WT_MEDIA_PRODUCT_TAG`、`WT_MEDIA_DESKTOP_SOURCE_TAG` 和 `WT_MEDIA_DESKTOP_SOURCE_COMMIT`。组件 Tag 不随产品版本重命名，历史 Manifest 也不改写。下一次发布必须选择包含版本覆盖层支持的新 Desktop 组件 Tag，以及包含 Web 版本隐藏规则的 Cloud 组件 Tag；旧组件不支持时构建应失败，不能仅改下载文件名补救。

Desktop 正式 macOS 入口在调用 Tauri CLI 前生成版本覆盖层；Windows 使用 `scripts/build-desktop-environment.py --environment prod --bundles nsis`，同样先生成覆盖层。本地未发布包使用环境构建入口，不提供产品 Tag，得到 dev／test／local 后缀。正式入口缺产品 Tag 时直接拒绝。

打包校验同时核对产品版本与组件来源：macOS 检查应用 Info.plist、`desktop-build.json`、`versions.json` 及挂载的 DMG；Windows 安装回归核对原生程序 ProductVersion、卸载登记 DisplayVersion 和内置来源记录。最终资产汇总再检查 macOS ZIP 内部记录与 Manifest 输入一致。Web 登录页与侧栏不显示版本，官网下载清单仍声明可下载客户端版本。
