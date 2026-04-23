from unittest.mock import patch, MagicMock

import pytest

from smart_web_fetch import (
    URLFetcher,
    FetchError,
    HTTPError,
)


class TestURLFetcher:
    def test_validate_url_valid(self):
        fetcher = URLFetcher()
        fetcher._validate_url("https://example.com")

    def test_validate_url_invalid_no_scheme(self):
        fetcher = URLFetcher()
        with pytest.raises(ValueError, match="Invalid URL"):
            fetcher._validate_url("example.com")

    def test_validate_url_invalid_no_netloc(self):
        fetcher = URLFetcher()
        with pytest.raises(ValueError, match="Invalid URL"):
            fetcher._validate_url("https://")

    def test_validate_url_unsupported_scheme(self):
        fetcher = URLFetcher()
        with pytest.raises(ValueError, match="Unsupported scheme"):
            fetcher._validate_url("ftp://example.com")

    def test_fetch_urllib_success(self):
        fetcher = URLFetcher()
        with patch.object(fetcher, "_fetch_urllib") as mock_fetch:
            mock_fetch.return_value = ("<html><body>Test</body></html>", {})
            with patch.object(fetcher, "_check_playwright", return_value=False):
                result = fetcher._fetch_urllib("https://example.com")
                assert "Test" in result[0]

    def test_fetch_urllib_http_error(self):
        fetcher = URLFetcher()
        with patch("urllib.request.urlopen") as mock_urlopen:
            import urllib.error

            mock_urlopen.side_effect = urllib.error.HTTPError(
                "https://example.com", 404, "Not Found", {}, None
            )
            with pytest.raises(HTTPError, match="404"):
                fetcher._fetch_urllib("https://example.com")

    def test_fetch_urllib_url_error(self):
        fetcher = URLFetcher()
        with patch("urllib.request.urlopen") as mock_urlopen:
            import urllib.error

            mock_urlopen.side_effect = urllib.error.URLError("Connection refused")
            with pytest.raises(FetchError, match="Network error"):
                fetcher._fetch_urllib("https://example.com")

    def test_fetch_sync_without_playwright(self):
        fetcher = URLFetcher()
        with patch.object(fetcher, "_check_playwright", return_value=False):
            with patch.object(fetcher, "_fetch_urllib") as mock_fetch:
                mock_fetch.return_value = ("<html>content</html>", {})
                html, headers = fetcher.fetch_sync("https://example.com")
                assert html == "<html>content</html>"

    def test_fetch_sync_with_playwright_fallback(self, capsys):
        fetcher = URLFetcher()
        with patch.object(fetcher, "_check_playwright", return_value=True):
            with patch.object(fetcher, "_fetch_playwright") as mock_pw:
                mock_pw.side_effect = Exception("Playwright failed")
                with patch.object(fetcher, "_fetch_urllib") as mock_urllib:
                    mock_urllib.return_value = ("<html>fallback</html>", {})
                    html, _ = fetcher.fetch_sync("https://example.com")
                    assert html == "<html>fallback</html>"

        captured = capsys.readouterr()
        assert "Warning" in captured.out
        assert "fallback" in captured.out.lower()

    def test_user_agent_default(self):
        fetcher = URLFetcher()
        assert "Mozilla" in fetcher.user_agent

    def test_user_agent_custom(self):
        fetcher = URLFetcher(user_agent="CustomAgent/1.0")
        assert fetcher.user_agent == "CustomAgent/1.0"

    def test_timeout_default(self):
        fetcher = URLFetcher()
        assert fetcher.timeout == 30

    def test_timeout_custom(self):
        fetcher = URLFetcher(timeout=60)
        assert fetcher.timeout == 60

    def test_idle_timeout_default(self):
        fetcher = URLFetcher()
        assert fetcher.idle_timeout == 5

    def test_idle_timeout_custom(self):
        fetcher = URLFetcher(idle_timeout=10)
        assert fetcher.idle_timeout == 10

    def test_both_timeouts_custom(self):
        fetcher = URLFetcher(timeout=60, idle_timeout=15)
        assert fetcher.timeout == 60
        assert fetcher.idle_timeout == 15
