---
name: agent-platform-adapter-change
description: Add or modify Agent platform adapters for Douyin, Bilibili, or Baijiahao.
---

# Agent Platform Adapter Change

Use this skill in the Agent checkout when changing platform-specific execution behavior. Read the capability boundary in the selected Workspace checkout at `wt-media-workspace/docs/decisions/0034-agent-platform-capabilities-and-publish-boundary.md`.

## Check

- Platform API calls stay under `src/wt_media_agent/clients/<platform>/`.
  Independent capabilities belong under `src/wt_media_agent/platforms/` (ADR-0034):
  `src/wt_media_agent/platforms/publish.py` defines the publication contract; `src/wt_media_agent/platforms/baidu/publisher.py` contains
  BaiduPublisher and BrowserPublisher. Common browser sessions/CDP/Cookie access
  remain in `src/wt_media_agent/services/browser/`. Capabilities may combine API and browser work.
- Publication method is explicitly/default `PublishMethod.BROWSER` for the current
  implementation. Unsupported methods fail before publication actions; do not
  add API stubs, automatic channel fallback or default submit permission.
- High-risk actions report uncertain results when confirmation fails.
- Capabilities organize execution steps, but never duplicate Cloud authorization,
  formal state transitions, task persistence or retry decisions.
- Agent does not decide formal Cloud business status.
- External e2e actions require explicit opt-in.

## Output

Summarize platform, action type, risk handling, and test isolation.
