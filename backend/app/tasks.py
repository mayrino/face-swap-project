from celery import Celery
from .core.config import settings
from .services.face_service import process_face_swap_sync
from .database import SessionLocal
from .models.tasks import TaskDB, TaskStatus, get_china_time
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

# Create Celery instance for tasks
celery = Celery(__name__)
celery.conf.broker_url = settings.CELERY_BROKER_URL
celery.conf.result_backend = settings.CELERY_RESULT_BACKEND


@celery.task(name='app.tasks.process_face_swap_task')
def process_face_swap_task(task_id: str, source_url: str, target_url: str) -> Optional[str]:
    """
    Process face swap task asynchronously using Celery
    
    Args:
        task_id: The ID of the task to process
        source_url: URL to source image/video containing face to swap
        target_url: URL to target image/video containing face to replace
        
    Returns:
        URL to the result image/video or None if failed
    """
    # Create database session
    db: Session = SessionLocal()
    
    try:
        # Update task status to processing
        task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
        if task:
            task.status = TaskStatus.PROCESSING
            task.updated_at = get_china_time()
            db.commit()
        
        # Process the face swap
        result_url = process_face_swap_sync(source_url, target_url, db)
        
        # Update task with result
        if task:
            task.status = TaskStatus.COMPLETED
            task.result_url = result_url
            task.updated_at = get_china_time()
            db.commit()
        
        return result_url
    except Exception as e:
        # Handle error
        task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
        if task:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.updated_at = get_china_time()
            db.commit()
        
        raise e
    finally:
        db.close()