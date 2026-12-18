#!/usr/bin/env python3
"""Compare the results of pytest and of the gunittest runner for each test file.

Usage: compare_pytest_gunittest_results.py JUNIT_XML RUNNER_OUTPUT_DIR...

The gunittest runner reports the number of tests per file only as the
"Ran N tests" and "OK (skipped=K)" lines of the stderr of each file.
Prints a table with one line per test file and the lines of the files which
differ, and returns 1 if there is any difference.
"""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def pytest_results(junit_xml):
    """Return {file without extension: [tests, skipped, failed]} from JUnit XML."""
    results = {}
    for case in ET.parse(junit_xml).getroot().iter("testcase"):
        # The class name is the node id with dots instead of slashes, so the
        # name of the file is the part up to the first test module name
        # after "testsuite".
        match = re.match(r"(.*\.testsuite\.[^.]+)", case.get("classname", ""))
        if not match:
            continue
        counts = results.setdefault(match.group(1), [0, 0, 0])
        counts[0] += 1
        if case.find("skipped") is not None:
            counts[1] += 1
        if case.find("failure") is not None or case.find("error") is not None:
            counts[2] += 1
    return results


def runner_results(output_dir):
    """Return {file without extension: [tests, skipped, failed]} of one run."""
    results = {}
    output_dir = Path(output_dir)
    for stderr in output_dir.glob("**/stderr.txt"):
        text = stderr.read_text(errors="replace")
        ran = re.search(r"^Ran (\d+) tests? in", text, re.MULTILINE)
        # The last line of the unittest output, for example
        # "FAILED (failures=1, skipped=2, expected failures=1)".
        result = re.findall(r"^(?:OK|FAILED)(?: \((.*)\))?$", text, re.MULTILINE)
        details = result[-1] if result else ""
        skipped = re.search(r"skipped=(\d+)", details)
        # Expected failures are not failures.
        failed = sum(
            int(n)
            for n in re.findall(r"(?<!expected )(?:failures|errors)=(\d+)", details)
        )
        # Shell tests have no test counts, only a status.
        status = re.search(
            r"^status=(\w+)",
            (stderr.parent / "test_keyvalue_result.txt").read_text(),
            re.MULTILINE,
        )
        if status and status.group(1) != "passed":
            failed = max(failed, 1)
        # The output is in <directories of the tool>/<test file name>.
        relative = stderr.parent.relative_to(output_dir)
        key = ".".join(relative.parent.parts) + ".testsuite." + relative.name
        results[key] = [
            int(ran.group(1)) if ran else 0,
            int(skipped.group(1)) if skipped else 0,
            failed,
        ]
    return results


def same_result(py, run):
    """Return "same" or what differs between the pytest and the runner counts."""
    if py is None:
        return "only in the runner"
    if run is None:
        return "only in pytest"
    if py == run:
        return "same"
    # A class skipped as a whole is one skipped test for the runner and one
    # for each of its tests for pytest.
    if run[0] == 0 and run[2] == 0 and run[1] > 0 and py[0] == py[1] and py[2] == 0:
        return "same (skipped as a whole)"
    return "different counts"


def main():
    pytest = pytest_results(sys.argv[1])
    runner = {}
    for output_dir in sys.argv[2:]:
        runner.update(runner_results(output_dir))
    # The runner runs in the directory of a category, pytest in the top one.
    pytest_by_tail = {}
    for key, counts in pytest.items():
        pytest_by_tail[key.split(".", 1)[1]] = (key, counts)
    differences = 0
    print("| file | pytest tests/skipped/failed | runner tests/skipped/failed | |")
    print("| --- | --- | --- | --- |")
    for tail in sorted(set(pytest_by_tail) | set(runner)):
        py = pytest_by_tail.get(tail, (None, None))[1]
        run = runner.get(tail)
        note = same_result(py, run)
        if not note.startswith("same"):
            differences += 1
        print(f"| {tail} | {py} | {run} | {note} |")
    print(
        f"\n{differences} of {len(set(pytest_by_tail) | set(runner))} files differ or are in one only"
    )
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
