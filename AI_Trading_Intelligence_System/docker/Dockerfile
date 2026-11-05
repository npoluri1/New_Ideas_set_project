# AUTO-DOCUMENTATION: logical comments: docker/Dockerfile
# Purpose: Declare environment, deployment, build, or operational settings consumed by the project.
# Reading order: inputs and defaults first; service/resource definitions and execution commands follow.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data

EXPOSE 8189

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8189"]
