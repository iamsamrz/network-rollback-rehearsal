"""Rehearse a change and its rollback against a fictional offline state."""

import argparse
import json
from pathlib import Path
import sys


class InvalidPlan(ValueError):
    """An input or operation cannot be rehearsed safely."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidPlan(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def valid_value(value):
    return type(value) in (str, bool, int)


def apply(state, steps, phase):
    if not isinstance(steps, list):
        raise InvalidPlan(f"{phase} must be a list")
    for index, step in enumerate(steps, 1):
        where = f"{phase} step {index}"
        if not isinstance(step, dict) or step.keys() != {"key", "before", "after"}:
            raise InvalidPlan(f"{where} requires key, before and after")
        key, before, after = (step[field] for field in ("key", "before", "after"))
        if not isinstance(key, str) or not key.strip():
            raise InvalidPlan(f"{where} requires a nonblank key")
        if any(value is not None and not valid_value(value) for value in (before, after)):
            raise InvalidPlan(f"{where} values must be strings, booleans, integers or null")
        current = state.get(key)
        if type(current) is not type(before) or current != before:
            raise InvalidPlan(f"{where} precondition failed for {key!r}: expected "
                              f"{json.dumps(before)}, found {json.dumps(current)}")
        if after is None:
            state.pop(key, None)
        else:
            state[key] = after


def rehearse(plan):
    if not isinstance(plan, dict) or plan.keys() != {"baseline", "change", "rollback"}:
        raise InvalidPlan("plan requires baseline, change and rollback")
    baseline = plan["baseline"]
    if not isinstance(baseline, dict) or any(
        not key.strip() or not valid_value(value) for key, value in baseline.items()
    ):
        raise InvalidPlan("baseline must map nonblank keys to strings, booleans or integers")
    state = baseline.copy()
    apply(state, plan["change"], "change")
    apply(state, plan["rollback"], "rollback")
    differences = []
    for key in sorted(baseline.keys() | state.keys()):
        expected, actual = baseline.get(key), state.get(key)
        if type(expected) is not type(actual) or expected != actual:
            differences.append({"key": key, "expected": expected, "actual": actual})
    return {"status": "incomplete" if differences else "restored", "differences": differences}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON rehearsal plan")
    args = parser.parse_args(argv)
    try:
        report = rehearse(json.loads(args.plan.read_text(encoding="utf-8"), object_pairs_hook=unique_keys))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Invalid rehearsal: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 1 if report["differences"] else 0


if __name__ == "__main__":
    sys.exit(main())
