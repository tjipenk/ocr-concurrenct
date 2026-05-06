from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import uuid
import os
from datetime import datetime
import json

from app.config import settings
from app.models import TaskResponse, TaskStatus, TaskInfo

app = FastAPI(title="OCR Concurrent API", version="1.0.0")

# Import Celery app to send tasks
from worker.celery_app import celery_app
from worker.tasks import process_ocr_task

import redis
# Initialize Redis client for task metadata storage
redis_client = redis.from_url(settings.redis_url, decode_responses=True)

@app.post("/api/v1/tasks/upload", response_model=TaskResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a file for OCR processing.
    Returns a task ID that can be used to check status and retrieve results.
    """
    # Validate file type (basic check)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Read file content
    content = await file.read()
    
    # Send task to Celery worker and get the Celery task ID
    celery_task = process_ocr_task.delay(
        task_id=str(uuid.uuid4()),  # Generate our own task ID to pass to the task
        user_id="anonymous",  # Default user ID when auth is removed
        filename=file.filename,
        file_content=content.hex(),  # Store as hex for simplicity
        mime_type=file.content_type or "application/octet-stream"
    )
    
    # Use Celery's task ID as our task ID for consistency
    task_id = celery_task.id
    
    # Store task metadata in Redis
    task_metadata = {
        "task_id": task_id,
        "user_id": "anonymous",
        "filename": file.filename,
        "created_at": datetime.utcnow().isoformat(),
        "status": "pending"
    }
    
    # Store task metadata hash
    redis_client.hset(f"task:{task_id}:metadata", mapping=task_metadata)
    # Set expiration for metadata (24 hours)
    redis_client.expire(f"task:{task_id}:metadata", 86400)
    
    # Return task info
    return TaskResponse(
        task_id=task_id,
        status=TaskStatus.PENDING,
        created_at=datetime.utcnow()
    )

@app.get("/api/v1/tasks/{task_id}", response_model=TaskInfo)
async def get_task_status(
    task_id: str
):
    """
    Get the status and result of a specific task.
    """
    # Get task result from Celery
    task_result = celery_app.AsyncResult(task_id)
    
    if task_result.state == "PENDING":
        response = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PENDING,
            created_at=datetime.utcnow()  # We'd store this properly in Redis
        )
    elif task_result.state == "PROGRESS":
        response = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PROCESSING,
            created_at=datetime.utcnow(),
            progress=task_result.info.get("progress", 0)
        )
    elif task_result.state == "SUCCESS":
        response = TaskInfo(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            created_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
            result=task_result.result
        )
    elif task_result.state == "FAILURE":
        response = TaskInfo(
            task_id=task_id,
            status=TaskStatus.FAILED,
            created_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
            error=str(task_result.info)
        )
    else:
        # Handle other states like RETRY, etc.
        response = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PENDING,  # Default fallback
            created_at=datetime.utcnow()
        )
    
    return response

@app.get("/api/v1/tasks", response_model=List[TaskInfo])
async def list_tasks(
    limit: int = 10,
    offset: int = 0
):
    """
    List tasks (without user filtering since auth is removed).
    """
    # Get all task IDs from Redis (using a pattern match)
    # Since we don't have user-specific sets anymore, we'll scan for task metadata keys
    # Note: In production, you'd want a better way to list all tasks
    task_keys = redis_client.keys("task:*:metadata")
    
    # Extract task IDs from keys
    task_ids = [key.split(":")[1] for key in task_keys]
    
    # Apply pagination
    paginated_task_ids = task_ids[offset:offset+limit]
    
    tasks = []
    for task_id in paginated_task_ids:
        # Get task metadata from Redis
        metadata = redis_client.hgetall(f"task:{task_id}:metadata")
        if metadata:
            # Get current status from Celery
            task_result = celery_app.AsyncResult(task_id)
            
            # Determine status
            if task_result.state == "PENDING":
                status = TaskStatus.PENDING
            elif task_result.state == "PROGRESS":
                status = TaskStatus.PROCESSING
            elif task_result.state == "SUCCESS":
                status = TaskStatus.COMPLETED
            elif task_result.state == "FAILURE":
                status = TaskStatus.FAILED
            else:
                status = TaskStatus.PENDING  # Default fallback
            
            # Parse timestamps
            created_at = datetime.fromisoformat(metadata.get("created_at", datetime.utcnow().isoformat()))
            completed_at = None
            if "completed_at" in metadata and metadata["completed_at"]:
                completed_at = datetime.fromisoformat(metadata["completed_at"])
            
            task_info = TaskInfo(
                task_id=task_id,
                status=status,
                created_at=created_at,
                completed_at=completed_at,
                result=task_result.result if task_result.state == "SUCCESS" else None,
                error=str(task_result.info) if task_result.state == "FAILURE" else None,
                progress=task_result.info.get("progress", 0) if task_result.state == "PROGRESS" else None
            )
            tasks.append(task_info)
    
    return tasks

@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {"status": "healthy", "service": "ocr-concurrent-api"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)