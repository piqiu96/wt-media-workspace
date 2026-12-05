---
name: cross-repo-contract-change
description: Manage provider-owned contract changes and generated consumer updates.
---

# Cross-Repo Contract Change

Use this skill from Workspace for cross-repository contract changes. Cloud provides the business and Cloud-Agent contracts. Agent provides the local contracts. Select consumers for the affected contract from the machine map.

## Sequence

1. Start at `wt-media-workspace/docs/contracts/contract-map.md`. Look up the contract's `owner`, `path`, revision and consumers in `wt-media-workspace/config/contract-map.yaml`. Resolve the owner's checkout through the Workspace repository map or the registered CHG worktrees, then open the definition inside that checkout.
2. Update provider contract files.
3. Decide whether the change is compatible.
4. Regenerate consumer code if generators exist.
5. Update `config/contract-map.yaml` or compatibility docs if ownership changes.
6. Update release matrix after validation.

## Blocking Conditions

- Breaking change without a decision record under `docs/decisions`.
- Consumer update without provider contract update.
- Runtime code copying contract definitions by hand.
