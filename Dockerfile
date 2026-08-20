FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY analyse.py .

ENV InputPath=/data/synthetic_af_cohort.csv
ENV OutputPath=/outputs/result.json
ENV ChartPath=/outputs/chart.png

# Runs once, writes output, exits.
ENTRYPOINT ["python", "analyse.py"]
