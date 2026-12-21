"""Sources for SMARD time series.

SMARD publishes JSON in weekly chunks: an index lists chunk start timestamps (ms, UTC), each chunk
holds `series: [[ts_ms, value|null], ...]`. Values are null until the data is published.
`SampleSource` reads files in the same format from disk, so CI and the demo need no network.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

import httpx

from .config import Series

BASE_URL = "https://www.smard.de/app/chart_data"
Points = list[tuple[int, float | None]]


class Source(Protocol):
    def chunk_starts(self, series: Series) -> list[int]: ...
    def chunk(self, series: Series, start_ms: int) -> Points: ...


class SmardApi:
    def __init__(self, client: httpx.Client | None = None, resolution: str = "hour") -> None:
        self.client = client or httpx.Client(base_url=BASE_URL, timeout=30, follow_redirects=True)
        self.resolution = resolution

    def chunk_starts(self, series: Series) -> list[int]:
        url = f"/{series.filter_id}/{series.region}/index_{self.resolution}.json"
        resp = self.client.get(url)
        resp.raise_for_status()
        return [int(ts) for ts in resp.json()["timestamps"]]

    def chunk(self, series: Series, start_ms: int) -> Points:
        s = series
        url = f"/{s.filter_id}/{s.region}/{s.filter_id}_{s.region}_{self.resolution}_{start_ms}.json"
        resp = self.client.get(url)
        resp.raise_for_status()
        return [(int(ts), None if v is None else float(v)) for ts, v in resp.json()["series"]]


class SampleSource:
    """Reads `<dir>/<filter>_<region>_index.json` and `<dir>/<filter>_<region>_<start>.json`."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def chunk_starts(self, series: Series) -> list[int]:
        path = self.directory / f"{series.filter_id}_{series.region}_index.json"
        return [int(ts) for ts in json.loads(path.read_text())["timestamps"]]

    def chunk(self, series: Series, start_ms: int) -> Points:
        path = self.directory / f"{series.filter_id}_{series.region}_{start_ms}.json"
        return [(int(ts), v) for ts, v in json.loads(path.read_text())["series"]]
