<!-- governance: class=stable default_load=task -->

# Architecture Decisions

This directory holds accepted architecture choices, technical trade-offs, and durable repository governance decisions.

## Rules

- File names use a four-digit sequence: `NNNN-short-title.md`.
- Use [the decision template](0000-decision-template.md) for a new record.
- An accepted decision is not rewritten to hide a reversal. Add a new decision that supersedes it and link both records.
- A discussion or proposal is not a decision until it is recorded here or in another stable fact source.
- This index does not summarize each ADR; read the record named by the CHG or reference.

## 已退出当前文档树的记录

原编号保留用于历史追溯，旧原文见[清理前的决策目录](https://github.com/piqiu96/wt-media-workspace/tree/033156b3c040b104688c8103d69894fda6b9dc12/docs/decisions)。

| 决策 | 当前依据 |
| --- | --- |
| 0003，本机 Agent 节点绑定与设备证明 | [ADR-0022](0022-session-only-auth-and-agent-token.md)定义会话绑定 Agent Token，原节点凭据和 runtime presence 已退役。 |
| 0004、0008，旧 Profile 许可与比特浏览器执行模型 | 窗口、代理的事实归属和本机执行见 [ADR-0027](0027-operating-resource-data-and-local-execution.md#decision)，发布准入与实际 Profile 结算见 [ADR-0037](0037-publication-admission-and-profile-settlement.md)。 |
| 0005、0006，M0 验收与 M1 通用任务恢复矩阵 | 验收和旧运行模型随 Git 留存。文件、合成和发布的恢复规则由各自业务契约及工程设计维护。 |
| 0007，早期视觉与前端工程基线 | [前端架构与视觉规范](../standards/frontend/前端架构与视觉规范.md)与[前端规范索引](../standards/frontend/README.md)维护现行规则。 |
| 0033，原型与旧设计稿目录 | 工作稿归属见[文档与知识事实治理规范](../standards/文档与知识事实治理规范.md)，正式组件复用与原型归属见[前端规范索引](../standards/frontend/README.md)。 |
