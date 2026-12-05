import unittest

from robotica.link_loss_timing import parse_line


class ParseLineTests(unittest.TestCase):
    def test_line_with_time_and_event(self):
        self.assertEqual(
            parse_line("[18:51:15.876] SAFE_STOPPED:STOPPED:LINK_LOST"),
            ("18:51:15.876", "SAFE_STOPPED:STOPPED:LINK_LOST"),
        )

    def test_line_without_bracket_returns_none(self):
        self.assertIsNone(parse_line("Panel web: error en una petición"))

    def test_line_without_closing_bracket_returns_none(self):
        self.assertIsNone(parse_line("[18:51:15.876 SIN CIERRE"))


if __name__ == "__main__":
    unittest.main()