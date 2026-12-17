<!-- governance: class=stable default_load=task -->

# 前端视觉与样式规范（Visual & Tokens）

本卡仅规定 **CSS 复用层级、颜色/字号/间距 Token、组件视觉等级与样式红线**。前端双模架构见 [共源双模架构](../../engineering/architecture/arch-frontend-dual-runtime.md)，页面分区与容器选型见 [页面布局规范](page-layout.md)，点击与反馈行为见 [交互与反馈规范](interaction-feedback.md)。公共组件活画廊位于 Cloud [web/example/common/](https://github.com/piqiu96/wt-media-cloud/blob/main/web/example/common/README.md)（直接运行正式 `src/shared/ui/` 与主题样式，禁止保留与现行规范冲突的原生 HTML/CSS 示例）。

---

## 1. 五层样式复用顺序与硬禁令

编写或修改任何 Vue 页面样式前，必须按 **1 $\rightarrow$ 5** 顺序查找复用，**严禁跳过前四层直接在页面手写大量私有 CSS**：

1. **TDesign Vue Next 原生组件与属性**（唯一通用组件库，配 `TDesign Icons` + `ECharts`）；
2. **项目语义 Token**（`src/shared/styles/tokens.css` 与 `tdesign-theme.css`）；
3. **跨页面共享 UI 组件**（`src/shared/ui/`，见下表）；
4. **业务模块内复用组件**（`src/modules/<domain>/components/`）；
5. **页面局部样式**（仅限当前页独有列宽、局部 Grid/Flex 微调）。

### 现有 `src/shared/ui/` 优先复用清单

| 组件 / 样式入口 | 职责边界（纯视图容器，不持有业务权限与接口调度） |
| :--- | :--- |
| `resource/ResourceOverlay.vue` | 统一 Dialog / Drawer 标题、间距、正文滚动、Footer 与提交中防误关保护 |
| `resource/ResourceForm.vue` / `ResourceSection.vue` / `ResourceRepeaterCard.vue` | 纵向标签表单（`14px/400` 字段标签）、全站统一左蓝竖条一级分块（纯标题，禁拼状态与字段）与外白内灰二级嵌套重复容器 |
| `resource/ResourceDateTime.vue` / `ResourceDateRange.vue` | 统一日期时间与日期区间选择控件（底层复用 TDesign DatePicker） |
| `resource/ResourceDetailPage.vue` | 独立详情页容器（纯单一页面标题、唯一 `#alert` 槽与吸底返回） |
| `resource/ResourceNameLink.vue` | 统一实体点击触发器（严格零水平内边距，区分 `navigate` 路由跳转与 `preview` 原地弹层） |
| `resource/ResourceSelectionToolbar.vue` / `ResourceRowActions.vue` | 表格多选批量栏 / 行内文字操作列（配 `opColumnWidth` 计算列宽） |
| `resource/ResourceNotice.vue` / `ResourceEmptyState.vue` / `ResourceProgress.vue` | 静态轻说明与影响摘要 / 空态恢复入口 / 百分比与分子分母进度条 |
| `feedback/*` (`toast` / `FeedbackDialog` / `FormError` / `FeedbackAlert` / `OperationProgressDialog`) | 全站统一反馈出口（`FeedbackAlert` 统一 `14px/22px` 柔和语义浅底、`8px` 圆角、行动入口右对齐无下划线）与有限批量现场进度结果弹窗 |
| `styles/resource-data-table.css` | 显式 `resource-data-table` 接入的表格表头、边距、悬停与数值对齐适配 |

### 样式红线（Don't）

- **禁止**引入第二套 UI 库，或无意义重包 `MyButton` / `MyInput` / `MyTable`；
- **禁止**在业务界面使用浏览器原生表单与折叠控件（`<input>`（除 `type="file"`）、`<select>`、`<textarea>`、`<details>`），一律使用 TDesign Vue Next 或 `src/shared/ui/` 公共组件；
- **禁止**在业务页散落硬编码十六进制色值、大量 `!important` 或强依赖 TDesign 易变内部 `.t-*` DOM 结构暴力覆写尺寸；
- **禁止**跨变体越权覆写公共组件样式（例如页脚动作区样式不得溢出污染表单正文内 `outline / dashed / text` 按钮）；同类基础输入保持全站单一默认形态（后台数值输入统一 `theme="normal"` 纯输入，不附带无意义步进按钮）；
- **禁止**使用大面积高饱和渐变、发光、毛玻璃或重阴影（整体基调：**冷灰白页面底 `#f4f6f9` + 纯白轻边框面板 + 克制品牌蓝 `#0052d9`**，首版不做暗色模式）；
- 新增或修改全站公共样式前，必须先实读 `package.json` 中 TDesign 版本及 `src/shared/` 现存实现，采用显式接入，不得隐式污染未改版页面。

---

## 2. 语义颜色与 Design Tokens

全系统（按钮、状态、标签、反馈、图表）共用唯一颜色语义与 CSS 变量源：

| 语义角色 | 含义 | 核心 Token（含配套 `-bg` / `-border` / `-text`） |
| :--- | :--- | :--- |
| **Brand / Info（蓝）** | 品牌主操作、选中态、链接、执行中 | `--wt-color-primary: #0052d9`（hover `#266fe8` / active `#003cab` / light `#eaf1fc` / border `#bbd3fb`） |
| **Success（绿）** | 真实执行成功、状态正常/启用 | `--wt-color-success: #00a870`（bg `#e8f8f2` / border `#a7e3cf` / text `#006d4f`） |
| **Warning（橙）** | 警告、待确认、部分成功、临近到期 | `--wt-color-warning: #ed7b2f`（bg `#fff3e8` / border `#f7c797` / text `#976124`） |
| **Danger（红）** | 错误、冲突、受限、失败、危险最终确认 | `--wt-color-danger: #d54941`（hover `#e34d59` / bg `#fff0ed` / border `#f5b7b1` / text `#a83832`） |
| **Neutral（灰）** | 停用/归档、未配置/未检查、已取消、辅助说明 | 文字主色 `#263449` / 次级 `#657184` / 辅助 `#8c97a5` / 禁用 `#c9cdd4`；边框 `#e7ebef`；容器白底 `#ffffff` |
| **Purple（紫）** | 自动化策略、AI 生成标识 | 按主题扩展语义色，不用于普通状态 |

> **可读性铁律**：浅底标签与提示必须成套使用语义 `-text / -bg / -border`，严禁拿高亮主色直接当浅底小字前景；关键数值、错误原因、可执行动作严禁用辅助浅灰 `#8c97a5`。

---

## 3. 字号、4px 间距网格与圆角阴影

### 字体与字阶（CSS 逻辑像素）

- **字体栈**：`-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", Arial, sans-serif`；统计数字、配额、进度分子分母启用等宽数字（`tabular-nums`）。
- **字号行高与克制字重表**（严禁把可点击动作或表头缩小至 `10–11px`；全站严格控制加粗密度，仅顶层标题与分块锚点用 `500`、统计大数字用 `500–600`，**严禁随手使用 `600/700` 或把标签/正文/链接/表头做成深色加粗**）：
  - 页面标题：`24px` / 行高 `34px` / 字重 `500`
  - 弹层标题：`16px` / 行高 `24px` / 字重 `500`（居中弹窗顶栏紧凑 `52px` + 极淡底线 `#f0f2f5`，底栏 `#fafbfc` 浅灰底 + 极淡顶线明确分界，圆角 `10px`；须覆盖 TDesign 内部标题节点防止回退 `600`）
  - 一级分块标题（`ResourceSection`）：`16px` / 行高 `24px` / 字重 `500`；二级子块标题（`ResourceRepeaterCard`）：`14px` / 行高 `22px` / 字重 `500`
  - 正文、表单输入值、路由跳转链接、表单字段标签（深主色）与详情描述标签（次级灰）：统一 `14px` / 行高 `22–24px` / 字重 **`400`**
  - 表格表头（次级灰）、表格正文与筛选栏标签（次级灰）：`13px` / 行高 `22px` / 字重 **`400`**（高密度场景正文可用 `12px`；表头靠浅灰底与次级色区分，不叠加深色加粗）
  - 按钮、状态徽标与业务标签：字重 **`400`**；辅助说明：`12px` / 行高 `20px` / 字重 `400`
  - 统计卡大数字：`24–28px` / 字重 `500–600`（`tabular-nums`）

### 间距、尺寸与圆角阴影

- **4px 网格常用间距**：页面内边距 `24px`（宽屏左右可 `28px`）；页面标题到首块 `20px`；区块/统计到列表间距 `16px`；卡片内边距 `24px`（窄屏 `20px/16px`）；表单字段间距 `16–20px`、标签到控件 `8px`；同组按钮 `8px`、文字按钮 `12px`。
- **控件高度**：常规 `36px`、密集工具栏/表格行内按钮热区 `32px`、特定大尺寸 `40px`。
- **圆角与阴影**：卡片/筛选面板 `6–8px` 轻边框无明显阴影；弹窗 `8px` 圆角配 `--wt-shadow-popup`；固定表格列配 `--wt-shadow-fixed-column`；浮层遮罩统一用 `--wt-color-overlay-mask: rgb(35 51 78 / 28%)`（多层浮层不叠加变黑）。

---

## 4. 按钮、状态徽标与分类标签视觉等级

1. **按钮层级**：
   - **Primary**：品牌蓝实心，**每个操作区最多 1 个**；
   - **Secondary**：全站表单、筛选栏、弹层与吸底页脚的次按钮统一采用**中性浅灰无框填充（`#f2f4f7` 底 + 深色字）**，由布局/表单/弹层壳组件默认内置，禁止各页面手贴作用域类或混用白底蓝框/白底灰框；
   - **实体链接双轨视觉（`ResourceNameLink` 唯一封装）**：
     - **路由跳转（`navigate`）**：纯品牌蓝文字（字重 `400`，无底框、无图标、零水平内边距，悬停下划线）；
     - **原地弹窗速览（`preview`）**：**中性浅灰微胶囊 + 右侧微预览图标**（默认 `#f2f4f7` 圆角微胶囊配深灰字与次灰图标，悬停转为极浅蓝底 `#eef4ff` + 品牌蓝字/图标），与彩底状态徽标天然区分；严禁在表格或描述表里裸用 `<t-button variant="text">` 充当实体链接；
   - **表单内嵌动作层级**：按归属层级区分视觉权重——字段级辅助用标签行右侧文字按钮、子项内添加用容器内轻量按钮、顶层列表新增用外层通栏虚线按钮、删除用容器右上角红字按钮，禁止将不同层级操作全部做成相同实底块堆叠；
   - **Text / 行操作**：常规可执行动作用清晰品牌蓝文字（无底框，悬停浅品牌底，完整 `32px` 热区，Loading 预留宽度防列跳动）；行内至多突出 1 个高频轻主按钮（浅品牌底+蓝字，置首位，“打开”不带前置图标）；
   - **Danger 三级统一红色语义（严禁灰底配红字）**：行内/卡片内文字删除用**红字透明底、悬停浅红底 `#fff0ed`**；页面/工具栏常规删除用**浅红底 `#fff0ed` + 红字（悬停 `#ffe2dc`）**；仅在**最终确认 Dialog** 内使用**红色实心 `#d54941` + 白字**；
   - **更多菜单**：TDesign Dropdown 白底轻框浮层（最小宽 `160px`，项高 `32px`），严禁用原生 `<details>` 撑高表格行。
2. **状态徽标 vs 业务分类标签**：
   - **状态（业务/健康/任务）**：必须同时显示文字（禁止纯圆点），统一封装进 `<BusinessStatus>` / `StatusBadge` 按语义色渲染，禁止各页面手写颜色映射；**“停用/归档/已取消”属正常静态选择，一律用灰色浅底，严禁用红色**；
   - **业务分类标签**：一律用**中性浅灰底 + 中性边框 + 次级文字色**，严禁随机涂红绿橙；列表单元格最多展示 2 个，超出折叠为 `+N`。
