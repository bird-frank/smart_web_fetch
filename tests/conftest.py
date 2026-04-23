from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def simple_html() -> str:
    return (FIXTURES_DIR / "simple.html").read_text()


@pytest.fixture
def complex_html() -> str:
    return (FIXTURES_DIR / "complex.html").read_text()


@pytest.fixture
def table_html() -> str:
    return (FIXTURES_DIR / "table.html").read_text()


@pytest.fixture
def temp_cache_dir(tmp_path: Path) -> Path:
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    return cache_dir
