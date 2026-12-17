# M-platform-runtime：平台执行引擎统一重构（API / 浏览器双模）

- **状态**：`IN_PROGRESS`（全部三阶段切片 `CHG-20261211-001` / `002` / `003` 已进入 `VERIFYING`，待分支 `feat/platform-runtime-unification` Review 签收合入后退场）

## 1. 关联基线

- **架构决策**：[ADR-0001：平台依赖能力统一执行架构](../../docs/decisions/0001-platform-runtime-unification.md)
- **技术设计**：
  - [平台执行引擎工程设计](../../docs/engineering/specs/infra-platform-runtime.md)
  - [发布管理工程设计](../../docs/engineering/specs/spec-04-publishing.md)
  - [作品管理工程设计](../../docs/engineering/specs/spec-05-works.md)
  - [互动管理工程设计](../../docs/engineering/specs/spec-06-interaction.md)
  - [社媒账号工程设计](../../docs/engineering/specs/spec-01-social-accounts.md)
- **研发规范**：[研发交付流](../../docs/standards/workflow/delivery-workflow.md)

## 2. 本阶段 CHG 切片（三阶段有序推进）

### 阶段一：底座收敛与目录重构
- [ ] [CHG-20261211-001](../active/CHG-20261211-001/change.md)（`VERIFYING`，纯 `wt-media-agent` 内部重构，零跨仓契约破坏）：
  - 抽象 `drivers/browser/`（包装现有 `BitBrowserClient`，预留 `LocalBrowserDriver`）；
  - 建立 `platforms/core/`（`BasePlatformApiClient` + 双模 `HttpTransport`、`ProxyResolver`、`DomOperator`、降级编排器、`PlatformRegistry`）；
  - 合并 `clients/{baidu,bilibili}` 与 `platforms/{baidu,bilibili}`，消除全部跨平台 import 与裸 `urllib`；抽离 `baidu/bilibili` 投稿页元素选择器与原子操作至各自 `dom/` 目录；
  - 修复 B 站指标采集（`curl_cffi` + 真指纹 + 访客 `buvid3` + 复用所属 Profile 代理 + 随机抖动），将百度指标采集与百/B 站身份校验统一迁至 `DIRECT_API -> BROWSER_API`（恒无头），并通过实测探针修正百度创作者身份接口口径（冗余保留旧通行证 UID）。

### 阶段二：真实平台探针与评论/互动 API 双模落地
- [ ] [CHG-20261211-002](../active/CHG-20261211-002/change.md)（`VERIFYING`，同分支 `feat/platform-runtime-unification` 推进）：
  - 以授权测试账号完成 B 站 WBI 评论读取与百家号创作者评论列表只读探针；
  - 落地 `platforms/bilibili/wbi.py`、B 站/百家号评论与互动原子 API，升级 `InteractionLoop` 为无窗 `DIRECT_API` 优先 → 无头 `BROWSER_API` 自愈回刷双模执行，保留 `dom/interaction_page.py` 兼容回退。

### 阶段三：按需演进扩展与旧代码退场
- [ ] [CHG-20261211-003](../active/CHG-20261211-003/change.md)（`VERIFYING`，同分支 `feat/platform-runtime-unification` 推进）：
  - 旧代码退场（删除冗余 `services/browser/http.py`、清理过期导入）；
  - `LocalBrowserDriver` 完整落地与真机 Chromium 测试；
  - Cloud 代理管理 `usage_type = anonymous_pool` + Agent `AnonymousPoolProxyResolver` 接线；
  - B 站 UPOS `DIRECT_API` 可选高速投稿 + 创作者列表批量指标；
  - 小红书（`platforms/xhs/`）完整对称自治包开放（零改动 `runner/`）。
