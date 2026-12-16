<!-- governance: class=stable default_load=task -->

# 全局运行架构与跨端通信规约

本文定义 WT Media 系统的全局拓扑、四仓职责红线、三类跨端通信模型、数据与存储事实归属、认证与安全隔离边界。单仓内部目录与代码分包由各运行仓自身的 `AGENT-INDEX.md` / `DIRECTORY_MAP.md` 维护；单一复杂业务模块的表结构与状态机见 [专题工程设计](../specs/README.md)。

---

## 1. 系统拓扑与四仓职责红线

```text
                         ┌─────────────────────────────────┐
                         │        wt-media-cloud           │
Web / Desktop ──────────►│ Go + Hertz 模块化单体           │
       HTTPS JSON        │ MySQL / 对象存储                │
                         │ Discovery / Compose Worker + FFmpeg │
                         └────────────────┬────────────────┘
                                          │ HTTPS（领取、心跳、进度、结果）
                      ┌───────────────────┴───────────────────┐
                      ▼                                       ▼
           ┌────────────────────┐                  ┌─────────────────────┐
           │    Cloud Agent     │                  │     Local Agent     │
           │   Linux 独立进程    │                  │  运营电脑 Python 进程 │
           └────────────────────┘                  └──────────┬──────────┘
                                                              │ 127.0.0.1 HTTP + SSE
                                                              ▼
                                                   ┌─────────────────────┐
                                                   │   Tauri Desktop     │
                                                   └─────────────────────┘
```

### 1.1 四仓职责边界

| 仓库 | 核心职责 | 严禁越界红线 |
| :--- | :--- | :--- |
| `wt-media-workspace` | 系统级产品/架构/契约索引、ADR、Skills 源、交付控制与发布编排脚本 | 不存放运行时代码，不成为任何运行仓的编译或运行时依赖 |
| `wt-media-cloud` | 业务事实中心（MySQL）、HTTP API、对象存储管理、内容发现 Crawler、FFmpeg 视频合成 Worker、全部 Vue 业务前端源码 | Cloud Worker 不直接触碰 BitBrowser、Cookie 或运营电脑本地文件路径 |
| `wt-media-agent` | Python 自动化执行、BitBrowser 与浏览器控制、本地文件下载校验、辅助发布、已确认 B 站公开作品指标采集 | 不连接 Cloud MySQL，不管理用户权限，不自行裁定正式业务最终状态，不执行 M4–M5 视频合成 |
| `wt-media-desktop` | Tauri 2 原生壳、Local Agent 进程生命周期、本机目录/系统桥接、安全存储、跨平台安装包（Windows x64 / macOS Intel & arm64）与客户端更新 | 不执行重型任务，不直接操作 SQLite / FFmpeg / 浏览器，不维护第二套 Vue 业务页面 |

### Cloud-owned 内部执行

以下两条链路完全在 Cloud 内部通过 MySQL 任务表由独立 Go 进程（HTTP Server 不内嵌启动 Scheduler/Worker）执行，**不创建 Agent Task**：

- **内容发现（抖音）**：Scheduler 为启用且到期的 `discovery_strategy` 幂等入队，Discovery Worker 原子领取 `crawl_task` 调用受控渠道适配器写入 `source_content`，按策略阈值自动转换 `material`。
- **视频生产（M4–M5）**：人工或 Scheduler 创建 `pending compose_task`，File Transfer Worker 按需准备原素材，Compose Worker 原子领取并调用锁定版本的 FFmpeg / FFprobe 合成，校验并上传对象存储后创建 `composite_output`（详见 [内容生产工程设计](../specs/spec-03-production.md)）。

---

## 2. 三类跨端通信模型

系统严禁将所有请求一刀切走单一通道，必须按操作性质选择以下三类模型之一：

| 判断问题 | 通信模型 |
| :--- | :--- |
| 只读写云端业务数据、配置、统计或任务定义？ | **模型一**：Vue 直接调 Cloud HTTPS API（严禁绕经 Tauri Rust 转发普通业务请求） |
| 访问本机目录/日志、启停 Agent，或执行单项短时可立即读回的 BitBrowser 操作？ | **模型二**：Desktop Vue $\rightarrow$（如需业务授权先走 Cloud Execution Preflight）$\rightarrow$ Tauri Runtime $\rightarrow$ Rust Service / Local Agent 同步执行读回 $\rightarrow$ Cloud 投影保存 |
| 跨端长链路（浏览器辅助发布、批量 Profile/代理/上号、文件下载落地）？ | **模型三**：Vue 在 Cloud 创建正式任务/批次 $\rightarrow$ Tauri 注入限权 Agent Token 并通知 Local Agent $\rightarrow$ Agent 执行（批量项内同步调 BitBrowser，发布走异步执行契约）$\rightarrow$ 本地进度走 `Agent -> Tauri Event -> Vue`，持久状态与最终结果幂等回写 Cloud |

### 窗口和代理执行

- **事实归属**：Cloud 是窗口（Profile）、代理和社媒账号关系的业务事实源；代理资源本身的连通性探测由 Cloud 直接发起（动态代理提取除外，需运营本机网络）。
- **本机执行**：Cloud 校验团队、可用性与额度后发出写入意图；本人 Desktop 经 Tauri 调用 Local Agent 完成本机代理写入、动态地址提取与同步 Cookie 读取，按账号、窗口归属及短生命周期操作编号校验后回报 Cloud。窗口恢复不得顺带改写代理，Cloud 连通性探测不得替代本机写入回执（详见 [社媒账号设计](../specs/spec-01-social-accounts.md)）。

---

## 3. 数据与文件存储分工

