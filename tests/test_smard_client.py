import httpx

from energy_lakehouse.config import SERIES
from energy_lakehouse.smard import SmardApi

LOAD = SERIES[0]


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/app/chart_data/410/DE/index_hour.json":
        return httpx.Response(200, json={"timestamps": [1000, 2000]})
    if request.url.path == "/app/chart_data/410/DE/410_DE_hour_2000.json":
        return httpx.Response(200, json={"meta_data": {}, "series": [[2000, 51234.5], [3600000, None]]})
    return httpx.Response(404)


def api() -> SmardApi:
    client = httpx.Client(
        base_url="https://www.smard.de/app/chart_data", transport=httpx.MockTransport(handler)
    )
    return SmardApi(client)


def test_index_and_chunk_urls() -> None:
    assert api().chunk_starts(LOAD) == [1000, 2000]
    assert api().chunk(LOAD, 2000) == [(2000, 51234.5), (3600000, None)]
