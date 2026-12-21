"""Generate a synthetic sample in the SMARD JSON format (8 weekly chunks, hourly).

The numbers follow typical German winter patterns (load, solar, wind, merit order) but are
SYNTHETIC. They exist so the pipeline, tests and CI run offline. Use `--source smard` for real data.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from energy_lakehouse.config import SAMPLE, SERIES

BERLIN = ZoneInfo("Europe/Berlin")
FIRST_MONDAY = datetime(2026, 10, 5, tzinfo=BERLIN)
WEEKS = 8
UNPUBLISHED_TAIL_HOURS = 30


def main(out: Path = SAMPLE) -> None:
    rng = np.random.default_rng(42)
    # Chunks start Monday 00:00 Berlin time; in UTC a DST week is 167 or 169 hours long.
    starts = [(FIRST_MONDAY + timedelta(weeks=w)).astimezone(UTC) for w in range(WEEKS + 1)]
    bounds = [(starts[w], starts[w + 1]) for w in range(WEEKS)]
    hours = [a + timedelta(hours=h) for a, b in bounds for h in range(int((b - a).total_seconds() // 3600))]
    chunk_of = [w for w, (a, b) in enumerate(bounds) for _ in range(int((b - a).total_seconds() // 3600))]
    n = len(hours)
    local = [h.astimezone(BERLIN) for h in hours]
    hod = np.array([h.hour for h in local])
    dow = np.array([h.weekday() for h in local])
    day_index = np.arange(n) / 24

    daily = np.where((hod >= 7) & (hod <= 20), 1.0, 0.35) + 0.25 * np.exp(-((hod - 18) ** 2) / 4)
    load = 46000 + 9000 * daily - 7000 * (dow >= 5) + rng.normal(0, 900, n)

    season = np.clip(1 - day_index / 90, 0.35, 1)  # autumn → winter
    solar = np.clip(np.sin((hod - 7) / 10 * np.pi), 0, None) * 18000 * season
    solar *= rng.uniform(0.4, 1.0, n // 24 + 1).repeat(24)[:n]  # cloudy vs sunny days

    wind = np.empty(n)
    wind[0] = 15000
    for i in range(1, n):
        wind[i] = np.clip(0.97 * wind[i - 1] + 0.03 * 17000 + rng.normal(0, 1800), 1500, 48000)
    offshore = np.clip(wind * 0.16 + rng.normal(0, 400, n), 300, 7800)
    onshore = wind - offshore
    biomass = 4300 + rng.normal(0, 120, n)
    hydro = 1600 + rng.normal(0, 80, n)

    residual = load - solar - onshore - offshore - biomass - hydro
    fossil = np.clip(residual, 3000, None)
    lignite = np.minimum(fossil * 0.45, 15000)
    hard_coal = np.minimum(fossil * 0.20, 9000)
    gas = fossil - lignite - hard_coal
    price = 15 + 0.0042 * residual + 6 * (hod == 18) + rng.normal(0, 7, n)

    values = {
        "load_total": load,
        "price_day_ahead": price,
        "gen_solar": solar,
        "gen_wind_onshore": onshore,
        "gen_wind_offshore": offshore,
        "gen_biomass": biomass,
        "gen_hydro": hydro,
        "gen_lignite": lignite,
        "gen_hard_coal": hard_coal,
        "gen_natural_gas": gas,
    }

    out.mkdir(parents=True, exist_ok=True)
    start_ms = [int(a.timestamp() * 1000) for a, _ in bounds]
    for s in SERIES:
        (out / f"{s.filter_id}_{s.region}_index.json").write_text(json.dumps({"timestamps": start_ms}))
        series = values[s.name]
        for w, ms in enumerate(start_ms):
            rows = []
            for i in (i for i in range(n) if chunk_of[i] == w):
                published = i < n - UNPUBLISHED_TAIL_HOURS
                rows.append(
                    [int(hours[i].timestamp() * 1000), round(float(series[i]), 2) if published else None]
                )
            (out / f"{s.filter_id}_{s.region}_{ms}.json").write_text(json.dumps({"series": rows}))
    print(f"{len(SERIES)} series x {WEEKS} chunks written to {out}")


if __name__ == "__main__":
    main()
