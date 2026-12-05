import unittest

from robotica.link_loss_timing import link_loss_seconds, parse_line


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


class LinkLossSecondsTests(unittest.TestCase):
    def test_reads_heartbeat_age_when_link_lost(self):
        lines = [
            "[18:51:15.876] SAFE_STOPPED:STOPPED:LINK_LOST",
            '{"final": {"stop_source": "LINK_LOST", "stop_reason": "PANEL_HEARTBEAT_AGE:1.0129"}}',
        ]
        self.assertAlmostEqual(link_loss_seconds(lines), 1.0129)

    def test_other_stop_source_returns_none(self):
        lines = ['{"final": {"stop_source": "PANEL", "stop_reason": "BUTTON"}}']
        self.assertIsNone(link_loss_seconds(lines))

    def test_unknown_age_returns_none(self):
        lines = ['{"final": {"stop_source": "LINK_LOST", "stop_reason": "PANEL_HEARTBEAT_AGE:None"}}']
        self.assertIsNone(link_loss_seconds(lines))

    def test_no_json_line_returns_none(self):
        self.assertIsNone(link_loss_seconds(["Panel web: error en una petición"]))


if __name__ == "__main__":
    unittest.main()