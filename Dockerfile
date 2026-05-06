FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Create a non-root user (optional but good practice)
RUN adduser --disabled-password --gecos '' appuser
USER appuser

# Expose port for FastAPI
EXPOSE 8000

# Default command (can be overridden in compose)
CMD ["python", "app/main.py"]