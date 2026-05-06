from pydantic import BaseModel
from typing import Optional, Any, List
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    created_at: datetime

class TaskInfo(BaseModel):
    task_id: str
    status: TaskStatus
    created_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    progress: Optional[int] = None  # For processing tasks, 0-100

class UserTaskList(BaseModel):
    tasks: List[TaskInfo]
    total: int