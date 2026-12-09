import unittest
from watch import candidates


class TagTests(unittest.TestCase):
    def test_tags_are_peeled_and_prereleases_are_excluded(self):
        refs = """111 refs/heads/main
222 refs/tags/v0.20.2
333 refs/tags/v0.20.2^{}
444 refs/tags/v0.20.3
555 refs/tags/v0.20.4-beta.1
666 refs/tags/v0.19.3
777 refs/tags/desktop-v0.20.5"""
        self.assertEqual(candidates(refs), [
            {"name": "v0.20.2", "sha": "333"},
            {"name": "v0.20.3", "sha": "444"},
            {"name": "edge", "sha": "111"},
        ])
