# CHG-20261202-133 验收报告

2026-12-02，Workspace 实现提交 `7b818c9d` 通过本地验收。报告随功能分支推送至 `8807d0f4`，同一 PR 自动更新，该提交的 GitHub `Workspace checks` 通过。北京时间 20:01，维护者将 [PR #75](https://github.com/piqiu96/wt-media-workspace/pull/75) 合入 `main`。本地 Workspace 已快进到合并提交 `ea31eb60c91dd1df25aef4e9c736b63fb2c24ecb`。

## 命令和文件

| 入口 | 行为 | 主要文件 |
| --- | --- | --- |
| `chg start` | 按登记范围一次创建 Workspace 执行根及伙伴工作树，中断后按固定基线补齐 | `scripts/chg/start.py` 延续现有行为 |
| `chg status [--repo …]` | 整组或逐仓显示分支、HEAD、工作树状态，报告已移除或意外缺失 | `scripts/wt.py`、`scripts/chg/__init__.py` |
| `chg pr --repo …` | 使用经核验的交付仓分支，选仓后预览、创建或复用开放 PR。创建时直接进入审查，后续提交继续推送至同一分支 | `scripts/chg/pr.py` |
| `chg remove [--repo …]` | 在归档、写锁、合入与文件状态检查后移除目标工作树。按仓记录清理进度，全部移除后清理组目录 | `scripts/lib/worktrees.py` |
| 全系统 M0 | 原登记 `2026.11.29.1` 落后于 Cloud 发布契约。核对推荐请求、文案风格接口和共享 Vue 消费方后，`afc536e` 同步至 `2026.12.01.1` | `config/contract-map.yaml`、`scripts/verify/verify_m0_config.py` |

`README.md`、`AGENT-INDEX.md`、`scripts/README.md`、`docs/engineering/specs/wt-engineering-delivery-governance.md` 已同步命令示例、仓库选择、清理条件与 GitHub 合并流程。历史双任务、故障恢复和原生会话的验收结果见同目录上级的 `change.md`。

## 验收结果

| 检查 | 结果与边界 |
| --- | --- |
| `python3 scripts/verify/verify_m0_config.py --main-repos` | 退出 0。核对 Workspace 配置及 Cloud、Agent、Desktop 三个提供方主仓。 |
| `python3 scripts/wt.py chg verify CHG-20261202-133` | 在受管 Workspace 退出 0。232 项单测，213 通过、19 跳过。Delivery、AI Workspace、Skill、Product/Master、Workspace 范围 M0、文档索引和 control 入口通过。此工作树仅包含 Workspace，跨仓静态校验由上一行覆盖。 |
| 范围及清理回归 | `tests/test_wt_managed.py` 使用隔离 Git 仓验证单交付仓及多仓启动、整组和单仓查询、整组和单仓清理。验证其他仓文件保留、缺失路径报错、已移除位置重新出现时拒绝清理。 |
| PR 回归 | 使用 bare 远端和 `gh` 替身验证指定仓建 PR、复用开放 PR、后续推送回读最新 HEAD、错误仓和 CHG、未提交、未推送、远端分支不存在、API 失败，以及创建前后 `main` 引用一致。 |
| 正式 PR | 功能分支承接 `e6ccf40`、`da62617`、`8fbf825`、`afc536e` 四个提交。创建 PR #75 时 GitHub 回读来源 `7b818c9d`、目标 `7e25e61`，状态为开放、可审查。 |

正式命令 `python3 scripts/wt.py chg pr CHG-20261202-133 --repo workspace` 在合并前回读 `8807d0f4` 并返回原 PR #75，退出 0。合并后再次运行全系统 M0，四仓核对通过，退出 0。唯一交付仓为 Workspace。

本次验收范围为 WT 治理命令，业务 E2E 与正式 App 双任务 UI 未在本轮执行。
