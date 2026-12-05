# ADR-0017：M4-M5 视频合成由 Cloud 内部执行

- Status: Accepted
- Date: 2026-09-24

## Context

原方案让 Local Agent 合成人工任务，Cloud Agent 合成定时任务。两条路径都要维护 FFmpeg 环境、文件状态和故障恢复，人工生产还会因运营电脑离线而中断。视频合成本身只依赖 Cloud 能取得的素材和配置。

## Decision

人工和自动生产统一创建 `compose_task`。Cloud Compose Worker 从 MySQL 原子领取任务，在有界并发下调用 FFmpeg。HTTP Server 受理请求，Scheduler 创建到期任务，耗时执行与两者分开。策略直接持有计划，真实成功后才登记成片，省去通用 Agent 任务、成片池和领取关系。

运营电脑只在用户要将文件落到本机时参与传输。浏览器身份、Cookie 和平台发布等本机能力继续由 Agent 承担。进程与文件传输的具体边界见[内容生产设计 §4](../engineering/specs/内容生产设计.md#4-进程模型)。

## Consequences

Desktop 离线时生产仍可继续，人工与定时生产共用一套执行环境和恢复机制。代价是 Cloud 承担编码所需的 CPU、内存、带宽和临时磁盘，也负责 FFmpeg 版本和存储完整性。数据库领取与租约足以覆盖当前并发规模，因此保留模块化单体和独立进程。恢复与提交条件见[领取、并发与恢复](../engineering/specs/内容生产设计.md#5-领取并发与恢复)及[对象存储提交](../engineering/specs/内容生产设计.md#63-对象存储提交)。
