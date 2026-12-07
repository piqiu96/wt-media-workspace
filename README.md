# wt-media-workspace

WT Media 四仓系统（`Workspace + Cloud + Agent + Desktop`）的研发控制面仓库。

## 核心职责

本仓维护系统级静态事实与交付控制工具，不存放业务运行时代码，也不成为运行仓编译或运行依赖：

- **产品与工程事实**：[`docs/README.md`](docs/README.md)（含 [`docs/product/`](docs/product/README.md)、[`docs/engineering/`](docs/engineering/README.md)、[`docs/contracts/`](docs/contracts/README.md)、[`docs/decisions/`](docs/decisions/README.md)、[`docs/standards/`](docs/standards/README.md)、[`docs/devops/`](docs/devops/README.md)）
- **动态交付脚手架**：[`delivery/ROADMAP.md`](delivery/ROADMAP.md)、[`delivery/milestones/`](delivery/milestones/README.md)（阶段完结即退场）、[`delivery/LEDGER.md`](delivery/LEDGER.md) 与 `delivery/active/`（合入收口即清理）
- **标准研发流 Skills 源**：`skills/`（8 个可跨项目复用的 `flow-*` 生命周期技能 + 2 个 `wt-*` 项目专属技能）
- **脚本与发版清单**：[`scripts/README.md`](scripts/README.md)、`bin/control.sh` 及 `releases/manifests/`

关联运行仓检出路径由 `config/repository-map.yaml` 唯一声明。AI 入口与三级分流规则见 [`AGENT-INDEX.md`](AGENT-INDEX.md)。

## 常用校验与开发命令（Makefile 统一入口）

在 `wt-media-workspace` 根目录直接运行 `make help` 查看全部指令：

```bash
make check                      # 一键运行全套静态门禁（文档/链接/交付/AI入口/Skills/配置）
make test                       # 运行 Workspace 单元测试套件
make sync-skills                # 按 config/repository-map.yaml 分发并清理旧 Skills

make status                     # 查看活跃 CHG 与四仓分支状态
make up / make down             # 启停本地全端联调环境
make proto                      # 启动 Cloud Web 原型预览

make release-verify TAG=v0.1.2  # 校验产品版本发布资产（详见 scripts/release/README.md）
```
