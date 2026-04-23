---
name: smart-web-fetch
description: Use when fetching web content, extracting html content from URLs, converting HTML pages to Markdown. Triggers when needing to read, scrape, or process webpage content for documentation or context. Don't use for interacting with web forms or authentication flows.
---

# Smart Web Fetch

## Overview

Fetch web page content and convert to Markdown. Handles JavaScript-rendered pages via Playwright with automatic fallback to urllib. Includes intelligent caching based on HTTP Cache-Control headers.

## When to Use

**Use this skill when:**

- Fetching content from URLs for documentation or context
- Converting HTML pages to readable Markdown format
- Caching converted markdown for fast next fetch
- Reading web pages that require JavaScript rendering

**Do NOT use for:**

- Interacting with web forms or authentication flows
- Real-time web scraping at scale
- Downloading binary files (images, PDFs)

## Quick Reference

| Task          | Command                                                          |
| ------------- | ---------------------------------------------------------------- |
| Fetch URL     | `uv run python scripts/smart_web_fetch.py <url>`                 |
| Skip cache    | `uv run python scripts/smart_web_fetch.py --no-cache <url>`      |
| Force refresh | `uv run python scripts/smart_web_fetch.py --force-refresh <url>` |

## Installation

### Required Dependencies

```bash
uv add markdownify
```

### Optional (for JavaScript rendering)

```bash
uv add playwright
uv run playwright install chromium
```

**Note:** Without Playwright, the script uses urllib fallback. JavaScript-rendered content may not display correctly.

## Usage

### Basic Fetch

```bash
uv run python scripts/smart_web_fetch.py https://example.com
```

Output: Markdown content to stdout

### With Cache Control

```bash
# Ignore cached content
uv run python scripts/smart_web_fetch.py --no-cache https://example.com

# Force refetch and update cache
uv run python scripts/smart_web_fetch.py --force-refresh https://example.com
```

### Cache Location

Cache stored in: `~/.cache/smart_web_fetch/`

- Respects `Cache-Control: max-age`, `Expires`, and `ETag` headers
- Default TTL: 24 hours if no cache headers present

## Exit Codes

| Code | Meaning                                            |
| ---- | -------------------------------------------------- |
| 0    | Success                                            |
| 1    | Network error (invalid URL, timeout, HTTP 4xx/5xx) |
| 2    | Conversion error (HTML to Markdown failed)         |
| 3    | Cache error (missing markdownify dependency)       |

## Common Issues

### "markdownify is required"

Install missing dependency:

```bash
uv add markdownify
```

### "JavaScript-rendered content may not display correctly"

Playwright is not installed. For pages requiring JavaScript:

```bash
uv add playwright
uv run playwright install chromium
```

### Stale cached content

Force refresh:

```bash
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py --force-refresh <url>
```

### HTTP 403/404 errors

- Verify URL is accessible in browser
- Some sites block automated requests
- Try with `--no-cache` to ensure fresh fetch
