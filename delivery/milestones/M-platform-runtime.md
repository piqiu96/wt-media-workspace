# M-platform-runtime：平台执行引擎统一重构（API / 浏览器双模）

- **状态**：`IN_PROGRESS`（当前切片：[CHG-20261211-001](../active/CHG-20261211-001/change.md)；本阶段完结签收后即退场删除）

## 1. 关联基线

- **架构决策**：[ADR-0001：平台依赖能力统一执行架构](../../docs/decisions/0001-platform-runtime-unification.md)
- **技术设计**：
  - [平台执行引擎工程设计](../../docs/engineering/specs/platform-runtime.md)
  - [发布管理工程设计](../../docs/engineering/specs/publishing.md)
  - [作品管理工程设计](../../docs/engineering/specs/works.md)
  - [互动管理工程设计](../../docs/engineering/specs/interaction.md)
  - [社媒账号工程设计](../../docs/engineering/specs/social-accounts.md)
- **研发规范**：[研发交付流](../../docs/standards/workflow/delivery-workflow.md)

## 2. 本阶段 CHG 切片（三阶段有序推进）

### 阶段一：底座收敛与目录重构
- [ ] [CHG-20261211-001](../active/CHG-20261211-001/change.md)（`IMPLEMENTING`，纯 `wt-media-agent` 内部重构，零跨仓契约破坏）：
  - 抽象 `drivers/browser/`（包装现有 `BitBrowserClient`，预留 `LocalBrowserDriver`）；
  - 建立 `platforms/core/`（`BasePlatformApiClient` + 双模 `HttpTransport`、`ProxyResolver`、`DomOperator`、降级编排器、`PlatformRegistry`）；
  - 合并 `clients/{baidu,bilibili}` 与 `platforms/{baidu,bilibili}`，消除全部跨平台 import 与裸 `urllib`；抽离 `baidu/bilibili` 投稿页元素选择器与原子操作至各自 `dom/` 目录；
  - 修复 B 站指标采集（`curl_cffi` + 真指纹 + 访客 `buvid3` + 复用所属 Profile 代理 + 随机抖动），将百度指标采集与百/B 站身份校验统一迁至 `DIRECT_API -> BROWSER_API`（恒无头），并通过实测探针修正百度创作者身份接口口径（冗余保留旧通行证 UID）。

### 阶段二：真实平台探针与评论/互动 API 双模落地（待阶段一合入后切票）
- 承接原 `M-operations-loop` 遗留的真实平台验收项：以授权测试账号完成 B 站评论/互动 API（WBI + CSRF + 收藏 + 创作者列表批量指标）与百家号创作者评论接口探针；
- 以 `api.py` + 无头 `BROWSER_API` + 真实 `dom/interaction_page.py` 替换当前假 ARIA DOM 夹具实现，并完成真实平台评论同步、回复、置顶/取消置顶、删评、点赞/收藏与百家号自动预约真机验收。

### 阶段三：按需演进扩展（待阶段二稳定后按需立项）
- 按实际业务量级择机接入：`LocalBrowserDriver` 完整落地、Cloud 代理管理 `usage_type = anonymous_pool` 接入 `ProxyResolver`、B 站 `DIRECT_API`（参考 `biliup` UPOS）可选高速投稿、小红书（`platforms/xhs/`）适配开放。
