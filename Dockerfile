FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Datadog tracing library for APM auto-instrumentation
RUN pip install --no-cache-dir ddtrace

# Copy app code
COPY . .

# ddtrace-run auto-instruments Flask for Datadog APM
# This produces real traces, spans, and error tracking in Datadog
CMD ["ddtrace-run", "python", "app.py"]
