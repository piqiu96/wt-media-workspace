---
id: CHG-20261223-001
parent: delivery/milestones/M-works-interaction-v1.md#1-切片看板与依赖顺序
status: IMPLEMENTING
depends_on: []
affected_repos: ["wt-media-cloud"]
risk: L
---

# CHG-20261223-001：清理 web/example 退役旧原型并收口公共组件活画廊

## Change
### 1. 目标与硬边界
- **交付结果**：删除 `web/example/proto/` 下 4 个已转正退役旧原型目录与废弃测试脚本，把 `web/example/` 入口收口为直达 `common/` 活画廊，确保 `dev:example / build:example / test:example / test:common-browser` 全绿。
- **文件白名单**：`wt-media-cloud/web/example/`（不含 `common/` 业务场景删减）、`wt-media-cloud/web/package.json`、`wt-media-cloud/web/scripts/test-publishing-browser.mjs`。
- **明确不改**：严禁删除或破坏 `web/example/common/` 活画廊 5 场景、`web/src/` 正式业务代码、`web/vite.config.example.js` 端口与本地文档只读挂载能力。
- **兼容策略**：`无兼容`
- **DELETE LIST（`grep` 归零）**：
  - 目录：`web/example/proto/content-mining/`、`web/example/proto/publishing-design/`、`web/example/proto/personal-settings/`、`web/example/proto/legacy-ui/`
  - 文件：`web/example/publishing-preview.mjs`、`web/scripts/test-publishing-browser.mjs`
  - 脚本：`package.json` 中 `test:publishing-prototype`、`test:publishing-plan`、`test:publishing-browser`
  - 归零关键词：`publishing-design`、`content-mining`、`personal-settings`、`legacy-ui`、`publishing-preview`
- **关联基线**：`docs/standards/frontend/README.md`、`docs/devops/README.md`

### 2. 接口字段、标杆与实现骨架
- **表与接口字段**：无
- **UI 参考标杆**：`wt-media-cloud/web/example/common/Gallery.vue`（移除顶部「返回原型工作台」死链，`/example/` 默认直达 `/example/common/`）
- **实现骨架**：无

## Done When
### 3. 按序执行任务（Contract -> Provider -> Consumer）
- [ ] Task 1 (`wt-media-cloud`)：删除 `DELETE LIST` 中的 4 个 `proto/` 目录、2 个预览/测试脚本与 `package.json` 3 条废弃脚本；保留空的 `web/example/proto/README.md` 说明规则。
- [ ] Task 2 (`wt-media-cloud`)：收口 `web/example/App.vue`、`preview.mjs`、`operations-preview.mjs`、`navigation.js`、`preview.test.mjs`、`README.md` 与 `common/Gallery.vue`，使其仅依赖 `common/`；实跑验证：
  `cd web && npm run test:example && npm run build:example && npm run test:common-browser` 且 `grep -rn -E "publishing-design|content-mining|personal-settings|legacy-ui|publishing-preview" example/ package.json` 归零。

### 4. 执行回执与 doc-delta（由执行端客观回填，严禁修改 docs/）
- **改动与实跑证据**：待填写（文件清单 + 真实命令与退出码）
- **doc-delta**：无
