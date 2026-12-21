"""Bronze layer: one Parquet file per series and weekly chunk.

Idempotent by construction: re-ingesting a chunk overwrites the same file, so retries and
backfills never create duplicates. Nulls (not yet published) are kept in bronze and filtered
in staging, which makes late-arriving data visible in lineage instead of silently missing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .config import BRONZE, SERIES, Series
from .smard import Source

SCHEMA = pa.schema(
    [
        ("ts_ms", pa.int64()),
        ("value", pa.float64()),
        ("unit", pa.string()),
        ("chunk_start_ms", pa.int64()),
        ("ingested_at", pa.timestamp("us", tz="UTC")),
    ]
)


@dataclass
class IngestResult:
    files: int
    rows: int
    null_rows: int


def chunk_path(root: Path, series: Series, start_ms: int) -> Path:
    return root / f"series={series.name}" / f"chunk={start_ms}.parquet"


def ingest(
    source: Source,
    root: Path = BRONZE,
    series: tuple[Series, ...] = SERIES,
    last_chunks: int = 8,
) -> IngestResult:
    """Ingest the newest `last_chunks` weekly chunks of each series (SMARD revises recent weeks)."""
    files = rows = nulls = 0
    now = datetime.now(UTC)
    for s in series:
        for start in sorted(source.chunk_starts(s))[-last_chunks:]:
            points = source.chunk(s, start)
            table = pa.table(
                {
                    "ts_ms": [p[0] for p in points],
                    "value": [p[1] for p in points],
                    "unit": [s.unit] * len(points),
                    "chunk_start_ms": [start] * len(points),
                    "ingested_at": [now] * len(points),
                },
                schema=SCHEMA,
            )
            path = chunk_path(root, s, start)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            pq.write_table(table, tmp)
            tmp.replace(path)  # atomic swap: readers never see a half-written file
            files += 1
            rows += len(points)
            nulls += sum(1 for p in points if p[1] is None)
    return IngestResult(files=files, rows=rows, null_rows=nulls)
