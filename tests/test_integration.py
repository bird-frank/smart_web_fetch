import subprocess
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock


class TestCLI:
    def test_argument_parsing_basic(self):
        result = subprocess.run(
            [
                sys.executable,
                "skills/smart-web-fetch/scripts/smart_web_fetch.py",
                "--help",
            ],
            capture_output=True,
            text=True,
        )
        assert "URL to fetch" in result.stdout

    def test_exit_code_invalid_url(self):
        result = subprocess.run(
            [
                sys.executable,
                "skills/smart-web-fetch/scripts/smart_web_fetch.py",
                "not-a-url",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1

    def test_stderr_missing_dependency_message(self):
        import shutil

        if shutil.which("uv") is None:
            import pytest

            pytest.skip("uv not available")

    def test_help_flag(self):
        result = subprocess.run(
            [
                sys.executable,
                "skills/smart-web-fetch/scripts/smart_web_fetch.py",
                "--help",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "fetch" in result.stdout.lower()


class TestIntegration:
    def test_cache_persistence(self, temp_cache_dir):
        from smart_web_fetch import CacheManager

        cache1 = CacheManager(cache_dir=temp_cache_dir)
        cache1.set("https://example.com", "cached content", {})

        cache2 = CacheManager(cache_dir=temp_cache_dir)
        entry = cache2.get("https://example.com")

        assert entry is not None
        assert entry.content == "cached content"

    def test_end_to_end_fetch_and_convert(self, temp_cache_dir):
        from smart_web_fetch import (
            URLFetcher,
            HTMLConverter,
        )

        fetcher = URLFetcher()
        converter = HTMLConverter()

        with patch("urllib.request.urlopen") as mock_urlopen:
            mock_response = MagicMock()
            mock_response.read.return_value = b"<html><body><h1>Test</h1></body></html>"
            mock_response.headers = {}
            mock_urlopen.return_value.__enter__.return_value = mock_response

            html, _ = fetcher._fetch_urllib("https://example.com")
            markdown = converter.convert(html)

            assert "# Test" in markdown
