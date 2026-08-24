# FinPilot API (backend only)

```dockerfile
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/finpilot.db \
    LLM_PROVIDER=ollama \
    ENABLE_DEMO_APIS=true \
    APP_ENV=development

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY .env.example ./.env.example

RUN mkdir -p /data

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build & run from `backend/`：

```powershell
docker build -t finpilot-api .
docker run --rm -p 8000:8000 -v finpilot-data:/data finpilot-api
```

本地 Ollama 需在宿主机可达时，把 `OLLAMA_BASE_URL` 指到宿主机（如 `http://host.docker.internal:11434`）。
