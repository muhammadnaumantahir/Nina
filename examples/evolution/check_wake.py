"""Select this test and a disposable copy of wake_before.py in Tools → Evolution."""
import unittest

import candidate


class WakeContract(unittest.TestCase):
    def test_ordinary(self):
        self.assertEqual(candidate.wake_request("Hey, Nina! Show tasks"), "Show tasks")

    def test_optional_hyphen(self):
        self.assertEqual(candidate.wake_request("Hey-Nina, show tasks"), "show tasks")

    def test_ambient(self):
        self.assertIsNone(candidate.wake_request("They said Hey Nina earlier"))

    def test_other_name(self):
        self.assertIsNone(candidate.wake_request("Hey Ninas"))
