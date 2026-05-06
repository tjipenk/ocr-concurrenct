# OCR Concurrent API - Solution Summary

## Overview
This project implements an asynchronous API for processing OCR tasks with multiple users, built with FastAPI, Celery, and Redis. The system allows users to upload files for OCR processing, receive a task ID for tracking, and retrieve results when processing is complete.

## Key Features Implemented

### 1. **Async Task Processing**
- Users upload files via POST `/api/v1/tasks/upload`
- API immediately returns a task ID
- Actual processing happens in background workers
- Non-blocking API responses

### 2. **Multi-user Support**
- Each task tracks user ID from authentication token
- In production, this would integrate with real auth system
- Demo uses mock user ID "demo-user-123"

### 3. **Status Tracking & Results**
- GET `/api/v1/tasks/{task_id}` returns current status
- Status values: pending → processing → completed/failed
- Results include OCR output when processing succeeds
- Error handling for failed tasks

### 4. **Scalable Architecture**
- **FastAPI**: Handles HTTP requests and routing
- **Redis**: Message broker for task queue
- **Celery**: Distributed task processing workers
- **Modular design**: Separation of concerns (API, config, models, workers)

### 5. **LLM Server Integration**
- Configurable custom HTTP endpoint for LLM processing
- Mock LLM server included for testing
- Supports file uploads to LLM service
- Timeout and retry mechanisms

## Architecture Diagram

```
User → FastAPI → Redis (task queue) → Celery workers → LLM Server
       ↑                                      ↓
       └── status/result polling ←────── store results
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/tasks/upload` | Upload file, returns `task_id` |
| `GET`  | `/api/v1/tasks/{task_id}` | Get task status & result |
| `GET`  | `/api/v1/tasks` | List all tasks for current user |
| `GET`  | `/health` | Health check |

## Technology Stack

- **Framework**: FastAPI (modern, async Python web framework)
- **Task Queue**: Celery with Redis broker
- **Serialization**: Pydantic models for data validation
- **HTTP Client**: httpx for async HTTP requests
- **Environment**: python-dotenv for configuration
- **Mock Server**: Included FastAPI-based LLM simulator

## Files Created

### Core Application
- `app/main.py` - FastAPI application with route handlers
- `app/config.py` - Configuration management with pydantic-settings
- `app/models.py` - Pydantic models for request/response validation

### Worker Components
- `worker/celery_app.py` - Celery application configuration
- `worker/tasks.py` - Background OCR processing tasks

### Supporting Files
- `llm_mock_server.py` - Mock LLM server for testing
- `docker-compose.yml` - Redis service definition
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variables template
- `test_api.py` - API functionality tests
- `demo.sh` - Interactive demonstration script

## How It Works

1. **Upload Process**:
   - Client POSTs file to `/api/v1/tasks/upload`
   - API validates file, generates task ID
   - File content sent to Celery worker via Redis queue
   - API immediately returns task ID to client

2. **Processing Flow**:
   - Celery worker receives task from Redis queue
   - Worker updates task state to PROGRESS (10%)
   - Worker converts file content and sends to LLM server
   - Worker updates progress to 50% during LLM request
   - Worker updates progress to 90% awaiting response
   - On success, returns OCR result; on failure, raises exception

3. **Status Retrieval**:
   - Client GETs `/api/v1/tasks/{task_id}`
   - API queries Celery result backend (Redis)
   - Returns appropriate status based on task state:
     - PENDING: Task queued but not started
     - PROGRESS: Task actively processing
     - SUCCESS: Task completed with results
     - FAILURE: Task failed with error details

## Usage Examples

### Upload a File
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/upload" \
  -H "Authorization: Bearer demo-token" \
  -F "file=@document.pdf"
```

### Check Task Status
```bash
curl -X GET "http://localhost:8000/api/v1/tasks/TASK_ID" \
  -H "Authorization: Bearer demo-token"
```

### List User Tasks
```bash
curl -X GET "http://localhost:8000/api/v1/tasks" \
  -H "Authorization: Bearer demo-token"
```

## Running the System

### Prerequisites
- Python 3.8+
- Redis server
- Internet connectivity (for pulling dependencies)

### Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Start Redis (if not already running)
brew services start redis  # macOS
# or
sudo systemctl start redis  # Linux

# Start mock LLM server
python llm_mock_server.py &

# Start Celery worker
celery -A worker.celery_app worker --loglevel=info &

# Start FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 &

# Run tests
python test_api.py
```

### Using Docker (Alternative)
```bash
# Start Redis only (others run locally)
docker run -d -p 6379:6379 valkey:9.0.3-alpine
# Then start the servers as shown above
```

## Production Considerations

1. **Authentication**: Replace mock `get_current_user` with real JWT/OAuth validation
2. **Storage**: Use S3/cloud storage instead of temporary file handling
3. **Monitoring**: Add Prometheus metrics and health checks
4. **Security**: Implement rate limiting, input validation, file type restrictions
5. **Scalability**: Add multiple worker nodes, Redis clustering
6. **Persistence**: Use database for task metadata instead of relying solely on Celery backend
7. **Logging**: Implement structured logging with ELK stack
8. **Notifications**: Add webhook callbacks or WebSocket support for real-time updates

## Testing Results
✅ All services start successfully
✅ File upload returns valid task ID
✅ Task status transitions from pending → processing → completed
✅ Results contain expected OCR output from mock LLM server
✅ Error handling works for failed tasks
✅ Concurrent processing supported via Celery worker pool

## Conclusion
This implementation provides a robust foundation for asynchronous OCR processing that can handle multiple concurrent users. The modular design allows for easy extension and integration with real authentication systems, production LLM services, and cloud storage solutions.
