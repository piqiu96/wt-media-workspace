<!-- governance: class=stable default_load=task -->

# Web 与 Desktop 共源双模前端架构

本文规定 `wt-media-cloud/web` 单一 Vue 3 工程如何同时装配并构建出 **Cloud Web** 与 **Tauri Desktop** 两个独立前端应用，以及前端模块分层、本机能力桥接与跨仓构建锁定规则。视觉 Token、页面布局与交互反馈规范见 [前端规范](../../standards/frontend/README.md)。

---

## 1. 一套源码，两个独立装配应用

项目不维护两套业务前端源码，也不在 `wt-media-desktop` 存放 Vue 页面。全部 Vue 源码统一位于 `wt-media-cloud/web/`，通过双入口构建出两个独立产物：

| 维度 | Cloud App (`apps/cloud`) | Desktop App (`apps/desktop`) |
| :--- | :--- | :--- |
| **运行宿主** | 浏览器直连 Cloud | Tauri 2 WebView + 本机 Rust Bridge + Local Agent |
| **入口与构建** | `index.cloud.html` $\rightarrow$ `npm run build:cloud` $\rightarrow$ `dist-cloud/` | `index.desktop.html` $\rightarrow$ `npm run build:desktop` $\rightarrow$ `dist-desktop/` |
| **共享业务层** | 共用 `modules/*`（工作台、挖掘、素材、合成、成片、发布、账号、任务、作品）与 `shared/*` | 同左（复用 80%～90% 页面、Store 与 API 客户端） |
| **平台独有页** | 用户/角色权限、云端系统设置、合成自动策略与 Cloud Worker 管理 | Local Agent 状态、本地日志、环境检测、本地设置、客户端检查更新 |

> **关键认知**：Desktop 前端静态资源在打包期打入安装包（由 Workspace `scripts/build-desktop-frontend.sh` 复制至 `wt-media-desktop/.generated/frontend`），**不会随 Cloud Web 部署自动热更新**。因此 Cloud API 变更必须向下兼容已发布客户端版本范围（见 [契约兼容策略](../../contracts/compatibility-policy.md)）。

---

## 2. 前端内部四层目录与依赖方向

```text
wt-media-cloud/web/src/
├── apps/
│   ├── cloud/          # Cloud 入口、router.ts、menu.ts、CloudLayout、云端管理独有页
│   └── desktop/        # Desktop 入口、router.ts、menu.ts、DesktopLayout、runtime/、本地独有页
├── modules/            # 共享业务域（按用户任务划分，通过 index.ts 暴露公共接口）
├── shared/             # 纯通用基础层（ui/、layouts/、api/、runtime/接口、styles/、utils/）
└── generated/api/      # 从 wt-media-cloud/contracts/ 自动生成的客户端与类型（严禁手改）
```

### 依赖红线

- **单向依赖**：仅允许 `apps -> modules -> shared` 及 `apps -> shared`；严禁反向依赖或跨业务模块直接穿透内部私有文件。
- **`shared` 纯净性**：`shared` 严禁包含具体业务逻辑，且**严禁导入 `@tauri-apps/*`、`invoke(...)`、本地文件路径、进程/托盘/更新或 Local Agent 相关实现**。
- **路由隔离**：`apps/cloud/router.ts` 与 `apps/desktop/router.ts` 各自组合「共享业务路由 + 本端独有路由」，禁止用单张大路由表堆砌 `desktopOnly` 守卫。
- **公共枚举文案**：API 与数据库只存稳定英文枚举码；跨端中文展示名统一收敛在 `src/shared/utils/`（如 `platforms.js` 的 `PLATFORM_LABELS`），禁止各页面散写映射。

---

## 3. Web / Desktop 差异能力与 Tauri 桥接规范

1. **禁止在共享业务页面散写 `if (isDesktop)` 或裸调 `invoke()`**。
2. **Capability / Runtime 注入**：
   - 在 `shared/runtime/` 定义平台无关接口（如 `RuntimeCapabilities`、`openLocalFolder`、`openLocalLog`、`executeLocalTask`）；
   - Web 端注入受限/空实现，Desktop 端在 `apps/desktop/runtime/` 实现 Tauri 调用封装；
   - 两端操作差异小时共用页面靠 `capabilities` 控制按钮显隐；差异大时提取「共享业务组件 + Cloud/Desktop 薄包装页」，禁止整页复制。
3. **Desktop 本机调用固定分层链路**：
   ```text
   Vue 页面
   → Desktop Feature Service
   → apps/desktop/runtime/*-runtime.ts（封装命令名、参数转换与统一错误）
   → wt-media-desktop/src-tauri/src/commands/*.rs（参数校验与转发）
   → wt-media-desktop/src-tauri/src/services/*（真正访问 OS / 进程 / Local Agent）
   ```
4. **运行时 Cloud 地址解析**：打包后的 Desktop 客户端**禁止在前端 JS Chunk 中硬编码回环 API 地址**，必须在启动挂载前通过 Tauri `get_public_config`（读取包内 `desktop.production.toml` 的 `cloud.base_url` 与 `environment`）注入运行源及品牌标识，并与 Tauri `csp_connect_src` 及服务端 CORS 保持一致。

---

## 4. 技术栈锁定与构建契约

| 维度 | 强制选型与约束 |
| :--- | :--- |
| 核心栈 | Vue 3 + Vite + Pinia + TDesign Vue Next + TDesign Icons + Apache ECharts |
| 组件库唯一性 | **TDesign Vue Next 是唯一通用 UI 组件库**，严禁混入 Element Plus / Ant Design / Naive UI 等第二套组件库 |
| 包管理 | `wt-media-cloud/web` 固定使用 `npm`（以 `package-lock.json` 为准，CI 执行 `npm ci`） |
| Tauri 构建键契约 | `wt-media-desktop/src-tauri/tauri.conf.json` 固定 `frontendDist: "../.generated/frontend"`，桌面 Vite 配置严禁外部化 `@tauri-apps/api/core` |
| 发版版本溯源 | 产品版本与三端组件 Tag 唯一由 Workspace `releases/manifests/<product_tag>.yaml` 锁定，构建期注入 `WT_MEDIA_PRODUCT_TAG` 等环境变量生成客户端 `versions.json` |
