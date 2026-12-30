FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
RUN npm run build
FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ /app/backend/
COPY batch/ /app/batch/
COPY data/ /app/data/
COPY models/ /app/models/
COPY streaming/ /app/streaming/
COPY --from=web /web/dist /app/frontend/dist
RUN pip install --no-cache-dir kafka-python==2.2.11
EXPOSE 8000
CMD ["sh","-c","alembic -c backend/alembic.ini upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
