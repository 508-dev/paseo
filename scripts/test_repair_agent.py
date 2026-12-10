import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

agent = runpy.run_path(str(Path(__file__).with_name("repair-agent")))
SHA = "a" * 40
PR = {"number": 8, "title": "Repair Paseo patch stack for edge",
      "author": {"login": "app/github-actions"}, "isCrossRepository": False,
      "headRefName": "repair/edge", "headRefOid": SHA}


class RepairTests(unittest.TestCase):
    def test_only_bot_repairs_from_distribution(self):
        rows = [dict(PR, author={"login":"visitor"}), dict(PR, isCrossRepository=True), PR]
        self.assertEqual(list(agent["repairs"](rows)), [("edge", PR)])

    def poll(self, projects, workspace_project="Paseo", passes=1, rows=(PR,)):
        def output(cmd, **kwargs):
            if cmd[0] == "gh":
                return json.dumps(rows)
            if cmd[0] == "git":
                return SHA
            if cmd[:3] == ["paseo", "project", "ls"]:
                return json.dumps(projects)
            if cmd[:3] == ["paseo", "workspace", "create"]:
                cwd = cmd[cmd.index("--path") + 1]
                return json.dumps({"workspaceId": f"wks-{Path(cwd).name}",
                                   "project": workspace_project, "cwd": cwd})
            raise AssertionError(cmd)

        with tempfile.TemporaryDirectory() as state, \
             patch.dict("os.environ", {"XDG_STATE_HOME": state, "PASEO_REPAIR_PROJECT_ID": ""}), \
             patch("subprocess.check_output", side_effect=output) as read, \
             patch("subprocess.run") as run, patch("sys.argv", ["repair-agent", "pending"]):
            error = None
            try:
                for _ in range(passes):
                    agent["main"]()
            except RuntimeError as exc:
                error = str(exc)
        return read.call_args_list, run.call_args_list, error

    def test_two_repairs_share_only_the_project_and_repeat_poll_skips_both(self):
        project_id = agent["DEFAULT_PROJECT_ID"]
        reads, writes, error = self.poll(
            [{"projectId": project_id, "name": "Paseo"}], passes=2,
            rows=(PR, dict(PR, number=9)),
        )
        self.assertIsNone(error)
        workspaces = [call.args[0] for call in reads
                      if call.args[0][:3] == ["paseo", "workspace", "create"]]
        launches = [call for call in writes if call.args[0][:2] == ["paseo", "run"]]
        fetches = [call.args[0] for call in writes if call.args[0][:2] == ["git", "fetch"]]
        self.assertEqual(len(workspaces), 2)
        self.assertEqual(len(launches), 2)
        self.assertEqual([cmd[-1] for cmd in fetches], ["refs/pull/8/head", "refs/pull/9/head"])
        for workspace, launch, fetch in zip(workspaces, launches, fetches):
            cwd = workspace[workspace.index("--path") + 1]
            self.assertEqual(workspace[workspace.index("--project") + 1], project_id)
            self.assertEqual(fetch[2], "https://github.com/508-dev/paseo.git")
            self.assertEqual(launch.kwargs["cwd"], cwd)
            cmd = launch.args[0]
            self.assertEqual(cmd[cmd.index("--workspace") + 1], f"wks-{Path(cwd).name}")
            self.assertEqual(cmd[cmd.index("--provider") + 1], "codex/gpt-6.2-sol")
            self.assertEqual(cmd[cmd.index("--mode") + 1], "auto-review")
            self.assertNotIn("--new-workspace", cmd)
        self.assertNotEqual(launches[0].kwargs["cwd"], launches[1].kwargs["cwd"])

    def test_missing_project_stops_before_checkout(self):
        _, writes, error = self.poll([])
        self.assertIn("dispatch paused", error)
        self.assertEqual(writes, [])

    def test_wrong_workspace_does_not_launch_agent(self):
        _, writes, error = self.poll(
            [{"projectId": agent["DEFAULT_PROJECT_ID"], "name": "Paseo"}],
            workspace_project="repair-8",
        )
        self.assertIn("Unexpected Paseo workspace", error)
        self.assertFalse(any(call.args[0][0] == "paseo" for call in writes))
