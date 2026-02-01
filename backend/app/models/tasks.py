from pydantic import BaseModel
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, Text
from sqlalchemy.ext.declarative import declarative_base
from ..database import Base as SQLAlchemyBase


# UTC+8 timezone (Asia/Shanghai)
CHINA_TZ = timezone(timedelta(hours=8))


def get_china_time():
    """Get current datetime in UTC+8 (China timezone)"""
    return datetime.now(CHINA_TZ)


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskDB(SQLAlchemyBase):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, unique=True, index=True)
    source_url = Column(String)
    target_url = Column(String)
    result_url = Column(String, nullable=True)
    source_thumbnail_url = Column(String, nullable=True)  # Thumbnail for video source
    target_thumbnail_url = Column(String, nullable=True)  # First frame for video target
    result_thumbnail_url = Column(String, nullable=True)  # First frame for video result
    status = Column(String(50), default=TaskStatus.PENDING.value)
    created_at = Column(DateTime(timezone=True), default=get_china_time)
    updated_at = Column(DateTime(timezone=True), default=get_china_time, onupdate=get_china_time)
    error_message = Column(Text, nullable=True)


class Task(BaseModel):
    id: str
    source_url: str
    target_url: str
    result_url: Optional[str] = None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None


class TaskCreateRequest(BaseModel):
    source_url: str
    target_url: str
    # Processing settings
    swap_intensity: int = 80
    quality: str = "medium"
    detection_threshold: float = 0.5
    gpu_acceleration: bool = True
    enable_face_enhancement: bool = True
    preserve_original_colors: bool = False
    timeout: int = 300


class TaskResponse(BaseModel):
    id: str
    source_url: str
    target_url: str
    result_url: Optional[str] = None
    source_thumbnail_url: Optional[str] = None  # Thumbnail for video source
    target_thumbnail_url: Optional[str] = None  # First frame for video target
    result_thumbnail_url: Optional[str] = None  # First frame for video result
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    page: int
    limit: int
    total_pages: int