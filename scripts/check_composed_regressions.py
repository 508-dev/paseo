"""Run the regression cases shared by reviewed ports and the Mac stack's extra cases."""

import argparse
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

SEND_TIMEOUT = "sending a message times out after 150 seconds without a response"
MAC_TIMEOUT = "sending a message times out after 180 seconds without a response"

CHECKS = (
    (
        "protocol",
        "src/chunked-transport.test.ts",
        ("bounds logical messages waiting behind a blocked writer",),
        ("rejects queue overflow before admission and notifies the socket owner",),
    ),
    (
        "client",
        "src/daemon-client.test.ts",
        (SEND_TIMEOUT,),
        (
            "classifies output capacity rejection as unsent without reclassifying the active creation (modern: false)",
            "classifies output capacity rejection as unsent without reclassifying the active creation (modern: true)",
        ),
    ),
    (
        "server",
        "src/server/agent/agent-manager.test.ts",
        (),
        ("batched agent messages retain each original payload's acceptance identity",),
    ),
    (
        "server",
        "src/server/agent/providers/opencode/bridge.test.ts",
        ("advertises agent-scoped schemas that execute through both bridge plugins",),
        (),
    ),
)


def selected_checks(platform):
    for workspace, file, shared, mac in CHECKS:
        names = shared + (mac if platform == "mac" else ())
        if names:
            yield workspace, file, names


def passed_tests(report, file):
    return {
        test["title"]
        for suite in report["testResults"]
        if Path(suite["name"]).resolve() == file
        for test in suite["assertionResults"]
        if test["status"] == "passed"
    }


def case_titles(platform, name):
    # The Mac ports extend the send timeout to 180 seconds.
    if platform == "mac" and name == SEND_TIMEOUT:
        return (name, MAC_TIMEOUT)
    return (name,)


def run_checks(source, platform):
    source = source.resolve()
    vitest = source / "node_modules/.bin/vitest"
    ok = True
    with TemporaryDirectory(prefix="paseo-port-regressions-") as scratch:
        for index, (workspace, file, names) in enumerate(selected_checks(platform)):
            cwd = source / "packages" / workspace
            report = Path(scratch) / f"result-{index}.json"
            titles_by_case = {name: case_titles(platform, name) for name in names}
            # Vitest matches the full name, which can have an enclosing suite prefix.
            pattern = "(?:" + "|".join(
                re.escape(title) for titles in titles_by_case.values() for title in titles
            ) + ")$"
            print(f"Checking {platform} composition: {workspace}/{file}", flush=True)
            result = subprocess.run(
                [
                    str(vitest), "run", file, "--testNamePattern", pattern,
                    "--reporter=default", "--reporter=json", f"--outputFile.json={report}",
                ],
                cwd=cwd,
                check=False,
            )
            passed = passed_tests(json.loads(report.read_text()), cwd / file) if report.is_file() else set()
            missing = {name for name, titles in titles_by_case.items() if passed.isdisjoint(titles)}
            for name in sorted(missing):
                print(f"Required case did not pass: {name}", flush=True)
            ok = ok and result.returncode == 0 and not missing
    return ok


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("platform", choices=("linux", "mac"))
    args = parser.parse_args()
    raise SystemExit(0 if run_checks(args.source, args.platform) else 1)
