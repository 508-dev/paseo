import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).with_name("repair.sh").resolve()
TARGET = "a" * 40
DISTRIBUTION = "b" * 40
CANDIDATE = f"v0.20.3-{TARGET[:12]}-{DISTRIBUTION[:12]}"
SHIM = '''
import json
import os
from pathlib import Path
import sys

command = [Path(sys.argv[0]).name, *sys.argv[1:]]
with open(os.environ["CALLS"], "a") as log:
    print(json.dumps(command), file=log)
if command[:3] == ["gh", "pr", "list"]:
    print(os.environ["OPEN_PRS"])
elif command[:2] == ["git", "ls-remote"]:
    sys.exit(2)
'''


class RepairWorkflowTests(unittest.TestCase):
    def run_repair(self, *, open_prs=(), **overrides):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            for name in ("git", "gh"):
                command = bin_dir / name
                command.write_text(f"#!{sys.executable}\n" + SHIM)
                command.chmod(0o700)
            # A successful repair should merely link the failure, even if a log is present.
            (root / "logs").mkdir()
            (root / "logs/linux.txt").write_text("UNTRUSTED LOG CONTENT")
            env = {
                "PATH": f"{bin_dir}:{os.environ['PATH']}",
                "GITHUB_REPOSITORY": "508-dev/paseo",
                "GITHUB_REF": "refs/heads/main",
                "GITHUB_EVENT_NAME": "schedule",
                "GITHUB_SHA": DISTRIBUTION,
                "GITHUB_RUN_ID": "123",
                "TRACK": "v0.20.3",
                "TARGET": TARGET,
                "CANDIDATE": CANDIDATE,
                "VERIFY_RESULT": "failure",
                "COMPOSED": "true",
                "LINUX_QA_FAILURE": "",
                "MAC_QA_FAILURE": "",
                "CALLS": str(root / "calls.jsonl"),
                "OPEN_PRS": json.dumps(open_prs),
                **overrides,
            }
            result = subprocess.run(["bash", SCRIPT], cwd=root, env=env, capture_output=True, text=True)
            pr_file = root / "repairs/v0.20.3.md"
            body = pr_file.read_text() if pr_file.exists() else ""
            calls_file = Path(env["CALLS"])
            calls = [json.loads(line) for line in calls_file.read_text().splitlines()] if calls_file.exists() else []
            return result, body, calls

    def test_compose_and_qa_failures_use_existing_repair_pr_path(self):
        cases = (
            ({"COMPOSED": "false"}, "`compose`"),
            ({"LINUX_QA_FAILURE": "linux-qa"}, "`linux-qa`"),
            ({"MAC_QA_FAILURE": "mac-qa"}, "`mac-qa`"),
            ({"LINUX_QA_FAILURE": "linux-qa", "MAC_QA_FAILURE": "mac-qa"}, "`linux-qa` `mac-qa`"),
        )
        for flags, stages in cases:
            with self.subTest(flags=flags):
                result, body, calls = self.run_repair(**flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"Failed stages: {stages}\n", body)
                self.assertIn(f"Candidate: `{CANDIDATE}`", body)
                self.assertIn(f"Upstream commit: `{TARGET}`", body)
                self.assertIn("https://github.com/508-dev/paseo/actions/runs/123", body)
                self.assertNotIn("UNTRUSTED LOG CONTENT", body)
                self.assertEqual(calls[-1][:3], ["gh", "pr", "create"])
                self.assertIn("--draft", calls[-1])

    def test_infrastructure_only_or_untrusted_context_cannot_open_a_repair(self):
        for overrides in (
            {},  # verification failed without a confirmed stage
            {"COMPOSED": "", "MAC_QA_FAILURE": "mac-qa"},
            {"LINUX_QA_FAILURE": "$(executable)"},
            {"MAC_QA_FAILURE": "mac-qa", "VERIFY_RESULT": "cancelled"},
            {"MAC_QA_FAILURE": "mac-qa", "VERIFY_RESULT": "skipped"},
            {"MAC_QA_FAILURE": "mac-qa", "GITHUB_EVENT_NAME": "pull_request"},
            {"MAC_QA_FAILURE": "mac-qa", "GITHUB_REPOSITORY": "fork/paseo"},
            {"MAC_QA_FAILURE": "mac-qa", "GITHUB_REF": "refs/heads/topic"},
            {"MAC_QA_FAILURE": "mac-qa", "CANDIDATE": "another-candidate"},
        ):
            with self.subTest(overrides=overrides):
                result, body, calls = self.run_repair(**overrides)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(body)
                self.assertEqual(calls, [])

    def test_an_open_bot_repair_for_the_track_deduplicates_qa_failure(self):
        result, body, calls = self.run_repair(
            open_prs=[{
                "title": "Repair Paseo patch stack for v0.20.3",
                "author": {"login": "app/github-actions"},
                "isCrossRepository": False,
            }],
            MAC_QA_FAILURE="mac-qa",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(body)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:3], ["gh", "pr", "list"])


if __name__ == "__main__":
    unittest.main()
