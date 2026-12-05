# Contract Map

接口提供方维护正式的 OpenAPI、Schema、事件、枚举和错误码。Desktop 消费 Cloud 和 Agent 的契约，通过 `contracts.lock.json` 锁定所需版本，并复用 Cloud Web 的业务界面。Workspace 维护跨仓索引和验收依据。

| 要找的契约 | 从哪个提供方进入 | 在仓根打开 |
| --- | --- | --- |
| 业务 HTTP API、Cloud 提供给 Agent 的接口 | `wt-media-cloud` | `contracts/cloud-api`、`contracts/cloud-agent-api` |
| 业务结构、枚举、Cloud 错误码 | `wt-media-cloud` | `contracts/business-schemas`、`contracts/business-enums`、`contracts/cloud-error-codes` |
| 本机 Agent HTTP API | `wt-media-agent` | `contracts/local-agent-api` |
| 本机事件、状态枚举、错误码 | `wt-media-agent` | `contracts/local-event-schemas`、`contracts/local-status-enums`、`contracts/local-error-codes` |

在[契约机器索引](../../config/contract-map.yaml)按契约键核对 `owner`、定义目录、消费者和修订。普通检出用[仓库映射](../../config/repository-map.yaml)定位提供方根目录。受管 CHG 用 [worktrees.py](../../scripts/lib/worktrees.py) 的 `repositories()` 取得经 `managed_paths()` 校验的已登记工作树，再进入表中仓内目录。缺少提供方时记录该仓未核验，不能用其他检出的同名文件补位。

## 发布与验收

规划依据见 [M3 发现与入库决策](../decisions/0013-m3-content-mining-entry.md)及[社媒账号分阶段设计](../engineering/specs/social-accounts.md)。例如，M3 的 `partial_success` 已有裁定，内容授权仍需发布前确认。账号导入批次以 `row_number` 稳定标识条目。规划项进入提供方正式定义后才登记修订。消费者按[兼容政策](compatibility-policy.md)和[破坏性变更政策](breaking-change-policy.md)更新代码或版本锁，通过实际构建、集成验收后才将组合记入[发布矩阵](../../config/release-matrix.yaml)。M0/M1 的 scaffold/noop 记录仅证明当时验收的范围。

通用 `task_schemas` 已随通用任务表及任务领取、回报接口退役。文件传输和发布执行分别使用各自的 Cloud-Agent 定义。新操作验证当前会话；原执行尝试可在凭证有效期内按 report-safe 规则回报，并按归属读取原尝试回执。会话与 Token 的定义见 Cloud `contracts/cloud-agent-api/v1/agent-token.openapi.yaml`。

## 迁移、兼容与待裁定项

- **平台标识与代理主键。** [ADR-0024](../decisions/0024-platform-identifiers-and-display-labels.md) 规定 `baijiahao` 迁移到 `baidu` 时协调 Cloud、Agent 和 Desktop，回滚前恢复旧约束并反向迁移数据。[ADR-0029](../decisions/0029-numeric-proxy-primary-key.md) 要求转写窗口的正式关系、在途预留和操作回执；Cloud Web 与安装包必须使用同代数值 ID 接口，旧客户端不能写入新代理。
- **代理执行与结算。** Desktop 发起本机写入和动态提取，Cloud 检测已保存连接。成功按操作时的非秘密目标快照结算，明确拒绝释放预留。[ADR-0027 决定 5–7](../decisions/0027-operating-resource-data-and-local-execution.md) 要求未知结果保留预留并先核实。[PRD 第三章 §3.5.4 和验收条件 14](../product/prd/详细文档/第三章_用户与账号管理.md) 分别记载清预留直接重试与不确定时读回核实。原契约记录也将不确定结果按失败结算并清预留，允许直接重试。动作及目标匹配、重复或过期结果、关闭后恢复、只解除正式关系时丢失终态回执的处理仍待统一裁定。现有处理证据见 [CHG099 checkpoint](../../delivery/completed/CHG-20261028-099/checkpoint.md)。
- **业务接口演进。** 账号分类的单分类兼容字段已移除，扁平类目按 [ADR-0028](../decisions/0028-flat-business-categories.md) 处理。账号操作的服务端权限、素材作者投影及类目读权限见 [CHG098](../../delivery/completed/CHG-20261015-098/change.md) 与 Cloud `contracts/cloud-api/v1/` 的对应定义。该次类目读接口交付未补齐既有写接口声明。素材重复导入只刷新更新的指标快照，保留已有归属，见 [CHG120](../../delivery/completed/CHG-20261105-120/change.md)。
- **合成、文件与批量准备。** [CHG124](../../delivery/completed/CHG-20261106-124/change.md) 记录脱敏执行投影和十进制字符串种子，[ADR-0032](../decisions/0032-compose-resources-and-template-cutover.md) 与 [CHG125](../../delivery/completed/CHG-20261106-125/change.md) 记录旧模板及请求结构的退役。[CHG126](../../delivery/completed/CHG-20261107-126/change.md) 保留既有资源路径、预览及附件兼容性，展示名更改不影响公共 URL。[CHG107](../../delivery/completed/CHG-20261124-107/change.md) 的批量准备兼容单项请求，保存配置不触发执行，Desktop 桥的默认类型仍是 `task`；该变更沿用既有 Cloud-Agent 最低执行修订。
