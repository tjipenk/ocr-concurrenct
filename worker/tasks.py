import httpx
import json
import redis
from typing import Dict, Any
from worker.celery_app import celery_app
from app.config import settings
from datetime import datetime

# Initialize Redis client for task metadata storage
redis_client = redis.from_url(settings.redis_url, decode_responses=True)

@celery_app.task(bind=True)
def process_ocr_task(self, task_id: str, user_id: str, filename: str, file_content: str, mime_type: str):
    """
    Background task to process OCR by sending file to LLM server.
    Updates task metadata in Redis for tracking.
    """
    try:
        # Update task state to show progress
        self.update_state(state="PROGRESS", meta={"progress": 10})
        
        # Update Redis metadata
        redis_client.hset(f"task:{task_id}:metadata", "status", "processing")
        redis_client.hset(f"task:{task_id}:metadata", "progress", "10")
        
        # Convert hex content back to bytes
        file_bytes = bytes.fromhex(file_content)
        
        # Prepare the request to the LLM server
        files = {"file": (filename, file_bytes, mime_type)}
        data = {
            "task_id": task_id,
            "user_id": user_id  # This will be "anonymous" now
        }
        
        # Set up headers (including API key if configured)
        headers = {}
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        
        # Make request to LLM server with timeout
        with httpx.Client(timeout=settings.llm_timeout) as client:
            # Update progress
            self.update_state(state="PROGRESS", meta={"progress": 50})
            redis_client.hset(f"task:{task_id}:metadata", "progress", "50")
            
            response = client.post(
                settings.llm_server_url,
                files=files,
                data=data,
                headers=headers
            )
            
            # Update progress
            self.update_state(state="PROGRESS", meta={"progress": 90})
            redis_client.hset(f"task:{task_id}:metadata", "progress", "90")
            
            # Check if request was successful
            if response.status_code != 200:
                raise Exception(f"LLM server returned status {response.status_code}: {response.text}")
            
            # Parse the response
            result = response.json()
            
            # Update task as completed
            completed_at = datetime.utcnow().isoformat()
            redis_client.hset(f"task:{task_id}:metadata", mapping={
                "status": "completed",
                "completed_at": completed_at,
                "progress": "100"
            })
            
            # Return the result
            return {
                "status": "success",
                "task_id": task_id,
                "user_id": user_id,
                "filename": filename,
                "ocr_result": result
            }
            
    except Exception as e:
        # Update task as failed
        error_msg = str(e)
        completed_at = datetime.utcnow().isoformat()
        redis_client.hset(f"task:{task_id}:metadata", mapping={
            "status": "failed",
            "completed_at": completed_at,
            "error": error_msg
        })
        
        # Re-raise the exception so Celery marks the task as failed
        raise self.retry(exc=e, countdown=60, max_retries=3)