# ADR-0027：运营资源数据边界与本地代理执行

- Status: Accepted
- Date: 2026-10-29
- Scope: 社媒账号、浏览器窗口、代理资源及其 Cloud / Desktop / Local Agent 执行边界
- Related: ADR-0008、ADR-0022、ADR-0023
- Supersedes: ADR-0004、ADR-0008、ADR-0025、ADR-0026

社媒账号的四张表、Cookie 写前保护与批次结算见[社媒账号设计](../engineering/specs/social-accounts.md)。本文维护窗口与代理的归属和执行边界。

## Context

运营资源当前把第三方镜像、Cloud 正式关系、检测结果和本机操作结果混在少量宽表中，同时由 Cloud 服务端直接访问运营电脑的 Local Agent。该实现既无法稳定表达“结果待确认”，也把当前页面不需要的审计、检测历史和通用操作状态引入了设计。

本决策只保留业务正确性所必需的状态，不建设通用工作流、通用审计或额外操作历史。

## Decision

1. **Cloud 是业务事实源，Agent SQLite 不保存运营资源业务数据。** `browser_profiles`、`proxies`、社媒账号关系及临时进行中状态只存在 Cloud；Agent 本地库只保存 file-transfer 租约的恢复记录。
2. **第三方镜像使用前缀。** 比特数据统一 `bit_`，平台账号数据统一 `platform_`，检测数据统一 `last_check_`。Cloud 自有字段不加第三方前缀。
3. **启停统一布尔语义。** 社媒账号、浏览器窗口和代理统一使用 `enabled`，接口返回布尔值；不再使用 `business_status`、`active/paused` 或 `enabled/disabled` 字符串表达同一件事。
4. **代理只保留当前事实。** `proxies` 保存资源、连接、配额、启停、最近检测结果和最近检测原因；不建立连接版本表、检测历史表或通用资源事件表。
5. **正式关系与临时额度预留分离。** `browser_profiles.proxy_id` 表示 Cloud 正式托管关系。`reserved_proxy_id`、`reserved_since` 记录本次代理写入预留的目标和起始时间。不另建 operation 表。
6. **本机代理写入与动态提取由 Desktop 发起。** Cloud 创建代理写入意图并校验团队、可用性和额度；Desktop 通过 Tauri 调用 Local Agent，并回报明确结果。供应商动态地址从运营本机网络提取，Cloud 只保存提取结果并执行连接检测。Cloud 不直接访问运营电脑的 Agent 端口执行代理写入或动态提取。
7. **以比特写入回执结算。** 比特明确成功时无需强制二次读取。明确成功、明确拒绝的处理及未知结果的待裁定范围见[代理结算分歧](#代理结算分歧)。
8. **同步扫描只保留当前快照。** 每个用户最多一条 `browser_profile_syncs` 记录，保存本次窗口实际配置快照；确认后在同一条记录保留最近确认回执，下一次扫描覆盖；拒绝可删除。新版确认带已审核的快照编号，重复确认只返回回执，不重放镜像。不保存扫描历史，不建立候选表。
9. **Cookie 读取走同步链路。** Cookie 读取由 Desktop 调用 Local Agent 后一次性回报 Cloud；删除旧异步 Cookie 任务入口、Cloud 通用 `tasks` 表和 Agent 通用任务执行器。Agent 本地只保留 file-transfer 所需的恢复记录与独立租约循环。
10. **敏感许可与审计不是本域状态机。** 账号检查/Cookie 使用短生命周期 operation id 和现有账号/窗口归属校验，不建立 sensitive task/permit 表；浏览器窗口和代理同样不新增敏感任务表。现有 `audit_logs` 不为每次代理操作强制扩展。

### 代理主键与存量引用

代理 ID 是 Cloud 的 `BIGINT UNSIGNED AUTO_INCREMENT` 主键。Cloud API 在列表、详情、搜索、导入结果、代理操作请求和回执中使用整数 ID。窗口的正式关系 `proxy_id` 和进行中的 `reserved_proxy_id` 均以同型外键引用代理，不能只换页面展示编号。

Cloud 迁移 `20261030_081_numeric_proxy_ids.sql` 按旧新 ID 映射转写两种关系及当前操作回执中的目标，保留原代理和窗口关联。旧字符串留在 `legacy_id` 供迁移追溯，无运行时双写。提供方先更新 OpenAPI 与业务 Schema，Cloud Web 和安装版 Desktop 协调切换；旧客户端不得向新 Cloud 写代理。隔离 MySQL 验收须带存量正式关系、在途预留及当前回执，核对迁移后的目标、外键、接口类型与新建自增。[CHG099 验收记录](../../delivery/completed/CHG-20261028-099/checkpoint.md)记录了带旧数据的迁移及读回。

### 代理结算分歧

**已确认的两端结果。** 开始时 Cloud 在当前操作回执保存非秘密的目标连接快照并预留额度。比特明确成功，Cloud 在同一事务中按该快照更新正式关系和最近确认的连接字段；明确拒绝则释放本次预留、保留旧正式关系，用户可重试。Cloud 对代理连通性的检测不能代替本机写入回执。

| 未知结果的既有依据 | 该依据要求的操作 |
| --- | --- |
| 本 ADR 原决定 5、7、第三章验收条件 14，以及 CHG099 的现场核实记录 | 写入可能已送达时保留原操作编号、预留及现场，先核实再决定是否重写。本人 Desktop 读回协议、地址、端口并在本机比较认证，只报一致、不一致或不可核实；认证被掩码且无法比对时仍待核实。关闭页面或超时本身不能释放预留。 |
| [PRD 第三章 §3.5.4](../product/prd/详细文档/第三章_用户与账号管理.md#354-profile与代理关系)及原 Contract Map 的代理结算说明 | 超时、断开、Desktop/Agent 中断或异常应答按失败结算，清除预留、保留旧正式关系，允许直接重试。 |

[CHG099 的现场与修复记录](../../delivery/completed/CHG-20261028-099/checkpoint.md)第 14 项记录旧安装包缺少写入入口后，两个窗口经本机核对不一致才释放预留；第 16 项记录明确成功却未同步镜像后的修复。两项证据分别支持核实路径和成功结算快照，未裁定所有丢响应场景。

**待统一裁定。** 需要区分本机可能已写入、Cloud 结算应答丢失，以及开始应答丢失而客户端尚无操作编号。逐项明确结算时动作与目标如何匹配原编号、同结果重复提交如何取回原回执、过期或不同结果如何保护后继预留、关闭重进后可恢复哪些操作。只解除 Cloud 正式关系的“改为比特自管”还须明确丢失终态回执时的核实方式；它与需要本机写入并读回的直连解绑具有不同副作用。两种未知结果口径均保留，自动释放或再次写入的条件仍待裁定。

## Consequences

- Cloud 保存社媒账号、`browser_profiles`、`proxies`、`browser_profile_syncs`。
- Desktop 增加代理 apply/unbind 与动态提取桥；`local_agent_profile_restore` 不得再顺带写代理字段。
- Agent 通用 task claim/report、preflight/permit、proxy-check 与浏览器 executors 退役；Cloud 不再调用代理写入或健康检测的 Agent 方法。
- 不保留专用检测历史、操作历史、通用审计或敏感许可表，因此无法从这些表重建历史过程；需要追溯时以现有日志和 Git 记录为限。
