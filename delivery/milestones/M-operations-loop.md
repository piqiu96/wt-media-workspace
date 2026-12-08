# M-operations-loop：发布精简、作品升级、互动与复刻闭环

- **状态**：`IN_PROGRESS`（当前验收：[CHG-20261208-004](../active/CHG-20261208-004/change.md)；本阶段切片完结签收后即退场删除）

## 1. 关联基线

- **产品规则**：
  - [第六章：发布管理](../../docs/product/modules/publishing.md)
  - [第七章：作品管理](../../docs/product/modules/works.md)
  - [第八章：互动管理](../../docs/product/modules/interaction.md)
  - [第九章：运营工具](../../docs/product/modules/tools.md)
- **技术设计**：
  - [发布管理工程设计](../../docs/engineering/specs/publishing.md)
  - [作品管理工程设计](../../docs/engineering/specs/works.md)
  - [互动管理工程设计](../../docs/engineering/specs/interaction.md)
- **前端与交付规范**：[前端规范](../../docs/standards/frontend/README.md)、[研发交付流](../../docs/standards/workflow/delivery-workflow.md)

## 2. 本阶段 CHG 切片（主线依次闭环，V1 聚焦百度 + B 站）

### 发布重构
- [ ] [CHG-20261208-001](../active/CHG-20261208-001/change.md)（`VERIFYING`）：
  - **发布批次**：新增 `publication_batch_reservation` 软预占表与选片标灰避重；目标区「按库存均摊」+ 唯一主按钮「自动配对」（保留重配保文案、在线视频预览与双状态分离）；拆掉 `BatchSelectedPreparation.vue` 弹窗套娃，改为平台默认值静默带入 + 表格顶部 3 按钮直刷主表行内 + 一键全部确认；前端筛选下拉消费 `platform-rules` 隐藏小红书。
  - **发布计划**：砍掉全计划冻结、10% 自动推进与「同平台必须连续排列」校验；改为渐进配置、手动逐批「发布」（支持连点排队）、团队按批指派负责人（复用 `batch.operator_id`）及计划内追加补量批次。

### 定时兜底与作品升级
- [ ] [CHG-20261208-002](../active/CHG-20261208-002/change.md)（`VERIFYING`，依赖 `CHG-20261208-001`）：
  - **发布增强**：新增 `scheduled`（已定时待公开）平台定时发布状态与到点公开核验；新增半自动有头「手动发布」兜底（`auto_submit=false` 自动上传填表、人工点最终发布 + 复用「补录结果」）。
  - **作品升级**：拆分 `work_status` 与 `tags_json`；列表新增按播放/点赞/24h 增量排序与多选「批量刷新指标」；复用 `work_metric_snapshot` 物化 `1h/6h/24h` 增量、单作品趋势折线图；扩展百度指标采集并改为「初期加密 + 前快后慢 7 天衰减（爆款 14 天）+ 关机次日单次补采」。

### 互动管理
- [ ] [CHG-20261208-003](../active/CHG-20261208-003/change.md)（`VERIFYING`，依赖 `CHG-20261208-002`）：
  - Cloud `internal/modules/interaction/` + 共用前端（`评论管理` / `互动任务` / `评论模板` 抽屉）+ 作品「评论速览弹窗」；
  - `work_comment` 瘦表 + `extra_json`、近 7 天/爆款评论同步与置顶全量重算清空；团队公共 + 个人私有 `comment_template`（支持一键复制）；
  - `interaction_task` + `interaction_task_item` 主单/明细、结构化 `actions_json`（支持 `target_from_step` 断点防重与原发布账号本人单次 `like / favorite`）、与发布共用 BitBrowser Profile 排他锁及同窗口复用。

### 爆款复刻
- [ ] [CHG-20261208-004](../active/CHG-20261208-004/change.md)（`VERIFYING`，依赖 `CHG-20261208-001`、`002`）：
  - 新增 `作品管理 / 复刻任务`（`work_replication_task` + `work_replication_item`）；
  - 支持内部同源极简微调与外部链接抓取双模式「一次配齐新增」，后台编排 `pending → material_preparing/material_failed → composing/compose_partial → publish_ready → publishing → completed/partial_completed/failed/cancelled`；
  - 支持缺量单独重试、降量发布与「发布」零跳转放行。

### 百家号视频自动预约

- [ ] [CHG-20261208-005](../active/CHG-20261208-005/change.md)（`VERIFYING`，依赖 `CHG-20261208-002`）：百家号自动预约及回执核验已接入，人工提交样本已验证到点公开，待真机验收自动提交。
