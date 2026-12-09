import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_composed_regressions as gate


class ComposedRegressionsTest(unittest.TestCase):
    def test_mac_requires_shared_and_stack_specific_cases(self):
        linux = {name for _, _, names in gate.selected_checks("linux") for name in names}
        mac = {name for _, _, names in gate.selected_checks("mac") for name in names}
        self.assertEqual(len(linux), 3)
        self.assertEqual(len(mac), 7)
        self.assertLess(linux, mac)
        self.assertIn("batched agent messages retain each original payload's acceptance identity", mac)
        self.assertNotIn("batched agent messages retain each original payload's acceptance identity", linux)

    def test_mac_timeout_accepts_the_exact_title_after_port_repair(self):
        self.assertEqual(gate.case_titles("mac", gate.SEND_TIMEOUT), (gate.SEND_TIMEOUT, gate.MAC_TIMEOUT))
        self.assertEqual(gate.case_titles("linux", gate.SEND_TIMEOUT), (gate.SEND_TIMEOUT,))

    def test_missing_or_skipped_case_fails_even_when_vitest_exits_successfully(self):
        for platform, omitted in (("linux", None), ("mac", None), ("mac", "missing"), ("mac", "skipped")):
            with self.subTest(platform=platform, omitted=omitted), TemporaryDirectory() as root:
                source = Path(root)
                selected = iter(gate.selected_checks(platform))

                def vitest(command, *, cwd, check):
                    workspace, file, names = next(selected)
                    self.assertEqual(cwd, source / "packages" / workspace)
                    self.assertEqual(command[1:3], ["run", file])
                    tests = [{"title": name, "status": "passed"} for name in names]
                    if omitted == "missing":
                        tests.pop()
                    elif omitted == "skipped":
                        tests[-1]["status"] = "skipped"
                    report = Path(command[-1].split("=", 1)[1])
                    report.write_text(json.dumps({
                        "testResults": [{"name": str(cwd / file), "assertionResults": tests}],
                    }))
                    return subprocess.CompletedProcess(command, 0)

                with patch.object(gate.subprocess, "run", side_effect=vitest):
                    self.assertEqual(gate.run_checks(source, platform), omitted is None)
                    self.assertIsNone(next(selected, None))


if __name__ == "__main__":
    unittest.main()
