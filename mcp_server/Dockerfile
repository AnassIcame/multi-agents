FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn httpx
COPY . .
EXPOSE 8001
CMD ["python", "server.py"]
