# Contract Map

从[机器映射](../../config/contract-map.yaml)的条目读取 `owner`、`path`、`consumers` 和修订。用 `owner` 选定提供方仓库，取 `path` 中属于该仓库内部的目录。

- 普通检出从 [repository-map.yaml](../../config/repository-map.yaml) 定位提供方仓根，再打开仓内定义目录。
- 受管 CHG 用 [worktrees.py](../../scripts/lib/worktrees.py) 的 `repositories()` 读取经校验的登记路径，按提供方选择工作树，再打开同一仓内目录。缺少登记、提供方或定义时记录为未核验。
