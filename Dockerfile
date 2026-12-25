FROM python:3.12-slim
WORKDIR /app
ARG INSTALL_AI=0
ARG INSTALL_DB=0
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt && if [ "$INSTALL_DB" = "1" ]; then pip install --no-cache-dir -r requirements-db.txt; fi && if [ "$INSTALL_AI" = "1" ]; then pip install --no-cache-dir -r requirements-ai.txt; fi
RUN useradd --create-home --uid 10001 adaptive && mkdir -p /app/data /home/adaptive/.cache/huggingface && chown -R adaptive:adaptive /app/data /home/adaptive
COPY backend ./backend
COPY infra/download_models.py ./infra/download_models.py
COPY frontend ./frontend
USER adaptive
ENV DATA_DIR=/app/data PYTHONUNBUFFERED=1 HF_HOME=/home/adaptive/.cache/huggingface
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
