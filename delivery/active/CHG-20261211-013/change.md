---
id: CHG-20261211-013
parent: delivery/milestones/M-oss-storage.md#阶段三双端本地硬盘-cas-缓存与桌面端清理接线
status: VERIFYING
depends_on: ["CHG-20261211-011"]
affected_repos: ["wt-media-agent", "wt-media-cloud", "wt-media-desktop", "wt-media-workspace"]
risk: M
---

# CHG-20261211-013：Local Agent & Cloud Worker 本地硬盘 CAS 缓存与桌面端清理接入

## Change

按 [ADR-0002](../../../docs/decisions/0002-oss-storage-and-caching.md) 落地双端本地硬盘内容寻址缓存（CAS，按 `sha256` 落盘 + 硬链接零拷贝复用，不占内存）：

1. **Local Agent（`wt-media-agent`）本地硬盘 CAS**：
   - 新增 `storage/blob_cache.py`：管理 `<data_dir>/cache/blobs/<sha[:2]>/<sha>` 缓存池、mtime LRU 追踪与自动淘汰（默认上限 **10GB / 14 天**）。
   - 改造 `runner/publication_preparation.py`：下载前按 `sha256 + size` 查本地 CAS，命中即 `os.link()`（跨分区降级 copy）零拷贝挂入尝试目录；未命中走 `download_verified` 校验后原子迁入 CAS 再硬链接。
   - 在 Local API 暴露缓存统计与一键清理端点（如 `GET /api/v1/cache/blobs`、`POST /api/v1/cache/blobs/clear`），由 Desktop 安全桥调用。
2. **Cloud Compose Worker（`wt-media-cloud`）本地硬盘只读 CAS**：
   - 新增 `internal/modules/production/compose/blob_cache.go`：管理 Worker 本地 `<work_dir>/cache/blobs/`（默认上限 **20GB** LRU），对源视频、片头/广告视频、片尾切片命中 `sha256` 后通过 `os.Link()` 零拷贝挂入 `runDir`。
3. **Desktop（`wt-media-desktop` + `wt-media-cloud/web`）本地缓存展示与一键清理**：
   - 在 Desktop 现有本地存储与清理面板纳入 Agent CAS 缓存体积展示与一键清理（清理时跳过正在被运行中任务持有的文件，不影响任何业务状态）。

### 按序执行任务

- [x] **Task 1 (`wt-media-agent`)** — 实现 `storage/blob_cache.py`、接入 `publication_preparation.py`、`bootstrap/app.py` 与 Local API 统计/清理接口，补齐单测。
- [x] **Task 2 (`wt-media-cloud`)** — 实现 `compose/blob_cache.go` 并接入 `execution.go` / `execution_resources.go` / `cmd/compose-worker/main.go`，补齐单测。
- [x] **Task 3 (`wt-media-desktop`)** — 在 `commands/storage.rs` 与 `commands/cleanup.rs` 将 Agent CAS 媒体缓存纳入桌面端“缓存”占用统计与一键清理（零 IPC 契约破坏），补齐单测。
- [x] **Task 4 (联检)** — 全量通过 `wt-media-agent`、`wt-media-cloud`（Go + Web）、`wt-media-desktop`（`cargo test`）与 `wt-media-workspace` 全部验证脚本。

## Done When

- [x] 同一成片多平台分发或重试时，Agent 第 2 次命中本地 CAS 零远端下载并校验通过；超 10GB / 14 天自动 LRU 清理。
- [x] Cloud Worker 重复使用同素材/广告片/片尾切片时命中本地硬盘 CAS（20GB LRU）。
- [x] Desktop 本地存储面板可见发布缓存占用并支持安全一键清理。
- [x] 四仓验证脚本全部退出 0。

## 执行期补充与验收记录

- **执行期补充约束**：遵循 `wt-media-agent` R10 层间依赖约束，`blob_cache.py` 归入 `storage/blob_cache.py`；Desktop 通过已有的 `app_paths::agent_directories` 直接统计并安全清理 `<agent_data>/cache/blobs`，无需改动 IPC 契约。
- **实测验证结果**：
  - `wt-media-cloud` 分支 `feat/oss-storage-unification` 提交 `48691ff6`（5 files changed, +313/-3）
  - `wt-media-agent` 分支 `feat/oss-storage-unification` 提交 `56d226c`（7 files changed, +403/-5）；`bash scripts/test.sh` 1106/1106 tests 全量通过
  - `wt-media-desktop` 分支 `feat/oss-storage-unification` 提交 `e0098bd`（4 files changed, +74/-6）；`cargo test` 566 passed / 0 failed
