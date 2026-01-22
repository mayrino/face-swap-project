from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import uuid4
from datetime import datetime
import asyncio

from ..models.tasks import TaskCreateRequest, TaskResponse, Task, TaskStatus, TaskDB
from ..database import get_db, SessionLocal
from ..services.video_service import process_video_task
from sqlalchemy.orm import Session
from sqlalchemy import desc

router = APIRouter()


def get_task_response_from_db(task_db: TaskDB) -> TaskResponse:
    """Convert database task to response model"""
    return TaskResponse(
        id=task_db.external_id,
        source_url=task_db.source_url,
        target_url=task_db.target_url,
        result_url=task_db.result_url,
        status=task_db.status,
        created_at=task_db.created_at,
        updated_at=task_db.updated_at,
        error_message=task_db.error_message
    )


@router.post("/tasks/", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest, db: Session = Depends(get_db)):
    """
    Create a new face swap task
    """
    task_id = str(uuid4())
    
    # Create database task object
    db_task = TaskDB(
        external_id=task_id,
        source_url=request.source_url,
        target_url=request.target_url,
        status=TaskStatus.PENDING,
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Process the task in the background
    asyncio.create_task(process_task(task_id, request, db))
    
    return get_task_response_from_db(db_task)


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db: Session = Depends(get_db)):
    """
    Get task status by ID
    """
    db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return get_task_response_from_db(db_task)


@router.get("/tasks/", response_model=List[TaskResponse])
async def list_tasks(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    """
    List all tasks
    """
    db_tasks = db.query(TaskDB).order_by(desc(TaskDB.created_at)).offset(skip).limit(limit).all()
    return [get_task_response_from_db(task) for task in db_tasks]


async def process_task(task_id: str, request: TaskCreateRequest, db: Session):
    """
    Process the face swap task in the background
    """
    print(f"Processing task {task_id}")
    try:
        # Update status to processing
        db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
        if db_task:
            db_task.status = TaskStatus.PROCESSING
            db_task.updated_at = datetime.utcnow()
            db.commit()
        
        # Close the database session to avoid issues with background tasks
        db.close()
        
        # Process the face swap
        from ..services.face_service import process_face_swap
        result_url = await process_face_swap(request.source_url, request.target_url)
        
        # Reopen a new database session to update the task status
        from ..database import SessionLocal
        new_db = SessionLocal()
        try:
            db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
            if db_task:
                db_task.status = TaskStatus.COMPLETED
                db_task.result_url = result_url
                db_task.updated_at = datetime.utcnow()
                new_db.commit()
            
            print(f"Task {task_id} completed successfully")
        finally:
            new_db.close()
    
    except Exception as e:
        # Reopen a new database session to update the error status
        from ..database import SessionLocal
        new_db = SessionLocal()
        try:
            db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
            if db_task:
                db_task.status = TaskStatus.FAILED
                db_task.error_message = str(e)
                db_task.updated_at = datetime.utcnow()
                new_db.commit()
            
            print(f"Task {task_id} failed with error: {str(e)}")
        finally:
            new_db.close()