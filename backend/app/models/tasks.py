from pydantic import BaseModel
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, Text
from sqlalchemy.ext.declarative import declarative_base
from ..database import Base as SQLAlchemyBase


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
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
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


class TaskResponse(BaseModel):
    id: str
    source_url: str
    target_url: str
    result_url: Optional[str] = None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None