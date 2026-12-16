import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from browser_engineering.main import *


# TODO: add tests ASAP
# file:///path/goes/there (default blank, no args)
# http://example.org/index.html
# https://example.org/index.html
# data:text/html,Hello world!
# view-source:https://example.org/index.html

class URLTestingCLI(unittest.TestCase):
    def test_blank_no_args(self):
        output = io.StringIO()
        with patch("sys.argv", ["browser-engineering"]), redirect_stdout(output):
            main()

        text = output.getvalue()
        self.assertIn("Hello, worldddddddd?", text)
        self.assertIn("<div>", text)


if __name__ == '__main__':
    unittest.main()
