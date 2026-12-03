FROM python:3.12-slim
WORKDIR /app
COPY service/requirements.txt /app/service/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: -r service/requirements.txt
COPY failfirst /app/failfirst
COPY service /app/service
COPY alembic.ini /app/
RUN useradd --system --create-home app && mkdir /snapshots && chown app /snapshots
USER app
CMD ["uvicorn", "service.api:create", "--factory", "--host", "0.0.0.0", "--port", "8000"]
