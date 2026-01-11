# Simple Dockerfile for reproducible experiments
FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --upgrade pip && pip install -r requirements.txt
# Keep running a smoke command that returns quickly; users should override with a command
CMD ["python", "experiments/run_experiment.py", "--seed", "42"]
