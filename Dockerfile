FROM python:3.12-slim AS demo
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 MLFLOW_DISABLE_TELEMETRY=true DO_NOT_TRACK=true
WORKDIR /app
COPY requirements-demo.txt .
RUN pip install --no-cache-dir -r requirements-demo.txt
COPY . .
RUN python -m unittest discover -s benchmark
CMD ["python","-m","uvicorn","lab.app:app","--host","0.0.0.0","--port","8000"]

FROM demo AS research
RUN apt-get update && apt-get install -y --no-install-recommends g++ git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements-research.txt ripser pymc==5.25.1 arviz==0.22.0 pytensor==2.31.7 && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN python -m pytest -q tests benchmark
CMD ["python","-m","lab.verify"]
