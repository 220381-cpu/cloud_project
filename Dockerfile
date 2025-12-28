FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Create a non-root user
RUN useradd --create-home appuser

WORKDIR /app

# Install dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy only application code
COPY . /app

# Ensure files are owned by the non-root user
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

# Use gunicorn for production; 4 workers is a reasonable default for small containers
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
