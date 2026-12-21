import pyarrow.parquet as pq

from energy_lakehouse.config import SAMPLE, SERIES
from energy_lakehouse.ingest import ingest
from energy_lakehouse.smard import SampleSource


def test_ingest_is_idempotent(tmp_path) -> None:
    src = SampleSource(SAMPLE)
    first = ingest(src, tmp_path)
    files_after_first = sorted(p.name for p in tmp_path.rglob("*.parquet"))
    second = ingest(src, tmp_path)
    assert first.files == second.files == len(SERIES) * 8
    assert sorted(p.name for p in tmp_path.rglob("*.parquet")) == files_after_first
    assert not list(tmp_path.rglob("*.tmp"))


def test_last_chunks_limit_and_schema(tmp_path) -> None:
    result = ingest(SampleSource(SAMPLE), tmp_path, series=SERIES[:1], last_chunks=2)
    assert result.files == 2
    table = pq.read_table(next(tmp_path.rglob("*.parquet")))
    assert table.column_names == ["ts_ms", "value", "unit", "chunk_start_ms", "ingested_at"]


def test_unpublished_values_are_kept_as_null(tmp_path) -> None:
    result = ingest(SampleSource(SAMPLE), tmp_path, series=SERIES[:1])
    assert result.null_rows == 30
