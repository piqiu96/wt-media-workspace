# Contract Map

以[契约机器映射](../../config/contract-map.yaml)中的 `owner`、`path`、`consumers` 和修订为准。

| 提供方 | 仓库内定义路径 | 消费者 |
| --- | --- | --- |
| `wt-media-cloud` | `contracts/cloud-api` | Cloud Web、Desktop |
| `wt-media-cloud` | `contracts/cloud-agent-api` | Agent |
| `wt-media-cloud` | `contracts/business-schemas`、`contracts/business-enums`、`contracts/cloud-error-codes` | Cloud Web、Agent、Desktop |
| `wt-media-agent` | `contracts/local-agent-api`、`contracts/local-event-schemas`、`contracts/local-status-enums`、`contracts/local-error-codes` | Desktop |

普通检出从 [repository-map.yaml](../../config/repository-map.yaml) 找到提供方仓根，再打开对应定义目录。受管 CHG 从 [worktrees.py](../../scripts/lib/worktrees.py) 的 `repositories()` 取得经 `managed_paths()` 校验的已登记工作树，在该树中打开同一仓内目录。提供方缺席时将该项记为未核验。
