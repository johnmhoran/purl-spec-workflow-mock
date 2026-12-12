#!/usr/bin/env python3
"""
- This script is based on chats with ChatGPT and Claude, guided and tested by
  a human.
- The goal: Add sequential test_case_id values to PURL test cases, and track
  and report issues/errors.
- Sample command:
  python \
  add_test_case_ids.py \
  ~ dev/package-url/purl-spec/tests
"""

import argparse
import json
import sys
from pathlib import Path


def prepare_file(path: Path) -> tuple[str | None, int, bool, list[str]]:
    """Prepare one file and return updated text, count, changed flag, and errors."""

    prefix = path.name.removesuffix("-test.json")
    errors = []

    try:
        original = path.read_text(encoding="utf-8")
        document = json.loads(original)
    except (OSError, json.JSONDecodeError) as error:
        return None, 0, False, [f"{path}: {error}"]

    if not isinstance(document, dict):
        return None, 0, False, [f"{path}: expected a top-level JSON object"]

    cases = document.get("tests")
    if not isinstance(cases, list):
        return None, 0, False, [f"{path}: expected a 'tests' array"]

    updated_cases = []

    for number, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            errors.append(f"{path}: tests[{number - 1}] is not a JSON object")
            continue

        identifier = f"{prefix}-{number:03d}"

        if "test_case_id" in case and case["test_case_id"] != identifier:
            errors.append(
                f"{path}: tests[{number - 1}] has ID "
                f"{case['test_case_id']!r}; expected {identifier!r}"
            )

        updated_cases.append(
            {
                "test_case_id": identifier,
                **{key: value for key, value in case.items() if key != "test_case_id"},
            }
        )

    document["tests"] = updated_cases
    updated = json.dumps(document, indent=2, ensure_ascii=False) + "\n"

    return updated, len(cases), updated != original, errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Add sequential test_case_id values to PURL test cases."
    )
    parser.add_argument("tests_dir", type=Path, help="the tests/ directory")
    parser.add_argument(
        "--write", action="store_true", help="write changes to the JSON files"
    )
    args = parser.parse_args()

    if not args.tests_dir.is_dir():
        parser.error(f"not a directory: {args.tests_dir}")

    files = []
    for name in ("spec", "types"):
        folder = args.tests_dir / name
        if not folder.is_dir():
            parser.error(f"directory not found: {folder}")
        files.extend(sorted(folder.glob("*-test.json")))

    if not files:
        parser.error("no *-test.json files found")

    prepared = []
    errors = []

    # Check every file before deciding whether any files can be written.
    for path in files:
        updated, count, changed, file_errors = prepare_file(path)
        errors.extend(file_errors)

        if updated is not None:
            prepared.append((path, updated, count, changed))

    if errors:
        print(f"\nFound {len(errors)} problem(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)

        print(
            f"\nNo files were changed. Checked {len(files)} file(s).",
            file=sys.stderr,
        )
        return 1

    total_cases = sum(count for _, _, count, _ in prepared)
    changed_files = sum(changed for _, _, _, changed in prepared)

    if args.write:
        try:
            for path, updated, _, changed in prepared:
                if changed:
                    path.write_text(updated, encoding="utf-8")
        except OSError as error:
            print(f"ERROR writing file: {error}", file=sys.stderr)
            return 1

        print(
            f"Updated {changed_files} of {len(files)} file(s); "
            f"processed {total_cases} test case(s)."
        )
    else:
        print(
            f"Preview: {changed_files} of {len(files)} file(s) would change; "
            f"{total_cases} test case(s) checked."
        )
        print("Rerun with --write to apply the changes.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
