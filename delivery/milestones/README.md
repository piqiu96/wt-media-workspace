<!-- governance: class=index default_load=task -->

# 在途 Milestone 看板索引

本目录**仅保留当前正在施工或待最终签收的阶段 Milestone**。Milestone 作为连接静态事实文档与单次 `CHG` 工单的薄路由看板，一旦下属 CHG 全部合入且稳定结论已回写 `docs/`，**立即退场移除**，不再保留已完成阶段的历史账本。

## 当前在途阶段

| Milestone | 状态 | 当前关联活跃 CHG | 目标摘要 |
| :--- | :--- | :--- | :--- |
| [M-platform-runtime 平台执行引擎统一重构（API / 浏览器双模）](M-platform-runtime.md) | `IN_PROGRESS` | [CHG-20261211-001](../active/CHG-20261211-001/change.md) | 3 阶段推进：底座与目录统一（含去比特强绑定、DOM 隔离区、B 站防 `-412` 与百度无窗指标/创作者身份）→ 真实平台探针与评论/互动 API 双模落地 → 按需扩展 |
| [M-oss-storage OSS 单桶统一、图片直连缓存与双端 CAS 缓存](M-oss-storage.md) | `IN_PROGRESS` | [CHG-20261211-011](../active/CHG-20261211-011/change.md) | 3 个有序 CHG 切片：清退 data 桶与图片直连 → 素材缩略图与退场 GC → Agent/Worker 硬盘 CAS 缓存 |

## Milestone 维护与退场铁律

1. **薄索引结构**：每个 Milestone 仅声明「关联基线链接（产品 / 技术 Spec / 契约 / 视觉参考）」与「本阶段目标及 CHG 切片状态」，不复制 PRD 业务正文。
2. **完结即退场**：本阶段签收完成后，通过 `flow-govern` 核对长期事实已归位至 `docs/product/` 与 `docs/engineering/`、孵化期 `proto/` 已退役，随后删除本阶段 `M-*.md` 并刷新 [`ROADMAP.md`](../ROADMAP.md)。
