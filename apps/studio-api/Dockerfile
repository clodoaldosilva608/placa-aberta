FROM python:3.12-slim
WORKDIR /app
COPY studio-api/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY studio-api/app /app/app
COPY studio-web /app/studio-web
ENV VISIONFLOW_DB=/data/visionflow-studio.db VISIONFLOW_WEB_DIR=/app/studio-web
RUN mkdir -p /data
VOLUME ["/data"]
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
