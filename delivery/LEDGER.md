# Delivery Ledger

This file lists active delivery records. It is not a historical archive.

Completed or superseded slices leave this index after their remaining work has a confirmed owner. Git and PRs retain implementation history.

| Change | Title | Status | Current Repository |
|---|---|---|---|
| CHG-20261211-001 | 平台执行引擎底座统一、目录合并与身份/指标 API 化 | VERIFYING | wt-media-agent、wt-media-workspace |
| CHG-20261211-002 | B 站与百家号评论同步/互动双模 API 化与无头执行升级 | VERIFYING | wt-media-agent、wt-media-workspace |
| CHG-20261211-003 | 阶段三扩展（LocalBrowserDriver / 匿名代理池 / B 站 UPOS 直传 / 小红书）与旧代码退场 | VERIFYING | wt-media-agent、wt-media-cloud、wt-media-workspace |
| CHG-20261211-011 | 彻底清退 data 桶、修复视频/封面合成与全站图片直连公开缓存 | VERIFYING | wt-media-cloud、wt-media-workspace |
| CHG-20261211-012 | 第三方素材封面 WebP 缩略图转存与 OSS 全生命周期自动退场（GC） | VERIFYING | wt-media-cloud、wt-media-workspace |
| CHG-20261211-013 | Local Agent & Cloud Worker 本地硬盘 CAS 缓存与桌面端清理接入 | VERIFYING | wt-media-agent、wt-media-cloud、wt-media-desktop、wt-media-workspace |
| CHG-20261212-001 | 账号级指标与评论同步、发稿控频与风控熔断、B 站浏览器执行精简 | VERIFYING | wt-media-workspace、wt-media-cloud、wt-media-agent |
| CHG-20261214-001 | 发布任务 9 态状态机收口、异常反脆弱、结构化日志与 UI 瘦身治理 | VERIFYING | wt-media-workspace、wt-media-cloud、wt-media-agent、wt-media-desktop |
| CHG-20261217-001 | 文件三层收口、合成策略视频资产引用、唯一模板收口与跨仓冗余代码清场 | IMPLEMENTING | wt-media-cloud、wt-media-desktop、wt-media-agent、wt-media-workspace |
| CHG-20261217-002 | 全系统媒体画幅 `aspect` 基准统一、合成三层积木抽象与成片多候选封面 | VERIFYING | wt-media-cloud、wt-media-workspace |
