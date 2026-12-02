FROM python:3.11-slim-bookworm
WORKDIR /service
ENV PYTHONPATH=/service PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY sql sql
COPY model model
COPY .streamlit .streamlit
COPY scripts/smoke.py scripts/benchmark.py scripts/
CMD ["python", "-m", "app.worker"]
