import unittest

from dual_subtitles import build_ass, parse_srt


class SubtitleParsingTests(unittest.TestCase):
    def test_parse_srt_with_comma_timestamps_and_multiline_text(self):
        cues = parse_srt(
            "1\n00:00:01,250 --> 00:00:03,500\nHello &amp; welcome\nSecond line\n"
        )
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0].start, 1250)
        self.assertEqual(cues[0].end, 3500)
        self.assertEqual(cues[0].text, "Hello & welcome\\NSecond line")

    def test_parse_srt_with_period_timestamps_and_settings(self):
        cues = parse_srt("00:00:04.000 --> 00:00:05.250 align:start\n字幕\n")
        self.assertEqual([(cue.start, cue.end) for cue in cues], [(4000, 5250)])

    def test_build_ass_stacks_secondary_above_primary(self):
        result = build_ass(
            "1\n00:00:01,000 --> 00:00:02,000\nEnglish\n",
            "1\n00:00:01,000 --> 00:00:02,000\n日本語\n",
        )
        self.assertIn("Style: Primary,", result)
        self.assertIn("Style: Secondary,", result)
        self.assertIn(",Primary,,0,0,0,,English", result)
        self.assertIn(",Secondary,,0,0,0,,日本語", result)

    def test_empty_tracks_are_rejected(self):
        with self.assertRaises(ValueError):
            build_ass("", "")


if __name__ == "__main__":
    unittest.main()
