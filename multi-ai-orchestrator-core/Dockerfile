FROM python:3.13-slim
WORKDIR /app
COPY orchestrator ./orchestrator
COPY demo.py .
USER nobody
CMD ["python", "demo.py"]
