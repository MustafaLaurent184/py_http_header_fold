import unittest

from py_http_header_fold import FoldedHeader, HeaderFoldError, fold_headers


class FoldHeadersTests(unittest.TestCase):
    def test_single_line_header(self):
        got = fold_headers(["Content-Type: text/plain"])
        self.assertEqual(got, [FoldedHeader("Content-Type", "text/plain")])

    def test_obs_fold_joined_with_single_space(self):
        got = fold_headers([
            "X-Long: first part",
            "\tsecond part",
            "   third part",
        ])
        self.assertEqual(got, [FoldedHeader("X-Long", "first part second part third part")])

    def test_multiple_headers(self):
        got = fold_headers([
            "A: 1",
            "B: 2",
            "C: 3",
        ])
        self.assertEqual(got, [
            FoldedHeader("A", "1"),
            FoldedHeader("B", "2"),
            FoldedHeader("C", "3"),
        ])

    def test_repeated_field_names_are_kept_separate(self):
        got = fold_headers([
            "Set-Cookie: a=1",
            "Set-Cookie: b=2",
        ])
        self.assertEqual(got, [
            FoldedHeader("Set-Cookie", "a=1"),
            FoldedHeader("Set-Cookie", "b=2"),
        ])

    def test_value_is_stripped(self):
        got = fold_headers(["X-Space:    padded   "])
        self.assertEqual(got, [FoldedHeader("X-Space", "padded")])

    def test_blank_line_terminates_header_block(self):
        got = fold_headers([
            "A: 1",
            "",
            "B: 2",
        ])
        self.assertEqual(got, [FoldedHeader("A", "1")])

    def test_continuation_without_preceding_header_raises(self):
        with self.assertRaises(HeaderFoldError):
            fold_headers(["  orphan"])

    def test_missing_colon_raises(self):
        with self.assertRaises(HeaderFoldError):
            fold_headers(["NotAHeader"])

    def test_empty_name_raises(self):
        with self.assertRaises(HeaderFoldError):
            fold_headers([": value"])

    def test_colon_inside_value_is_preserved(self):
        got = fold_headers(["X-Time: 12:34:56"])
        self.assertEqual(got, [FoldedHeader("X-Time", "12:34:56")])

    def test_crlf_is_stripped(self):
        got = fold_headers(["A: 1\r\n", "B: 2\r\n"])
        self.assertEqual(got, [FoldedHeader("A", "1"), FoldedHeader("B", "2")])

    def test_empty_input(self):
        self.assertEqual(fold_headers([]), [])

    def test_as_tuple(self):
        h = FoldedHeader("Name", "value")
        self.assertEqual(h.as_tuple(), ("Name", "value"))

    def test_continuation_with_internal_whitespace_collapsed(self):
        got = fold_headers([
            "X: a",
            "   \t b   c",
        ])
        self.assertEqual(got, [FoldedHeader("X", "a b   c")])


if __name__ == "__main__":
    unittest.main()
