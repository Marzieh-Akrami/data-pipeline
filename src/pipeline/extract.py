"""Extraction: fetch raw records from a URL or a local file."""
from __future__ import annotations

import csv
import io
import urllib.error
import urllib.request
from pathlib import Path

from .config import SourceConfig


class ExtractError(Exception):
    pass


def fetch_raw(source: SourceConfig) -> str:
    """Return the raw CSV text for the configured source."""
    if source.is_remote:
        return _fetch_http(source.url)
    return _fetch_file(source.local_file)


def _fetch_http(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "data-pipeline/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.URLError as e:
        raise ExtractError(f"failed to fetch {url}: {e}") from e


def _fetch_file(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise ExtractError(f"source file not found: {path}")
    return p.read_text(encoding="utf-8")


def parse_csv(text: str) -> list[dict]:
    """Parse CSV text into a list of row dicts (all values as strings)."""
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)
