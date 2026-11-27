FROM python:3.11.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEMO_MODE=true
COPY requirements.lock .
RUN python -m pip install --no-cache-dir -r requirements.lock && useradd --create-home app
COPY backend backend
COPY data data
COPY migrations migrations
COPY alembic.ini .
RUN mkdir artifacts && chown -R app:app /app
USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers --no-access-log"]
