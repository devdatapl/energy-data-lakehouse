FROM python:3.12-slim
RUN useradd --system --uid 10001 --create-home app
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir ".[dashboard]" dagster-webserver
COPY dbt ./dbt
COPY data/sample ./data/sample
COPY dashboard ./dashboard
COPY scripts ./scripts
ENV LAKEHOUSE_ROOT=/app DAGSTER_HOME=/app/.dagster
RUN mkdir -p /app/data/lake /app/.dagster && chown -R app /app
USER app
RUN cd dbt && dbt parse --profiles-dir .
EXPOSE 3000 8501
CMD ["dagster", "dev", "-m", "energy_lakehouse.definitions", "-h", "0.0.0.0", "-p", "3000"]
