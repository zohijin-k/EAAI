# EAAI backend — production image
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 단일 워커 권장: 인메모리 캐시/single-flight/rate-limit 은 워커별로 동작한다.
# (다중 워커가 필요하면 공유 캐시 아키텍처가 필요 — README 참고)
ENV PORT=8000 ENABLE_STARTUP_WARMUP=true
EXPOSE 8000

CMD ["sh", "-c", "python -m uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
