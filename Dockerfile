FROM node:24-bookworm-slim AS frontend
WORKDIR /ui
COPY web/package*.json ./
RUN npm install --no-audit --no-fund
COPY web/ ./
RUN npm run build
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server/ server/
COPY --from=frontend /ui/dist web/dist
USER 10001
EXPOSE 8000
CMD ["uvicorn","server.main:app","--host","0.0.0.0","--port","8000"]
