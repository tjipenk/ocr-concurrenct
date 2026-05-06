# OCR Concurrent API

An asynchronous API for processing OCR tasks with multiple users, built with FastAPI, Celery, and Redis.

## Features

- [x] **Async Task Processing**: Upload files and get a task ID for background processing
- [ ] **Multi-user Support**: Each task is associated with a user ID
- [x] **Status Tracking**: Check task status and retrieve results
- [x] **Scalable Architecture**: Uses Celery workers with Redis broker
- [x] **Mock LLM Server**: Included for testing and development

## Architecture

```
User → FastAPI → Redis (task queue) → Celery workers → LLM Server
       ↑                                      ↓
       └── status/result polling ←────── store results
```

## Project Structure

```
ocr-concurrent/
├── app/
│   ├── main.py              # FastAPI app & routes
│   ├── config.py            # Settings
│   └── models.py            # Pydantic schemas
├── worker/
│   ├── celery_app.py        # Celery config
│   └── tasks.py             # Background tasks
├── docker-compose.yml       # Redis service
├── requirements.txt
└── .env.example
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/tasks/upload` | Upload file, returns `task_id` |
| `GET`  | `/api/v1/tasks/{task_id}` | Get task status & result |
| `GET`  | `/api/v1/tasks` | List all tasks for current user |
| `GET`  | `/health` | Health check |

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (if running locally without Docker)

### Setup

1. Clone the repository
2. Copy the environment file:
   ```bash
   cp .env.example .env
   ```
3. Edit `.env` if needed (default values work for local development)

### Running with Docker Compose

```bash
# Start all services (API, Celery worker, Redis, Mock LLM server)
docker-compose up --build
```

The services will be available at:
- API: http://localhost:8000
- Mock LLM Server: http://localhost:8001
- Redis: localhost:6379

### Running Locally (Alternative)

If you prefer to run without Docker:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start Redis (you can use Docker just for Redis):
   ```bash
   docker run -d -p 6379:6379 redis:7-alpine
   ```

3. Start the Mock LLM Server (optional, if you want to test with mock):
   ```bash
   python llm_mock_server.py
   ```

4. Start the FastAPI application:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. Start the Celery worker:
   ```bash
   celery -A worker.celery_app worker --loglevel=info
   ```

## Usage Example

### 1. Upload a File

```bash
curl -X POST "http://localhost:8000/api/v1/tasks/upload" \
  -H "Authorization: Bearer demo-token" \
  -F "file=@invoice.pdf"
```

Response:
```json
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "pending",
  "created_at": "2026-05-06T10:00:00Z"
}
```

### 2. Check Task Status

```bash
curl -X GET "http://localhost:8000/api/v1/tasks/123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer demo-token"
```

Response examples:
- Pending:
  ```json
  {
    "task_id": "123e4567-e89b-12d3-a456-426614174000",
    "status": "pending",
    "created_at": "2026-05-06T10:00:00Z"
  }
  ```
- Processing:
  ```json
  {
    "task_id": "123e4567-e89b-12d3-a456-426614174000",
    "status": "processing",
    "created_at": "2026-05-06T10:00:00Z",
    "progress": 50
  }
  ```
- Completed:
  ```json
  {
    "task_id": "123e4567-e89b-12d3-a456-426614174000",
    "status": "completed",
    "created_at": "2026-05-06T10:00:00Z",
    "completed_at": "2026-05-06T10:00:05Z",
    "result": {
      "status": "success",
      "task_id": "123e4567-e89b-12d3-a456-426614174000",
      "user_id": "demo-user-123",
      "filename": "invoice.pdf",
      "ocr_result": {
        "text": "INVOICE #12345\nDate: 2026-05-06\nAmount Due: $1,250.00",
        "confidence": 0.95,
        "fields": {
          "invoice_number": "12345",
          "date": "2026-05-06",
          "amount_due": 1250.00,
          "vendor": "Acme Corp"
        }
      }
    }
  }
  ```

## Configuration

All configuration is handled through environment variables in the `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `LLM_SERVER_URL` | LLM server endpoint | `http://localhost:8001/process` |
| `LLM_API_KEY` | API key for LLM server | `None` |
| `LLM_TIMEOUT` | Timeout for LLM requests (seconds) | `30` |
| `MAX_FILE_SIZE` | Maximum upload file size (bytes) | `10485760` (10MB) |
| `UPLOAD_TEMP_DIR` | Temporary directory for uploads | `/tmp/ocr_uploads` |
| `CELERY_BROKER_URL` | Celery broker URL | `redis://localhost:6379/0` |
| `CELERY_RESULT_BACKEND` | Celery result backend | `redis://localhost:6379/0` |
| `SECRET_KEY` | Secret key for JWT tokens | `your-secret-key-change-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration time | `30` |

## Testing

To test the system:

1. Start all services: `docker-compose up --build`
2. Upload a test file using curl or Postman
3. Check the task status periodically until it completes
4. View the OCR results

## Extending the System

### Adding Authentication

Replace the mock `get_current_user` function in `app/main.py` with your actual authentication logic (JWT, OAuth, etc.).

### Using a Real LLM Server

Update the `LLM_SERVER_URL` and `LLM_API_KEY` in `.env` to point to your actual LLM server.

### Changing Storage Backend

For production, you might want to:
1. Replace temporary file storage with S3 or similar
2. Use a database (PostgreSQL, MongoDB) for task metadata instead of relying solely on Celery's result backend
3. Add proper user authentication and authorization

## License

MIT
