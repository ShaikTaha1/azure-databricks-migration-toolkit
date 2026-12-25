FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd --system app && useradd --system --gid app app
WORKDIR /app
COPY pyproject.toml README.md ./
COPY migration_toolkit/ ./migration_toolkit/
COPY sample_legacy_sql/ ./sample_legacy_sql/
RUN mkdir -p /app/artifacts && chown -R app:app /app
USER app
ENTRYPOINT ["python", "-m", "migration_toolkit.cli"]
CMD ["assess", "--sql-dir", "sample_legacy_sql", "--target", "databricks", "--out", "/app/artifacts"]
