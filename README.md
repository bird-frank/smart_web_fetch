# Smart Web Fetch

Fetch web page content and convert to Markdown. Compatible with OpenClaw. Handles JavaScript-rendered pages via Playwright with automatic fallback to urllib. Includes intelligent HTTP caching.

## Features

- **Web to Markdown**: Convert HTML pages to clean Markdown format
- **JavaScript Rendering**: Optional Playwright support for JavaScript-rendered pages
- **Smart Caching**: Intelligent HTTP caching based on Cache-Control headers
- **CLI Tool**: Command-line interface for quick fetching
- **Agent Skill**: Compatible with OpenClaw and other agent frameworks

## Installation

### As OpenClaw Skill

OpenClaw loads skills from multiple locations with the following precedence (highest to lowest):

`<workspace>/skills` → `<workspace>/.agents/skills` → `~/.agents/skills` → `~/.openclaw/skills` → bundled skills

#### Option 1: Install via ClawHub (Recommended)

If this skill is published on [ClawHub](https://clawhub.ai):

```bash
# Install into the current workspace
openclaw skills install smart-web-fetch

# Update to the latest version
openclaw skills update --all
```

#### Option 2: Manual Installation

Copy or symlink the `skills/smart-web-fetch` directory into your preferred OpenClaw skills location:

```bash
# Per-workspace (highest precedence)
cp -r skills/smart-web-fetch ./skills/

# Personal agent skills (applies across workspaces)
cp -r skills/smart-web-fetch ~/.agents/skills/smart-web-fetch

# Shared local skills (visible to all agents)
cp -r skills/smart-web-fetch ~/.openclaw/skills/smart-web-fetch

# Or symlink for development
ln -s $(pwd)/skills/smart-web-fetch ~/.agents/skills/smart-web-fetch
```

For more details, see the [OpenClaw Skills documentation](https://docs.openclaw.ai/tools/skills).

### As Generic Agent Skill

For any agent framework that supports skill directories:

```bash
# Copy skill files to your agent's skills directory
cp -r skills/smart-web-fetch /path/to/agent/skills/

# Or symlink for development
ln -s $(pwd)/skills/smart-web-fetch /path/to/agent/skills/smart-web-fetch
```

### Python Dependencies

This project uses [`uv`](https://docs.astral.sh/uv/) for dependency management.

#### Required Dependencies

```bash
uv sync
```

Or manually:

```bash
uv add markdownify
```

#### With Browser Support (Recommended)

For JavaScript-rendered pages:

```bash
# Install with browser extra
uv sync --extra browser

# Install Playwright browser binaries
uv run playwright install chromium
```

#### Development Dependencies

```bash
uv sync --extra dev
```

#### All Extras

```bash
uv sync --extra browser --extra dev
```

## Usage

### Command Line

```bash
# Basic fetch
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py <url>

# Skip cache
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py --no-cache <url>

# Force refresh
uv run python skills/smart-web-fetch/scripts/smart_web_fetch.py --force-refresh <url>
```

### As Python Module

```python
import sys
sys.path.insert(0, "skills/smart-web-fetch/scripts")
from smart_web_fetch import URLFetcher

fetcher = URLFetcher()
markdown, metadata = fetcher.fetch_sync("https://example.com")
print(markdown)
```

## Project Structure

```
smart_web_fetch/
├── skills/
│   └── smart-web-fetch/
│       ├── SKILL.md           # Skill definition for OpenClaw
│       └── scripts/
│           └── smart_web_fetch.py  # Main implementation
├── tests/                     # Test suite
├── pyproject.toml            # Project configuration
└── README.md                 # This file
```

## Dependencies

- **Python**: >= 3.12
- **Core**: `markdownify` (HTML to Markdown conversion)
- **Optional**: `playwright` (JavaScript rendering)
- **Dev**: `pytest`, `pytest-asyncio`

## Cache

Cache is stored in `~/.cache/smart_web_fetch/` and respects HTTP cache headers (`Cache-Control`, `Expires`, `ETag`). Default TTL is 24 hours if no cache headers are present.

## Exit Codes

| Code | Meaning                                            |
| ---- | -------------------------------------------------- |
| 0    | Success                                            |
| 1    | Network error (invalid URL, timeout, HTTP 4xx/5xx) |
| 2    | Conversion error (HTML to Markdown failed)         |
| 3    | Cache error                                        |

## Testing

```bash
uv run pytest
```

## License

MIT License. See [LICENSE](LICENSE) for details.
