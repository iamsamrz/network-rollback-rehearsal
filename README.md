# Network Rollback Rehearsal

[![Tests](https://github.com/iamsamrz/network-rollback-rehearsal/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/iamsamrz/network-rollback-rehearsal/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/iamsamrz/network-rollback-rehearsal)](https://github.com/iamsamrz/network-rollback-rehearsal/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](#quick-start)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fiamsamrz%2Fnetwork-rollback-rehearsal%2Fcoverage-badge%2Fcoverage-badge.json)](https://github.com/iamsamrz/network-rollback-rehearsal/actions/workflows/tests.yml)

Rehearse a network change and its rollback against a local JSON model. The CLI applies the planned operations in order and reports each modeled setting that differs from the baseline afterward. It runs offline and uses only the Python standard library.

## Quick start

Run from the repository root with Python 3.9 or later.

```sh
python3 rehearsal.py examples/restored.json
python3 rehearsal.py examples/incomplete.json
```

Both fictional plans move a switch uplink and enable a temporary VLAN. The complete rollback restores both ports and removes the VLAN. The incomplete rollback restores both ports and leaves the VLAN enabled. Its report includes this difference.

```json
{
  "status": "incomplete",
  "differences": [
    {"key": "switch-demo/vlan-299/enabled", "expected": null, "actual": true}
  ]
}
```

| Exit code | Meaning |
| --- | --- |
| 0 | Rollback restored all modeled settings |
| 1 | Rollback completed with differences |
| 2 | Input or an operation precondition was invalid. The error goes to stderr. |

## Plan format

- `baseline` maps setting keys to strings, booleans, or integers.
- `change` and `rollback` are ordered arrays of operations. Each operation has a `key`, a `before` value the simulator expects to find, and an `after` value to write.
- Use `null` for an absent setting. An operation with `after: null` removes the key. Value types must match exactly for preconditions and comparisons.
- A successful rehearsal covers the settings explicitly modeled in the plan. Validate reachability, protocol convergence, and device-specific behavior in your lab or change window.

See the [changelog](CHANGELOG.md) and [contribution guide](CONTRIBUTING.md).
