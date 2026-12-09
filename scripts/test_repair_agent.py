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

    def test_repeat_poll_dispatches_once(self):
        def output(cmd, **kwargs):
            return json.dumps([PR]) if cmd[0] == "gh" else SHA
        with tempfile.TemporaryDirectory() as state, patch.dict("os.environ", {"XDG_STATE_HOME":state}), \
             patch("subprocess.check_output", side_effect=output), patch("subprocess.run") as run, \
             patch("sys.argv", ["repair-agent","pending","codex/gpt-6.2-sol"]):
            agent["main"]()
            agent["main"]()
        self.assertEqual(sum(call.args[0][0] == "paseo" for call in run.call_args_list), 1)
