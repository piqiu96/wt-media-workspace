---
name: release-cross-platform-verification
description: Verify a validated Cloud, Agent, and Desktop release combination.
---

# Release Cross-Platform Verification

Use this skill when preparing or reviewing `wt-media-workspace/config/release-matrix.yaml` in the selected Workspace checkout. Compare the release inputs with the corresponding Cloud, Agent and Desktop provider definitions or consumer locks.

## Check

- Cloud version and migrations are recorded.
- Local Agent and Cloud Agent versions are recorded.
- Desktop version and target platforms are recorded.
- Contract revisions match provider repositories.
- Windows x64, macOS Intel, and macOS Apple Silicon verification status is explicit.
- External platform e2e tests use isolated accounts and explicit opt-in.

## Output

Record the verified combination in the Workspace release matrix and list residual risks.
