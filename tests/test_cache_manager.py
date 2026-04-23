import json
import time
from datetime import datetime, timezone

import pytest

from smart_web_fetch import CacheManager, CacheEntry


class TestCacheManager:
    def test_cache_hit(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        cache.set(
            "https://example.com",
            "cached content",
            {"etag": '"abc123"', "cache-control": "max-age=3600"},
        )

        entry = cache.get("https://example.com")

        assert entry is not None
        assert entry.content == "cached content"
        assert entry.etag == '"abc123"'

    def test_cache_miss(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        entry = cache.get("https://nonexistent.com")
        assert entry is None

    def test_ttl_expiration(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        cache.set(
            "https://example.com",
            "content",
            {"cache-control": "max-age=1"},
        )

        entry = cache.get("https://example.com")
        assert entry is not None
        assert cache.is_fresh(entry) is True

        time.sleep(1.1)

        entry = cache.get("https://example.com")
        assert entry is not None
        assert cache.is_fresh(entry) is False

    def test_no_cache_directive(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        entry = CacheEntry(
            url="https://example.com",
            content="content",
            timestamp=time.time(),
            cache_control={"no-cache": True},
        )
        assert cache.is_fresh(entry) is False

    def test_no_store_directive(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        entry = CacheEntry(
            url="https://example.com",
            content="content",
            timestamp=time.time(),
            cache_control={"no-store": True},
        )
        assert cache.is_fresh(entry) is False

    def test_etag_validation(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        cache.set(
            "https://example.com",
            "content",
            {"etag": '"abc123"'},
        )

        entry = cache.get("https://example.com")
        assert entry is not None
        assert entry.etag == '"abc123"'

    def test_invalid_json(self, temp_cache_dir):
        import hashlib

        cache_key = hashlib.sha256(b"https://example.com").hexdigest()
        cache_file = temp_cache_dir / f"{cache_key}.json"
        cache_file.write_text("invalid json {{{")

        cache = CacheManager(cache_dir=temp_cache_dir)
        entry = cache.get("https://example.com")
        assert entry is None

    def test_clear(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        cache.set("https://example.com", "content", {})
        cache.set("https://other.com", "other", {})

        cache.clear()

        assert cache.get("https://example.com") is None
        assert cache.get("https://other.com") is None

    def test_expires_header(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        future = datetime(2030, 1, 1, tzinfo=timezone.utc)
        entry = CacheEntry(
            url="https://example.com",
            content="content",
            timestamp=time.time(),
            expires=future,
        )
        assert cache.is_fresh(entry) is True

    def test_expires_past(self, temp_cache_dir):
        cache = CacheManager(cache_dir=temp_cache_dir)
        past = datetime(2020, 1, 1, tzinfo=timezone.utc)
        entry = CacheEntry(
            url="https://example.com",
            content="content",
            timestamp=time.time(),
            expires=past,
        )
        assert cache.is_fresh(entry) is False


class TestCacheEntry:
    def test_to_dict_and_from_dict(self):
        original = CacheEntry(
            url="https://example.com",
            content="test content",
            timestamp=12345.0,
            etag='"abc"',
            cache_control={"max-age": 3600},
            expires=datetime(2030, 1, 1, tzinfo=timezone.utc),
        )

        data = original.to_dict()
        restored = CacheEntry.from_dict(data)

        assert restored.url == original.url
        assert restored.content == original.content
        assert restored.timestamp == original.timestamp
        assert restored.etag == original.etag
        assert restored.cache_control == original.cache_control

    def test_from_dict_without_optional_fields(self):
        data = {
            "url": "https://example.com",
            "content": "content",
            "timestamp": 12345.0,
        }
        entry = CacheEntry.from_dict(data)

        assert entry.url == "https://example.com"
        assert entry.etag is None
        assert entry.cache_control == {}
        assert entry.expires is None
