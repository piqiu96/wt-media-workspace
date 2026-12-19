<!-- governance: class=index default_load=task -->

# 在途 Milestone 看板索引

本目录**仅保留当前正在施工或待最终签收的阶段 Milestone**。Milestone 作为连接静态事实文档与单次 `CHG` 工单的薄路由看板，一旦下属 CHG 全部合入且稳定结论已回写 `docs/`，**立即退场移除**，不再保留已完成阶段的历史账本。

## 当前在途阶段

当前无在途 L2 Milestone（`M-platform-runtime` 与 `M-oss-storage` 均已随 PR 合入四仓 `main` 并完成看板退场；常规 L1 迭代直接以单文件 `delivery/active/<CHG>/change.md` 推进并登记在 [`delivery/LEDGER.md`](../LEDGER.md)）。

## Milestone 维护与退场铁律

1. **薄索引结构**：每个 Milestone 仅声明「关联基线链接（产品 / 技术 Spec / 契约 / 视觉参考）」与「本阶段目标及 CHG 切片状态」，不复制 PRD 业务正文。
2. **完结即退场**：本阶段签收完成后，通过 `flow-govern` 核对长期事实已归位至 `docs/product/` 与 `docs/engineering/`、孵化期 `proto/` 已退役，随后删除本阶段 `M-*.md` 并刷新 [`ROADMAP.md`](../ROADMAP.md)。
