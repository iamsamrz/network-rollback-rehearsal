# Changelog

## Unreleased

## [v1.0.0](https://github.com/iamsamrz/network-rollback-rehearsal/releases/tag/v1.0.0)

- Rehearse ordered change and rollback operations against a local JSON baseline.
- Report leftover, removed, and modified settings with their expected and actual values.
- Reject invalid plans and stale operation preconditions with exit code 2.
- Include two fictional switch uplink plans.

### Quick example

```sh
python3 rehearsal.py examples/restored.json
python3 rehearsal.py examples/incomplete.json
```

The complete rollback exits 0. The incomplete rollback exits 1 and reports that the temporary VLAN is still enabled.
