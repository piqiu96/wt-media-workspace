# WT Media Workspace Scripts

本文件是 `scripts/` 的逐文件用途索引。每个可执行脚本都必须在下表登记；`tests/test_scripts_index.py` 会检查未登记的新文件。日常高频操作推荐直接通过根目录 `Makefile`（`make help`）调用。

## 逐文件索引

| 路径 | 类型 | 用途 | 调用方式 |
| --- | --- | --- | --- |
| `Makefile` | 顶层面板 | 统一暴露环境启停、原型预览、静态门禁、单测、Skill 同步与发版校验 | `make <help\|status\|up\|down\|proto\|check\|test\|sync-skills>` |
| `bin/control.sh` | 入口 | 本地开发环境启停、状态与 readiness 验收的稳定入口 | `bin/control.sh <start\|stop\|restart\|status\|verify\|help>` |
| `scripts/wt.py` | 入口 | CHG 导航、按需工作树、Codex 会话与开发场景 CLI | `python3 scripts/wt.py ...` |
| `scripts/chg/__init__.py` | 库 | CHG 共享必要条件：仓库映射、Git、依赖提交、References、handoff | 不直接执行；由 `wt chg` 调用 |
| `scripts/chg/start.py` | CHG 动词 | `wt chg start`：依赖预检并刷新上下文；传入 `--worktree` 时按需准备隔离工作树 | 由 `scripts/wt.py` 调用 |
| `scripts/chg/resume.py` | CHG 动词 | `wt chg resume`：重生成上下文、报告 main 漂移与 checkpoint | 由 `scripts/wt.py` 调用 |
| `scripts/chg/verify.py` | CHG 动词 | `wt chg verify` 的风险→场景策略 | 由 `scripts/wt.py` 调用 |
| `scripts/chg/pr.py` | CHG 动词 | 校验指定交付仓的受管分支，预览、创建或复用指向 main 的 PR | 由 `scripts/wt.py chg pr <CHG> --repo <仓>` 调用 |
| `scripts/docs/check.py` | 校验入口 | 文档分类、索引、标记与相对链接检查 | `python3 scripts/docs/check.py` |
| `scripts/dev/local_env.py` | 实现 | `bin/control.sh` 下游：本地环境启停、状态、验收与 DMG 构建挂载 | `python3 scripts/dev/local_env.py <verb>` |
| `scripts/lib/change_metadata.py` | 库 | 新/旧格式 CHG 元数据解析 | 不直接执行 |
| `scripts/lib/workspace_config.py` | 库 | `config/repository-map.yaml` 标准库无依赖配置读取器 | 不直接执行 |
| `scripts/lib/worktrees.py` | 库 | 定位主仓、校验任务映射、对账建树与整组清理预检 | 由 WT、快照和本地控制入口共用 |
| `scripts/lib/execution.py` | 库 | Codex UUID 绑定、尝试回执、App 接管和并发执行槽 | 由 WT CLI 调用 |
| `scripts/prepare_ai_workspace.py` | 维护入口 | 生成 `.ai/CURRENT_CONTEXT.md` 执行快照 | `python3 scripts/prepare_ai_workspace.py --change <CHG>` |
| `scripts/sync_skills.py` | 维护入口 | 按 `config/repository-map.yaml` 检查或分发扁平 `skills/`（支持 `--prune`） | `python3 scripts/sync_skills.py check\|sync [--prune]` |
| `scripts/build-desktop-frontend.sh` | 构建 | 构建 Desktop 前端并复制到 Desktop 仓库 | `bash scripts/build-desktop-frontend.sh` |
| `scripts/verify/verify_ai_workspace.py` | 验收 | AI 入口文件、执行快照与仓库/Skill 分发配置一致性 | `python3 scripts/verify/verify_ai_workspace.py` |
| `scripts/verify/verify_delivery_governance.py` | 验收 | Delivery、活跃 CHG 引用与只读归档边界 | `python3 scripts/verify/verify_delivery_governance.py` |
| `scripts/verify/verify_m0_config.py` | 验收 | Contract map、工具链基线与 CI 工作流校验 | `python3 scripts/verify/verify_m0_config.py` |
| `scripts/verify/verify_skills.py` | 验收 | 扁平 `skills/*/SKILL.md` frontmatter 与包内引用检查 | `python3 scripts/verify/verify_skills.py` |
| `scripts/verify/verify-control.sh` | 验收 | `bin/control.sh` 的判别式验收 | `bash scripts/verify/verify-control.sh` |
| `scripts/verify/windows_uninstall.ps1` | 验收 | Windows 安装包卸载验收 | 在 Windows 上执行；见脚本头 |
| `scripts/release/__init__.py` | 库 | 发布工具包标记 | 不直接执行 |
| `scripts/release/submit_tag.py` | 发布入口 | 校验并手动推送一个产品 Tag；正式版先建同名发布分支 | `uv run scripts/release/submit_tag.py <tag> --push --verify` |
| `scripts/release/submit_component_tag.py` | 发布入口 | 为指定源码提交预检或推送不可变组件 Tag | `python3 scripts/release/submit_component_tag.py ...` |
| `scripts/release/manifest.py` | 发布入口 | 校验产品 Release Manifest | `python3 scripts/release/manifest.py ...` |
| `scripts/release/stage_config.py` | 发布入口 | 向客户端构建输入写入公开 Cloud origin | `python3 scripts/release/stage_config.py ...` |
| `scripts/release/desktop_downloads.py` | 发布入口 | 生成公开的 Desktop 下载清单 | `python3 scripts/release/desktop_downloads.py ...` |
| `scripts/release/package_assets.py` | 发布入口 | 拒绝不完整 Release 并生成资产清单与校验和 | `python3 scripts/release/package_assets.py ...` |
| `scripts/release/tag_transport.py` | 库 | 经 GitHub Git Data API 推送精确 annotated Tag | 不直接执行；由发布入口调用 |
| `scripts/release/publish.sh` | 发布入口 | 发布 rc/stable Release 资产 | `bash scripts/release/publish.sh <rc\|stable> <tag> <assets-dir>` |
| `scripts/release/test_desktop_downloads.py` | 测试 | Desktop 下载清单生成器测试 | `python3 -m unittest scripts.release.test_desktop_downloads` |
| `scripts/release/test_package_assets.py` | 测试 | Release 资产与密钥边界测试 | `python3 -m unittest scripts.release.test_package_assets` |

发布流程细节见 [`release/README.md`](release/README.md)，本文件不重复。

## 落位规则

- CHG 动词与共享前置条件 → `scripts/chg/`。`scripts/wt.py` 是唯一命令入口，`chg/*` 不带 `__main__`。
- 文档治理校验 → `scripts/docs/`。
- 本地环境行为 → `scripts/dev/`；`bin/` 只保留稳定的操作入口，不放实现或验收。
- 常驻治理与配置门禁 → `scripts/verify/`（历史一次性里程碑验收脚本随阶段退场下线）。
- 被多处 import 的共享库 → `scripts/lib/`；库文件不带头部 shebang，不提供命令入口。
- 发布工具 → `scripts/release/`；流程说明留在该目录的 README。
- 新增 `.py` / `.sh` / `.ps1` 必须在上面登记；`tests/test_scripts_index.py` 未登记即红。
- 数值型运行参数（端口、地址、凭据、超时、保留期）只在配置或实现中；本文件和 `bin/control.sh` 都不复述，`verify-control.sh` 继续机检 `control.sh` 无端口字面量。
