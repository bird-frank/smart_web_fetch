# Project Summary

An agent skill for downloading web page content and converting to Markdown. Compatible with OpenClaw. Uses Playwright for JavaScript-rendered pages with automatic urllib fallback. Includes intelligent HTTP caching.

# Build/Lint/Test Commands

## Package Management

This project uses `uv` as the package manager.

```bash
# Install dependencies
uv sync

# Install with dev dependencies
uv sync --extra dev

# Install with browser (Playwright) support
uv sync --extra browser

# Add a new dependency
uv add <package>

# Add dev dependency
uv add --dev <package>
```

## Testing

```bash
# Run all tests
uv run pytest

# Run all tests with verbose output
uv run pytest -v

# Run a single test file
uv run pytest tests/test_url_fetcher.py

# Run a single test class
uv run pytest tests/test_url_fetcher.py::TestURLFetcher

# Run a single test method
uv run pytest tests/test_url_fetcher.py::TestURLFetcher::test_validate_url_valid

# Run tests matching a pattern
uv run pytest -k "validate"

# Run with coverage
uv run pytest --cov=smart_web_fetch
```

## Running the CLI

```bash
# Basic fetch
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py <url>

# Skip cache
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py --no-cache <url>

# Force refresh
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py --force-refresh <url>
```

## Playwright Setup (Optional)

For JavaScript-rendered pages:

```bash
uv add playwright
uv run playwright install chromium
```

# Code Style Guidelines

## Python Version

- Minimum: Python 3.12
- Uses modern type hint syntax (`str | None` instead of `Optional[str]`)

## Imports

```python
# Order: standard library → third-party → local
# Separate groups with blank lines

from __future__ import annotations  # Always first for type hints

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

from markdownify import markdownify  # Third-party
```

## Type Hints

- Always use `from __future__ import annotations` at the top of files
- Use union syntax: `str | None` (not `Optional[str]`)
- Use `list[str]` not `List[str]` (no need for typing imports)
- Use `Any` sparingly, prefer specific types when possible
- Use `dataclass` for structured data

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass
class CacheEntry:
    url: str
    content: str
    timestamp: float
    etag: str | None = None
    cache_control: dict[str, Any] = field(default_factory=dict)
```

## Naming Conventions

- **Classes**: PascalCase (`URLFetcher`, `CacheManager`, `HTMLConverter`)
- **Functions/Methods**: snake_case (`fetch_sync`, `_validate_url`, `is_fresh`)
- **Private methods**: Prefix with underscore (`_fetch_urllib`, `_check_playwright`)
- **Constants**: UPPER_SNAKE_CASE (`DEFAULT_TIMEOUT`, `EXIT_SUCCESS`)
- **Exceptions**: PascalCase with `Error` suffix (`FetchError`, `HTTPError`)

## Module Organization

Separate logical sections with comment headers:

```python
# =============================================================================
# Fetcher Module
# =============================================================================

# =============================================================================
# Cache Module
# =============================================================================
```

## Error Handling

### Exception Hierarchy

Create domain-specific exceptions inheriting from a base:

```python
class FetchError(Exception):
    """Base exception for fetch operations."""
    pass


class HTTPError(FetchError):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"HTTP {status_code}: {message}")
```

### CLI Exit Codes

Use meaningful exit codes:

```python
EXIT_SUCCESS = 0
EXIT_NETWORK_ERROR = 1
EXIT_CONVERSION_ERROR = 2
EXIT_CACHE_ERROR = 3
```

### Error Messages

- User-facing: Clear, actionable messages
- Include relevant context (URL, status code, etc.)
- Use `Warning:` prefix for non-fatal issues

## Docstrings

- Module-level docstrings describing purpose
- Class docstrings for public classes
- Method docstrings only for complex logic

```python
"""
Smart Web Fetch - Fetch web content and convert to Markdown.
"""

class CacheManager:
    """Manages HTTP cache storage and retrieval."""
    
    def is_fresh(self, entry: CacheEntry) -> bool:
        """Check if cache entry is still valid based on HTTP headers."""
```

## Testing Patterns

### Test Organization

```python
class TestURLFetcher:
    def test_validate_url_valid(self):
        """Test description as method name or docstring."""
        ...

    def test_validate_url_invalid_no_scheme(self):
        ...
```

### Fixtures

Define shared fixtures in `conftest.py`:

```python
# conftest.py
@pytest.fixture
def temp_cache_dir(tmp_path: Path) -> Path:
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    return cache_dir
```

### Mocking

Use `unittest.mock.patch` and `MagicMock`:

```python
from unittest.mock import patch, MagicMock

def test_fetch_urllib_success(self):
    fetcher = URLFetcher()
    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>content</html>"
        mock_response.headers = {}
        mock_urlopen.return_value.__enter__.return_value = mock_response
        ...
```

## Async Patterns

- Use `asyncio.run()` for sync wrappers of async functions
- Use `pytest-asyncio` with `asyncio_mode = "auto"` in pytest config

```python
async def fetch(self, url: str) -> tuple[str, dict[str, str]]:
    ...

def fetch_sync(self, url: str) -> tuple[str, dict[str, str]]:
    return asyncio.run(self.fetch(url))
```

## File Structure

```
smart_web_fetch/
├── skills/
│   └── smart-web-fetch/
│       ├── SKILL.md           # Skill definition for OpenClaw
│       └── scripts/
│           └── smart_web_fetch.py  # Main implementation
├── tests/
│   ├── conftest.py            # Shared fixtures
│   ├── fixtures/              # Test data files
│   ├── test_url_fetcher.py
│   ├── test_cache_manager.py
│   ├── test_html_converter.py
│   └── test_integration.py
├── pyproject.toml
├── uv.lock
└── AGENTS.md
```

# Reference

- [Agent Skill Specification](https://agentskills.io/specification)
- [OpenClaw skills](https://docs.openclaw.ai/tools/skills)