import subprocess
import tempfile
import unittest

from compose import select_entry


class PortSelectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = temporary.name
        self.git("init", "--quiet")
        self.tree = self.git("mktree", input="")
        self.root = self.commit("common root")

    def git(self, *args, input=None):
        return subprocess.run(
            [
                "git", "-C", self.directory,
                "-c", "user.name=Port Test", "-c", "user.email=port@example.test",
                *args,
            ],
            check=True, capture_output=True, text=True, input=input,
        ).stdout.strip()

    def commit(self, message, *parents):
        parent_args = [part for parent in parents for part in ("-p", parent)]
        return self.git("commit-tree", self.tree, *parent_args, "-m", message)

    def test_nearer_port_wins_even_when_an_older_port_loads_later(self):
        stable = {"base": self.commit("stable", self.root)}
        edge = {"base": self.commit("edge", stable["base"])}
        target = self.commit("future main", edge["base"])

        self.assertIs(select_entry(self.directory, target, [edge, stable]), edge)

    def test_nearest_parent_path_can_run_through_either_side_of_a_merge(self):
        stable = {"base": self.commit("stable", self.root)}
        edge = {"base": self.commit("edge", self.root)}
        stable_tip = self.commit("another stable commit", stable["base"])
        target = self.commit("merge main into stable", stable_tip, edge["base"])

        self.assertIs(select_entry(self.directory, target, [edge, stable]), edge)

    def test_equal_distances_keep_later_entry_precedence(self):
        edge = {"base": self.commit("edge", self.root)}
        stable = {"base": self.commit("stable", self.root)}
        target = self.commit("merge", edge["base"], stable["base"])

        self.assertIs(select_entry(self.directory, target, [edge, stable]), stable)
        self.assertIs(select_entry(self.directory, target, [stable, edge]), edge)

    def test_exact_pin_keeps_later_entry_precedence(self):
        target = self.commit("pinned release", self.root)
        default = {"base": target, "head": "default"}
        override = {"base": target, "head": "override"}
        older = {"base": self.root}

        self.assertIs(select_entry(self.directory, target, [default, override, older]), override)

    def test_divergent_and_unavailable_bases_are_ineligible(self):
        stable = {"base": self.commit("stable release", self.root)}
        edge = {"base": self.commit("main", self.root)}
        target = self.commit("future main", edge["base"])
        missing = {"base": "f" * 40}

        self.assertIs(select_entry(self.directory, target, [edge, stable, missing]), edge)
        self.assertIsNone(select_entry(self.directory, target, [stable, missing]))
