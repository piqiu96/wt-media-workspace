<!-- governance: class=stable default_load=task -->

# WT Media 编码质量与演进约束

本文仅维护 **WT Media 项目专属的编码事实与分层约束**；项目无关的通用反过度防御 6 类表、减法修 Bug 与 4 档分级验证方法论已收敛至 `skills/flow-execute/references/coding-guardrails.md` 与 `skills/flow-review/references/review-guardrails.md`（不重复抄写）。

---

## 1. 单一事实源与中文 Why 注释

- **禁止多处硬编码同一事实**：端口、超时、枚举码、路由与业务阈值统一收敛至对应配置结构或公共常量模块，禁止在配置、业务代码与脚本字面量中重复手写（不可变历史快照、审计记录与自动生成代码除外）。
- **默认中文写 Why 注释**：仅注释安全/权限前置条件、并发锁与幂等边界、外部平台兼容性限制及易误改副作用；禁止废话翻译注释与 AI 过程痕迹。

## 2. 四仓分层红线

- **Cloud**：Handler 不直写裸 SQL，跨模块只调 Service，数据库迁移落 `migrations/`；
- **Agent**：不直连 Cloud MySQL，不越权裁定业务终态，外部写结果不明一律上报 `uncertain` / `result_uncertain`；
- **Desktop / 共用 Vue**：Vue 共享层不穿透调用 Tauri，前端统一复用 TDesign Vue Next 与 `src/shared/ui/`，不手改自动生成契约与前端生成产物（详见 [WT Media 项目专属红线](../project-redlines.md) 与 [全局运行架构](../../engineering/architecture/arch-system.md)）。
