---
name: common-architecture-review
description: Review changes against WT Media architecture boundaries before modifying runtime repositories.
---

# Common Architecture Review

Use this skill before architecture-sensitive changes in any repository. Read decisions in the selected Workspace checkout.

## Check

- Cloud remains the business fact center.
- Agent remains the execution entry for external platforms, local files, and browser automation. Cloud owns M4-M5 video composition under `wt-media-workspace/docs/decisions/0017-m4-m5-cloud-owned-content-production.md`.
- Desktop remains a local shell and does not duplicate Cloud business Web.
- Runtime repositories do not depend on Workspace at build or runtime.
- Introducing microservices, MQ, dynamic plugins, or workflow engines requires a decision under `wt-media-workspace/docs/decisions`.

## Output

Summarize affected boundaries, required contracts, and verification steps.
