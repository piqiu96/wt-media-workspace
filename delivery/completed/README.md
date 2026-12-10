# `delivery/completed/` — 只读归档

- 归档边界：`READ-ONLY`

本目录默认保持清空，**历史 CHG 与过程证据统一由 Git 提交历史留存**；仅在确需长期独立审计的极少数重大事件时，才将精简摘要归档于此。本目录不是活文档树，不承载任何当前事实。

## 边界

- **不默认加载**：除非任务明确指定某一归档路径，否则禁止扫描或加载（`AGENT-INDEX.md` §4）。
- **收口默认销毁**：常规 CHG 在合入 `main` 并完成事实提纯回写后，直接删除 `delivery/active/<CHG>/` 并从 `delivery/LEDGER.md` 移出，不再搬入本目录堆积过程文件。
- **不作为当前状态依据**：当前事实以 `docs/` 稳定基线、`delivery/LEDGER.md` 与 `delivery/active/` 为准。
- **脚本只读门禁**：任何脚本不得自动写入本目录，由 `scripts/verify/verify_delivery_governance.py` 强制校验。
