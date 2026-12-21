import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def built_lakehouse(tmp_path_factory) -> Path:
    """Copy the project to a temp dir, ingest the sample and run `dbt build` there."""
    root = tmp_path_factory.mktemp("lake")
    shutil.copytree(ROOT / "dbt", root / "dbt", ignore=shutil.ignore_patterns("target", "logs"))
    shutil.copytree(ROOT / "data" / "sample", root / "data" / "sample")
    from energy_lakehouse.ingest import ingest
    from energy_lakehouse.smard import SampleSource

    ingest(SampleSource(root / "data" / "sample"), root / "data" / "lake" / "bronze")
    dbt = Path(sys.executable).parent / "dbt"
    env = {**os.environ, "LAKEHOUSE_ROOT": str(root)}
    subprocess.run(  # noqa: S603
        [str(dbt), "build", "--profiles-dir", ".", "--quiet"], cwd=root / "dbt", env=env, check=True
    )
    return root
