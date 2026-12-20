import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from greeter import greet  # noqa: E402


class TestGreet(unittest.TestCase):
    def test_greet_hello(self):
        self.assertEqual(greet("Ada"), "Hello, Ada")

    def test_greet_empty_name_raises(self):
        with self.assertRaises(ValueError):
            greet("")


if __name__ == "__main__":
    unittest.main()
