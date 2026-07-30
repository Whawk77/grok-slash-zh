import unittest

from apply_translations import replace_literals


class ReplaceLiteralsTests(unittest.TestCase):
    def test_replaces_plain_literal(self) -> None:
        text, count = replace_literals('let x = "Hello world";', {"Hello world": "你好"})
        self.assertEqual(text, 'let x = "你好";')
        self.assertEqual(count, 1)

    def test_replaces_rust_continued_literal(self) -> None:
        source = 'let x = "Hello \\\n                  world";'
        text, count = replace_literals(source, {"Hello world": "你好世界"})
        self.assertEqual(text, 'let x = "你好世界";')
        self.assertEqual(count, 1)

    def test_matches_escaped_newline_from_logical_map_value(self) -> None:
        source = 'let x = "First\\nSecond";'
        text, count = replace_literals(source, {"First\nSecond": "第一行\n第二行"})
        self.assertEqual(text, 'let x = "第一行\\n第二行";')
        self.assertEqual(count, 1)

    def test_rejects_placeholder_changes(self) -> None:
        source = 'format!("Hello {name}")'
        text, count = replace_literals(source, {"Hello {name}": "你好"})
        self.assertEqual(text, source)
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
