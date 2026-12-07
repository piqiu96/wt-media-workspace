---
name: flow-release
description: 从 main 冻结并发布多仓产品版本（RC 或正式版）：对比版本差异、推送不可变组件 Tag、编写产品 Manifest、触发 CI 打包并校验全平台产物资产。
---

# 多仓产品版本发布与校验（Flow Release）

日常开发合入 `main` 与产品发版严格分离。仅当需要构建跨平台客户端安装包或发布 RC / 正式版时，在 Workspace 根目录按本流程执行（详细底层机制见 `scripts/release/README.md`）。

---

## 1. 发版前门禁检查

1. **确认分支干净与同步**：四个仓库（`workspace`、`cloud`、`agent`、`desktop`）均已合入本次拟发版代码，`main` 与远端 `origin` 同步且无未提交脏改动。
2. **识别变更组件**：读取上一个产品版本的 `releases/manifests/<prev_tag>.yaml`，对比各运行仓最新 `main` HEAD：
   - 无代码变更的组件直接复用上一版组件 Tag；
   - 有代码变更的组件记录完整 40 位 commit SHA，准备打新组件 Tag（Tag 一旦推送不可移动或覆盖）。

---

## 2. 四步标准发布流水线

### 步骤 1：推送变更组件不可变 Tag
对本次有变更的运行仓（`cloud` / `agent` / `desktop`）先做只读预检，再加 `--push` 推送 annotated Tag：
```bash
uv run scripts/release/submit_component_tag.py <cloud|agent|desktop> <component_tag> <40位SHA>
uv run scripts/release/submit_component_tag.py <cloud|agent|desktop> <component_tag> <40位SHA> --push
```

### 步骤 2：生成产品 Manifest 并审查四仓 Compare 差异
1. 新建 `releases/manifests/<product_tag>.yaml`（指定 `channel: rc` 或 `stable`、固定三端组件 Tag 与目标环境 `cloud_origin`），提交并推送至远端（正式版 `stable` 必须在 `main` 分支提交）。
2. 输出四仓不可变 GitHub Compare URL 供人工快速核对差异范围：
   - `wt-media-workspace/compare/<prev_product_tag>...main`
   - `wt-media-cloud/compare/<prev_cloud_tag>...<new_cloud_tag>`
   - `wt-media-agent/compare/<prev_agent_tag>...<new_agent_tag>`
   - `wt-media-desktop/compare/<prev_desktop_tag>...<new_desktop_tag>`

### 步骤 3：推送产品 Tag 并等待 CI 构建与资产校验
```bash
uv run scripts/release/submit_tag.py <product_tag>
uv run scripts/release/submit_tag.py <product_tag> --push --verify
```
- `--push`（`stable` 通道会先建同名 `release/<product_tag>` 分支）推送产品 Tag 触发 `.github/workflows/release.yml`；
- `--verify` 等待 CI 完成，自动下载全部发布资产，核验 `SHA256SUMS`、`build-info.json` 与产品版本号一致性。

### 步骤 4：目标环境部署与真机冒烟确认
- CI 构建成功不等于线上部署完成：按 Cloud 部署手册完成服务端更新，正式版核对站点 `/desktop-downloads.json` 下载链接可达；
- 若发版后发现缺陷，**严禁删除或覆盖已推 Tag**——回 `main` 修复后递增新 RC 序号或新版本号重走上述流程。