| 数据/资产类型 | 唯一事实来源 | 关键约束 |
| :--- | :--- | :--- |
| 用户、角色、会话、业务对象、正式任务最终状态 | Cloud MySQL | Vue、Tauri、Agent 均不得直连 MySQL；状态以 Cloud 校验落库为准 |
| 云端原素材、合成模板、正式成片、上传文件 | 对象存储 | 通过系统文件 ID 与临时授权 URL 访问，不默认暴露永久公开裸链 |
| 本地执行检查点、离线待补报结果、本地文件完整路径 | Local Agent SQLite | 仅 Python Agent 读写；不复制完整云端业务库，不长期存完整明文 Cookie；Cloud 不依赖本机绝对路径定位 |
| 本地下载的素材/成片、临时缓存 | 运营电脑文件系统 | 仅作为业务对象的一处位置索引，删除本地文件不删除 Cloud 正式记录；上传下载须经临时文件并校验大小与 Hash |
| Browser Profile 与当前真实登录 Cookie/代理 | 比特浏览器（BitBrowser） | 差异通过显式同步/Diff 流程收敛 |

---

## 4. 会话、认证与安全隔离

### 用户会话与 Agent Token

- **登录会话（`user_sessions`）**：Web 端同一用户允许多个有效会话并存（`HttpOnly` + `SameSite=Lax` Cookie）；Desktop 端同一用户仅允许 **1 条**有效会话（冲突时返回 `DESKTOP_LOGIN_CONFLICT`，用户确认替换后旧端收到 `AUTH_DESKTOP_REPLACED`，停止新本地操作但不中断在途已领取任务）。Desktop WebView 可通过 `X-Session-Token` 传递同一会话凭证。
- **限权 Agent Token**：普通运营与高级运营的 Desktop Tauri 用有效会话调 `POST /api/v1/local-agent/agent-token` 换取签名凭证（管理员登录 Desktop 可看业务页但不获发本机执行凭证）。Token 绑定用户与会话 `expires_at`，**仅驻留 Tauri 与 Agent 进程内存，严禁写入磁盘、日志或暴露给 Vue**。
  - **严格档**：用于领取新任务与发起新本机操作，要求当前会话有效；
  - **上报档**：用于已领取尝试（Attempt）的收尾补报，即使原会话被替换仍可在有效期内按 `task_id + attempt_id + user_id` 幂等回写原结果包，旧尝试返回 `STALE_ATTEMPT`。
- **Local Agent 回环保护**：Local Agent 仅监听 `127.0.0.1`（启动监听禁用反向 DNS 解析以防阻塞），仅执行代码内注册的任务模块，严禁任意命令或动态下发 Python 脚本执行；DeepSeek 等第三方密钥仅存 Cloud 服务端。

### BitBrowser 身份与作用域

- Agent 分页实读 `POST /browser/list` 提取比特主账号 `main_user_id` 与 `profile_user_id`。缺字段、跨页多主账号或空列表无权威源时判定为“无法核实”，阻止一切读写与绑定。
- 首次绑定必须取 Agent 实读值（禁止手填）；窗口唯一身份为 `(user_id, main_user_id, bit_profile_id)`，同一比特主账号不自动跨 Cloud 用户共享窗口权限。

### Desktop 环境身份与本机目录隔离

Desktop `environment=dev/test/prod` 独立于所连接的 Cloud 地址（正式发版强制 `release+prod`，测试包强制 `release+test`，release 包禁止回退系统 Python）：

| 环境 | 默认本地端口 | macOS 数据/日志根（`Application Support` / `Logs`） | Windows 根（`%LOCALAPPDATA%`） |
| :--- | :--- | :--- | :--- |
| `dev` | `18765` | `WTMedia/Dev/{Desktop,Agent}` | `WTMedia\Dev\{Desktop,Agent}` |
| `test` | `28765` | `WTMedia/Test/{Desktop,Agent}` | `WTMedia\Test\{Desktop,Agent}` |
| `prod` | `8765` | `WTMedia/{Desktop,Agent}` | `WTMedia\{Desktop,Agent}` |

应用标识、单实例锁、WebView 存储与卸载清理均与该环境身份严格对齐；用户自选下载目录不属于受管根，不得随清理移动或删除。

---

## 5. 并发、断网退出与恢复原则

1. **互斥与租约**：同一 Browser Profile 同时仅允许运行一个敏感浏览器任务（Agent 本地资源锁 + Cloud 任务租约双重保障）；同一任务行同一时刻仅一个有效 `attempt`。
2. **优雅退出（Draining）**：Desktop 退出时向 Local Agent 发送终止信号（Unix `SIGTERM`）并按 `sidecar.stop_timeout_ms` 等待收尾保存 SQLite 检查点，超时未退才强杀（Agent HTTP 服务须设 `daemon_threads = False` 确保在途请求线程安全汇合）；退出报告必须区分“优雅自退”与“超时强杀”。
3. **高风险保守恢复**：结果先落本地 SQLite 待上报队列再调 Cloud API，断网重启后优先补报、绝不重跑已完成动作。超时任务由 `task-recovery` 收敛：无外部副作用记 `EXECUTION_INTERRUPTED`（可重试）；发布提交、Cookie/Profile 写入等有外部副作用且结果不明时一律记 `RESULT_UNKNOWN` / `result_uncertain`，**严禁盲目自动重试**。
4. **演进红线**：不引入微服务（Kitex）、消息队列（Kafka/RabbitMQ）、动态插件市场、可视化工作流编排器或跨端数据库双向全量同步；破坏性架构变更须先在 `docs/decisions/` 记录 ADR。
