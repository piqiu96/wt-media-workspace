# 契约地图说明

跨仓契约的提供方（`owner`）、物理目录（`path`）、消费方（`consumers`）及当前修订号统一登记在 [contract-map.yaml](../../config/contract-map.yaml)。

- **常规检出**：通过 [repository-map.yaml](../../config/repository-map.yaml) 解析提供方仓库根目录，再进入对应 `contracts/` 子目录查看正式定义。
- **受管工作树**：脚本通过 [worktrees.py](../../scripts/lib/worktrees.py) 的 `repositories()` 解析已登记工作树路径，缺失提供方或定义文件时按未核验阻断。
