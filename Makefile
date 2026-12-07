.PHONY: help status up down restart verify-env proto test check sync-skills release-verify

PYTHON ?= python3

help: ## 显示常用研发与治理命令
	@awk 'BEGIN {FS = ":.*##"; printf "WT Media Workspace 常用命令:\n\n"} /^[a-zA-Z0-9_-]+:.*?##/ { printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

status: ## 查看当前活跃 CHG 与四仓分支状态
	$(PYTHON) scripts/wt.py status

up: ## 拉起本地全端联调环境 (Cloud + Agent + Desktop dev)
	bash bin/control.sh start

down: ## 停止本地联调环境
	bash bin/control.sh stop

restart: ## 重启本地联调环境
	bash bin/control.sh restart

verify-env: ## 校验本地运行环境健康度与门禁
	bash bin/control.sh verify

proto: ## 启动 Cloud Web 原型与公共组件画廊预览
	$(PYTHON) scripts/wt.py dev example

test: ## 运行 Workspace 单元测试套件
	@if $(PYTHON) -c "import yaml" >/dev/null 2>&1; then \
		$(PYTHON) -m unittest discover -s tests -q; \
	else \
		uv run --with pyyaml==6.0.3 --no-project python -m unittest discover -s tests -q; \
	fi

check: ## 运行全套轻量静态门禁 (文档/链接/交付/AI入口/Skills/契约配置)
	$(PYTHON) scripts/docs/check.py
	$(PYTHON) scripts/verify/verify_delivery_governance.py
	$(PYTHON) scripts/verify/verify_ai_workspace.py
	$(PYTHON) scripts/verify/verify_skills.py
	$(PYTHON) scripts/verify/verify_m0_config.py --allow-missing-repos
	$(PYTHON) scripts/sync_skills.py check --repo workspace

sync-skills: ## 按 config/repository-map.yaml 同步全仓 Skills (带自动清理旧生成项)
	$(PYTHON) scripts/sync_skills.py sync --prune

release-verify: ## 预检或校验指定产品版本资产 (用法: make release-verify TAG=v0.1.2)
	@test -n "$(TAG)" || (echo "用法: make release-verify TAG=vX.Y.Z" >&2 && exit 2)
	uv run scripts/release/submit_tag.py "$(TAG)" --verify
