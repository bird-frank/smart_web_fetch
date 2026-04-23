# Design: Smart Web Fetch Agent Skill

**Date:** 2025-03-07  
**Status:** Approved  
**Use Cases:** Fetching documentation for context, Archiving web content

## 1. Architecture Overview

The skill consists of two components working together:

### 1.1 Python Script (`fetch_url.py`)
A standalone CLI tool that handles the heavy lifting:
- Fetches URLs via Playwright (with JS rendering) or falls back to `urllib`
- Converts HTML to Markdown using `markdownify`
- Caches results in `~/.cache/smart_web_fetch/` with Cache-Control respect
- Outputs Markdown to stdout with helpful error messages

### 1.2 Agent Skill (`SKILL.md`)
- Provides install instructions for Playwright and dependencies
- Wraps the Python script with `uv run` for zero-config usage
- Handles missing dependency warnings gracefully

### Key Design Decisions
- **Modular approach**: Python script can run standalone or via skill
- **Graceful degradation**: Falls back to standard library but warns about JS-dependent sites
- **Cache-first**: Respects HTTP Cache-Control headers to avoid unnecessary fetches
- **Stdout-focused**: Outputs to stdout so agents can capture and process the content
- **uv-native**: Recommends `uv add` commands for missing dependencies

## 2. Core Components

### 2.1 URLFetcher
Handles HTTP requests with dual strategy:
- **Primary**: Playwright with headless browser (waits for network idle, handles JS frameworks)
- **Fallback**: `urllib.request` with headers mimicking a real browser
- **Returns**: `(html_content, response_headers)` tuple
- **Warnings**: Emits stderr messages when falling back

### 2.2 CacheManager
File-based caching in `~/.cache/smart_web_fetch/`:
- **Cache key**: SHA256 hash of normalized URL
- **Storage**: JSON files with metadata (timestamp, etag, cache-control headers)
- **Logic**: Respects `Cache-Control: max-age`, `Expires`, and `ETag` for conditional requests
- **Cleanup**: Optional TTL-based cache invalidation

### 2.3 HTMLConverter
Markdown conversion:
- Uses `markdownify` library for clean HTML→Markdown
- Handles common edge cases: tables, code blocks, links
- Strips navigation/ads via CSS selectors (optional enhancement)

### 2.4 CLI
Command-line interface:
- **Args**: `url` (required), `--no-cache`, `--force-refresh`
- **Output**: Markdown content to stdout
- **Errors**: Clear messages to stderr with exit codes:
  - `0` = success
  - `1` = network error
  - `2` = conversion error
  - `3` = cache error
- **Missing deps**: Prints `uv add <package>` command if `markdownify` unavailable

## 3. Data Flow & Error Handling

### 3.1 Success Flow
1. Parse URL argument and validate format
2. Check cache - if valid and fresh, return cached Markdown
3. If cache miss/stale:
   - Attempt Playwright fetch (if available)
   - On ImportError, fall back to `urllib` + emit warning to stderr
4. Extract HTML content
5. Convert to Markdown via `markdownify`
6. Store in cache with response headers
7. Output Markdown to stdout

### 3.2 Error Handling

| Scenario | Behavior | Exit Code |
|----------|----------|-----------|
| Invalid URL | Error message + usage hint | 1 |
| Network timeout | Retry once, then fail with URL | 1 |
| 404/403 HTTP | Error with status code | 1 |
| Playwright unavailable | Warning to stderr, use fallback | 0 (if fallback succeeds) |
| `markdownify` missing | Print `uv add markdownify` command | 3 |
| Conversion fails | Error with partial content option | 2 |

### 3.3 Agent Skill Integration
- Skill checks for `uv` availability first
- Provides copy-paste install commands:
  ```bash
  uv add playwright markdownify
  uv run playwright install chromium
  ```
- Invokes script: `uv run python fetch_url.py <url>`

## 4. Testing Strategy

### 4.1 Unit Tests (pytest)
- `test_cache_manager.py`: Cache hit/miss, TTL expiration, invalid JSON handling
- `test_html_converter.py`: Various HTML structures → Markdown conversion
- `test_url_fetcher.py`: Mock Playwright/fallback responses, timeout handling

### 4.2 Integration Tests
- Test against real URLs with known content (static sites first)
- Verify cache persistence across process restarts
- Test fallback behavior by temporarily removing Playwright

### 4.3 CLI Tests
- Test argument parsing with various URL formats
- Verify exit codes match error conditions
- Check stderr messages include `uv add` commands

### 4.4 Test Data
- Keep HTML fixtures in `tests/fixtures/`
- Include edge cases: tables, nested lists, code blocks, iframes

### 4.5 CI Considerations
- Install Playwright browsers in CI: `playwright install chromium`
- Cache Playwright browsers between runs
- Run with and without Playwright to test fallback

## 5. Directory Structure

```
.
├── smart_web_fetch/           # Skill directory (name matches SKILL.md frontmatter)
│   ├── SKILL.md               # Agent skill definition (required)
│   └── scripts/
│       └── fetch_url.py       # Main CLI script
├── tests/
│   ├── test_cache_manager.py
│   ├── test_html_converter.py
│   ├── test_url_fetcher.py
│   └── fixtures/
│       ├── simple.html
│       ├── complex.html
│       └── table.html
├── pyproject.toml             # uv project configuration
└── design/
    └── 2025-03-07-smart-web-fetch-design.md
```

## 6. Dependencies

### Required
- `markdownify` - HTML to Markdown conversion

### Optional
- `playwright` - JavaScript-enabled browser automation

### Development
- `pytest` - Testing framework
- `pytest-asyncio` - For async Playwright tests

## 7. Future Enhancements (Out of Scope)

- CSS selector filtering (strip nav/ads)
- Rate limiting for bulk operations
- Authentication support (cookies, headers)
- Output formats beyond Markdown (JSON, plain text)
- Concurrent fetching for multiple URLs
