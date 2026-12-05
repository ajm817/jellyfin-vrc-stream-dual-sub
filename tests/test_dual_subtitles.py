import unittest

from dual_subtitles import build_ass, parse_srt


class DualSubtitleTests(unittest.TestCase):
    def test_multiline_and_entities(self):
        cues = parse_srt("1\n00:00:01,250 --> 00:00:03,500\nA &amp; B\nSecond\n")
        self.assertEqual(cues[0].start, 1250)
        self.assertEqual(cues[0].text, "A & B\\NSecond")

    def test_period_timestamp_and_japanese(self):
        cues = parse_srt("00:00:04.000 --> 00:00:05.250 align:start\n字幕\n")
        self.assertEqual(cues[0].end, 5250)
        self.assertEqual(cues[0].text, "字幕")

    def test_combines_both_tracks(self):
        result = build_ass("00:00:01,000 --> 00:00:02,000\nEnglish\n",
                           "00:00:01,000 --> 00:00:02,000\n日本語\n")
        self.assertIn(",Primary,,0,0,0,,English", result)
        self.assertIn(",Secondary,,0,0,0,,日本語", result)

    def test_numeric_sorting(self):
        result = build_ass("10:00:00,000 --> 10:00:01,000\nLater\n\n"
                           "02:00:00,000 --> 02:00:01,000\nEarlier\n",
                           "00:00:00,000 --> 00:00:01,000\nTop\n")
        lines = [x for x in result.splitlines() if x.startswith("Dialogue:")]
        self.assertIn("Top", lines[0])
        self.assertIn("Earlier", lines[1])
        self.assertIn("Later", lines[2])

    def test_requires_both_tracks(self):
        with self.assertRaises(ValueError):
            build_ass("00:00:00,000 --> 00:00:01,000\nOnly one\n", "")


if __name__ == "__main__":
    unittest.main()
