#!/usr/bin/env python3
"""
Smart Web Fetch - Fetch web content and convert to Markdown.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import time
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import ClassVar

__version__ = "0.1.0"

# =============================================================================
# Fetcher Module
# =============================================================================

DEFAULT_TIMEOUT = 30
DEFAULT_IDLE_TIMEOUT = 5
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


# Install custom redirect handler to limit redirects
class _LimitedRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections: ClassVar[int] = 10
    max_repeats: ClassVar[int] = 5


urllib.request.install_opener(urllib.request.build_opener(_LimitedRedirectHandler))


class FetchError(Exception):
    pass


class HTTPError(FetchError):
    def __init__(self, status_code: int, message: str):
        self.status_code: int = status_code
        super().__init__(f"HTTP {status_code}: {message}")


class URLFetcher:
    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        idle_timeout: int = DEFAULT_IDLE_TIMEOUT,
        user_agent: str | None = None,
        max_retries: int = 3,
    ):
        self.timeout: int = timeout
        self.idle_timeout: int = idle_timeout
        self.user_agent: str = user_agent or DEFAULT_USER_AGENT
        self.max_retries: int = max_retries
        self._playwright: object | None = None
        self._has_playwright: bool | None = None

    def _check_playwright(self) -> bool:
        if self._has_playwright is None:
            try:
                import playwright

                self._has_playwright = True
            except ImportError:
                self._has_playwright = False
        return self._has_playwright

    async def _fetch_playwright(self, url: str) -> tuple[str, dict[str, str]]:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            # Create isolated browser context to prevent cookie/session leakage
            context = await browser.new_context()
            page = await context.new_page()
            try:
                # timeout: 总的载入时间超时
                # idle_timeout: 网络空闲超时（没有网络活动的时间）
                response = await page.goto(url, timeout=self.timeout * 1000)
                if response is None:
                    raise FetchError(f"No response from {url}")
                if response.status >= 400:
                    raise HTTPError(response.status, response.status_text)
                await page.wait_for_load_state(
                    "networkidle", timeout=self.idle_timeout * 1000
                )
                html = await page.content()
                headers = {k: v for k, v in response.headers.items()}
                return html, headers
            finally:
                await context.close()
                await browser.close()

    def _fetch_urllib(
        self, url: str, etag: str | None = None
    ) -> tuple[str, dict[str, str]]:
        """Fetch URL using urllib with redirect limit, retry logic, and optional ETag support."""
        headers = {"User-Agent": self.user_agent}
        if etag:
            headers["If-None-Match"] = etag

        request = urllib.request.Request(url, headers=headers)

        # Retry with exponential backoff
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    html = response.read().decode("utf-8", errors="replace")
                    response_headers = {k: v for k, v in response.headers.items()}
                    return html, response_headers
            except urllib.error.HTTPError as e:
                # Don't retry client errors (4xx) except for 429 (Too Many Requests)
                if 400 <= e.code < 500 and e.code != 429:
                    raise HTTPError(e.code, str(e.reason))
                last_error = HTTPError(e.code, str(e.reason))
            except urllib.error.URLError as e:
                last_error = FetchError(f"Network error: {e.reason}")

            # Exponential backoff: wait 2^attempt seconds (max 30 seconds)
            if attempt < self.max_retries - 1:
                wait_time = min(2**attempt, 30)
                time.sleep(wait_time)

        # All retries exhausted
        if isinstance(last_error, HTTPError):
            raise last_error
        raise last_error or FetchError("Max retries exceeded")

    async def fetch(
        self, url: str, etag: str | None = None
    ) -> tuple[str, dict[str, str]]:
        """Fetch URL with optional ETag for conditional requests."""
        self._validate_url(url)

        if self._check_playwright():
            try:
                return await self._fetch_playwright(url)
            except Exception as e:
                print(f"Warning: Playwright fetch failed, falling back to urllib: {e}")

        print(
            "Warning: Using urllib fallback. JavaScript-rendered content may not display correctly."
        )
        return self._fetch_urllib(url, etag=etag)

    def _validate_url(self, url: str) -> None:
        from urllib.parse import urlparse

        result = urlparse(url)
        if not result.scheme or not result.netloc:
            raise ValueError(f"Invalid URL: {url}")
        if result.scheme not in ("http", "https"):
            raise ValueError(f"Unsupported scheme: {result.scheme}")

    def fetch_sync(
        self, url: str, etag: str | None = None
    ) -> tuple[str, dict[str, str]]:
        """Fetch URL synchronously with optional ETag for conditional requests."""
        self._validate_url(url)

        if self._check_playwright():
            try:
                return asyncio.run(self._fetch_playwright(url))
            except Exception as e:
                print(f"Warning: Playwright fetch failed, falling back to urllib: {e}")

        print(
            "Warning: Using urllib fallback. JavaScript-rendered content may not display correctly."
        )
        return self._fetch_urllib(url, etag=etag)


# =============================================================================
# Cache Module
# =============================================================================

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "smart_web_fetch"
DEFAULT_TTL_SECONDS = 86400  # 24 hours


@dataclass
class CacheEntry:
    url: str
    content: str
    timestamp: float
    etag: str | None = None
    cache_control: dict[str, str | int | bool] = field(default_factory=dict)
    expires: datetime | None = None

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "url": self.url,
            "content": self.content,
            "timestamp": self.timestamp,
            "etag": self.etag,
            "cache_control": self.cache_control,
        }
        if self.expires:
            data["expires"] = self.expires.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> CacheEntry:
        from typing import cast

        expires = None
        if "expires" in data:
            try:
                expires_str = cast(str, data["expires"])
                expires = datetime.fromisoformat(expires_str)
            except (ValueError, TypeError):
                pass
        return cls(
            url=cast(str, data["url"]),
            content=cast(str, data["content"]),
            timestamp=cast(float, data["timestamp"]),
            etag=cast(str | None, data.get("etag")),
            cache_control=cast(
                dict[str, str | int | bool], data.get("cache_control", {})
            ),
            expires=expires,
        )


class CacheManager:
    def __init__(self, cache_dir: Path | None = None):
        self.cache_dir: Path = cache_dir or DEFAULT_CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _url_to_cache_key(self, url: str) -> str:
        # Normalize URL but preserve scheme to avoid http/https collisions
        from urllib.parse import urlparse, urlunparse

        parsed = urlparse(url)
        # Normalize: lowercase scheme and netloc, remove trailing slash from path
        normalized = urlunparse(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path.rstrip("/") or "/",
                parsed.params,
                parsed.query,
                parsed.fragment,
            )
        )
        return hashlib.sha256(normalized.encode()).hexdigest()

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / f"{self._url_to_cache_key(url)}.json"

    def get(self, url: str) -> CacheEntry | None:
        cache_file = self._cache_path(url)
        if not cache_file.exists():
            return None
        try:
            data = json.loads(cache_file.read_text())
            return CacheEntry.from_dict(data)
        except (json.JSONDecodeError, KeyError, TypeError):
            return None

    def set(self, url: str, content: str, headers: dict[str, str]) -> None:
        cache_control = self._parse_cache_control(headers.get("cache-control", ""))
        expires = self._parse_expires(headers.get("expires"))
        etag = headers.get("etag")

        entry = CacheEntry(
            url=url,
            content=content,
            timestamp=time.time(),
            etag=etag,
            cache_control=cache_control,
            expires=expires,
        )

        cache_file = self._cache_path(url)
        cache_file.write_text(json.dumps(entry.to_dict(), indent=2))

    def is_fresh(self, entry: CacheEntry) -> bool:
        if entry.cache_control.get("no-cache"):
            return False
        if entry.cache_control.get("no-store"):
            return False

        max_age = entry.cache_control.get("max-age")
        if max_age is not None and isinstance(max_age, int):
            age = time.time() - entry.timestamp
            return age < max_age

        if entry.expires:
            now = datetime.now(timezone.utc)
            if entry.expires.tzinfo is None:
                entry.expires = entry.expires.replace(tzinfo=timezone.utc)
            return now < entry.expires

        age = time.time() - entry.timestamp
        return age < DEFAULT_TTL_SECONDS

    def clear(self) -> None:
        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink()

    def _parse_cache_control(self, header: str) -> dict[str, str | int | bool]:
        result: dict[str, str | int | bool] = {}
        if not header:
            return result

        for part in header.split(","):
            part = part.strip()
            if "=" in part:
                key, value = part.split("=", 1)
                key = key.strip().lower()
                if key == "max-age":
                    try:
                        result[key] = int(value.strip())
                    except ValueError:
                        pass
                else:
                    result[key] = value.strip()
            else:
                result[part.lower()] = True

        return result

    def _parse_expires(self, header: str | None) -> datetime | None:
        if not header:
            return None
        try:
            return datetime.strptime(header, "%a, %d %b %Y %H:%M:%S %Z").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            return None


# =============================================================================
# Converter Module
# =============================================================================


class HTMLConverter:
    def __init__(self, strip_selectors: list[str] | None = None):
        self.strip_selectors: list[str] = strip_selectors or []
        self._markdownify: object | None = None

    def _get_markdownify(self) -> object:
        if self._markdownify is None:
            try:
                import markdownify

                self._markdownify = markdownify
            except ImportError:
                raise ImportError(
                    "markdownify is required. Install with: uv add markdownify"
                )
        return self._markdownify

    def _strip_elements(self, html: str) -> str:
        """Remove elements matching strip_selectors from HTML."""
        if not self.strip_selectors:
            return html

        try:
            from bs4 import BeautifulSoup
        except ImportError:
            raise ImportError(
                "beautifulsoup4 is required for strip_selectors. "
                "Install with: uv add beautifulsoup4"
            )

        soup = BeautifulSoup(html, "html.parser")
        for selector in self.strip_selectors:
            for element in soup.select(selector):
                element.decompose()
        return str(soup)

    def convert(self, html: str) -> str:
        from typing import cast

        # Strip unwanted elements before conversion
        html = self._strip_elements(html)
        md = self._get_markdownify()
        # Cast to object with markdownify method
        markdownify_module = cast(object, md)
        result = markdownify_module.markdownify(html, heading_style="ATX", bullets="-")  # type: ignore[attr-defined]
        return result.strip()


# =============================================================================
# CLI Module
# =============================================================================

EXIT_SUCCESS = 0
EXIT_NETWORK_ERROR = 1
EXIT_CONVERSION_ERROR = 2
EXIT_CACHE_ERROR = 3
EXIT_MISSING_DEPENDENCY = 4


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fetch_url.py",
        description="Fetch web content and convert to Markdown",
    )
    parser.add_argument("url", help="URL to fetch")
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Skip cache lookup",
    )
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="Force refetch and update cache",
    )
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    cache = CacheManager()
    fetcher = URLFetcher()

    # Try to get cached entry for conditional requests
    cached_entry = None
    if not args.no_cache and not args.force_refresh:
        cached_entry = cache.get(args.url)
        if cached_entry and cache.is_fresh(cached_entry):
            print(cached_entry.content)
            return EXIT_SUCCESS

    # Use ETag from cached entry for conditional request
    etag = cached_entry.etag if cached_entry else None

    try:
        html, headers = fetcher.fetch_sync(args.url, etag=etag)
    except HTTPError as e:
        if e.status_code == 304 and cached_entry:
            # Not Modified - use cached content
            print(cached_entry.content)
            return EXIT_SUCCESS
        print(f"Error: {e}")
        return EXIT_NETWORK_ERROR
    except ValueError as e:
        print(f"Error: {e}")
        return EXIT_NETWORK_ERROR
    except FetchError as e:
        print(f"Error: {e}")
        return EXIT_NETWORK_ERROR
    except Exception as e:
        print(f"Error: {e}")
        return EXIT_NETWORK_ERROR

    try:
        converter = HTMLConverter()
        markdown = converter.convert(html)
    except ImportError as e:
        print(f"Error: {e}")
        return EXIT_MISSING_DEPENDENCY
    except Exception as e:
        print(f"Error converting HTML: {e}")
        return EXIT_CONVERSION_ERROR

    try:
        cache.set(args.url, markdown, headers)
    except Exception as e:
        print(f"Warning: Failed to cache result: {e}")

    print(markdown)
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
