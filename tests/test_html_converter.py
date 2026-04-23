import pytest

from smart_web_fetch import HTMLConverter


class TestHTMLConverter:
    def test_simple_html(self, simple_html):
        converter = HTMLConverter()
        result = converter.convert(simple_html)

        assert "# Hello World" in result
        assert "This is a simple paragraph" in result
        assert "[Link](https://example.com)" in result

    def test_nested_lists(self, complex_html):
        converter = HTMLConverter()
        result = converter.convert(complex_html)

        assert "- Item 1" in result
        assert "Nested Item" in result
        assert "- Item 2" in result

    def test_code_blocks(self, complex_html):
        converter = HTMLConverter()
        result = converter.convert(complex_html)

        assert "def hello():" in result
        assert 'print("Hello, World!")' in result

    def test_tables(self, table_html):
        converter = HTMLConverter()
        result = converter.convert(table_html)

        assert "Alice" in result
        assert "100" in result
        assert "Bob" in result
        assert "200" in result

    def test_links(self, simple_html):
        converter = HTMLConverter()
        result = converter.convert(simple_html)

        assert "[Link](https://example.com)" in result

    def test_missing_markdownify(self):
        converter = HTMLConverter()
        converter._markdownify = None
        converter._get_markdownify = lambda: (_ for _ in ()).throw(
            ImportError("markdownify is required")
        )

        with pytest.raises(ImportError, match="markdownify"):
            converter.convert("<html></html>")
