import unittest

from markdown_alt_text_audit import audit


class AltTextTests(unittest.TestCase):
    def test_empty_inline_alt_reported(self):
        self.assertEqual(audit("![ ](image.png)"), [{"line": 1, "issue": "empty-alt", "alt": ""}])

    def test_missing_resource_not_matched(self):
        self.assertEqual(audit("![photo]"), [])

    def test_descriptive_inline_alt_passes(self):
        self.assertEqual(audit("![a red ball](ball.png)"), [])

    def test_reference_image_with_empty_alt(self):
        text = "![ ][logo]\n\n[logo]: logo.png"
        self.assertEqual(audit(text), [{"line": 1, "issue": "empty-alt", "alt": ""}])

    def test_reference_labels_case_insensitive(self):
        self.assertEqual(audit("![alt][LOGO]\n[logo]: logo.png"), [])

    def test_unresolved_reference_ignored(self):
        self.assertEqual(audit("![][missing]"), [])

    def test_images_in_fenced_code_ignored(self):
        self.assertEqual(audit("```md\n![](x.png)\n```\n![ok](y.png)"), [])

    def test_tilde_fence_ignored(self):
        self.assertEqual(audit("~~~\n![](x.png)\n~~~"), [])

    def test_fence_with_trailing_text_is_not_a_closing_fence(self):
        text = "```\n``` not a closer\n![](code.png)\n```  \n"
        self.assertEqual(audit(text), [])

    def test_indented_code_ignored(self):
        self.assertEqual(audit("    ![](x.png)"), [])

    def test_inline_code_ignored(self):
        self.assertEqual(audit("`![](example.png)` and ![](real.png)"), [{"line": 1, "issue": "empty-alt", "alt": ""}])

    def test_escaped_image_marker_is_text_but_even_backslashes_leave_image_active(self):
        self.assertEqual(audit(r"\![](literal.png)"), [])
        self.assertEqual(
            audit(r"\\![](real.png)"),
            [{"line": 1, "issue": "empty-alt", "alt": ""}],
        )

    def test_multiline_inline_code_ignored_but_real_image_reported(self):
        text = "`example\n![](inside.png)\ncode` ![](outside.png)"
        self.assertEqual(audit(text), [{"line": 3, "issue": "empty-alt", "alt": ""}])

    def test_line_numbers(self):
        self.assertEqual(audit("# title\n\n![](x.png)"), [{"line": 3, "issue": "empty-alt", "alt": ""}])

    def test_multiple_issues(self):
        self.assertEqual(len(audit("![](a)\n![](b)")), 2)

    def test_parentheses_in_destination(self):
        self.assertEqual(audit("![](image_(1).png)"), [{"line": 1, "issue": "empty-alt", "alt": ""}])

    def test_non_image_link_ignored(self):
        self.assertEqual(audit("[link](page.md)"), [])


if __name__ == "__main__":
    unittest.main()
