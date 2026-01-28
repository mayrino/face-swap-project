from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import uuid4
from datetime import datetime
import asyncio
import cv2
import numpy as np
from urllib.parse import urlparse
import threading
import concurrent.futures

from ..models.tasks import TaskCreateRequest, TaskResponse, Task, TaskStatus, TaskDB
from ..database import get_db, SessionLocal
from ..services.video_service import process_video_task
from ..utils.storage import storage_manager
from ..utils.face_utils import detect_faces_cv2, detect_faces_dlib, detect_faces_comprehensive, detect_faces_for_validation
from ..face_swap import FaceSwap
import os
from sqlalchemy.orm import Session
from sqlalchemy import desc

# Global dictionary to track active asyncio tasks
active_tasks = {}
cancellation_lock = threading.Lock()

# Thread pool executor for running tasks
executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

router = APIRouter()


def get_task_response_from_db(task_db: TaskDB) -> TaskResponse:
    """Convert database task to response model"""
    # Convert relative paths to full URLs for the frontend
    source_url = task_db.source_url
    target_url = task_db.target_url
    result_url = task_db.result_url
    
    # If the URLs are relative paths (don't start with http), convert them to full URLs
    if source_url and not source_url.startswith('http'):
        source_url = storage_manager.get_full_url(source_url)
    if target_url and not target_url.startswith('http'):
        target_url = storage_manager.get_full_url(target_url)
    if result_url and not result_url.startswith('http'):
        result_url = storage_manager.get_full_url(result_url)
    
    return TaskResponse(
        id=task_db.external_id,
        source_url=source_url,
        target_url=target_url,
        result_url=result_url,
        status=task_db.status,
        created_at=task_db.created_at,
        updated_at=task_db.updated_at,
        error_message=task_db.error_message
    )


async def validate_face_containment(file_url: str, file_type: str):
    """
    Validate that the given file contains at least one face
    
    Args:
        file_url: URL to the file to validate
        file_type: Type of file ('source' or 'target')
    """
    # Download the file from storage
    file_path = urlparse(file_url).path.lstrip('/')
    file_data = storage_manager.download_file(file_path)
    
    if not file_data:
        raise HTTPException(status_code=400, detail=f"Could not download {file_type} file")
    
    # Check if it's an image or video
    if file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
        # It's an image, decode and check for faces
        nparr = np.frombuffer(file_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail=f"Could not decode {file_type} image")
        
        # Use validation-specific face detection for consistency with actual processing
        has_faces = detect_faces_for_validation(img)
        
        # Check if any faces were detected
        if not has_faces:
            raise HTTPException(status_code=400, 
                              detail=f"No faces detected in {file_type} image. Please upload a {file_type} image containing a face.")
        else:
            print(f"Validated {file_type} image: faces detected with comprehensive detection")
    
    elif file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mpg', '.mpeg', '.wmv', '.flv', '.webm')):
        # For video files, we'll check the first frame
        import tempfile
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_path.split('.')[-1]}") as temp_file:
            temp_file.write(file_data)
            temp_path = temp_file.name
        
        try:
            cap = cv2.VideoCapture(temp_path)
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                os.unlink(temp_path)
                raise HTTPException(status_code=400, detail=f"Could not read frames from {file_type} video")
            
            # Use validation-specific face detection for consistency with actual processing
            has_faces = detect_faces_for_validation(frame)
            
            # For videos, we'll issue a warning but allow processing to continue
            # since faces might appear in other frames
            if not has_faces:
                print(f"Warning: No faces detected in the first frame of {file_type} video. Processing will continue but may fail if no faces appear in other frames.")
            else:
                print(f"Validated {file_type} video: faces detected in first frame with comprehensive detection")
            
            os.unlink(temp_path)
        except Exception as e:
            os.unlink(temp_path)
            raise HTTPException(status_code=400, detail=f"Error processing {file_type} video: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported {file_type} file format")


@router.post("/tasks/", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest, db: Session = Depends(get_db)):
    """
    Create a new face swap task
    """
    # Validate that both source and target files contain faces
    await validate_face_containment(request.source_url, "source")
    await validate_face_containment(request.target_url, "target")
    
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
    
    # Process the task in the background and store the task object
    task_obj = asyncio.create_task(process_task(task_id, request, db))
    # Store the asyncio task object for cancellation
    with cancellation_lock:
        active_tasks[task_id] = {'task_object': task_obj, 'cancelled': False}
    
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


@router.put("/tasks/{task_id}/cancel", response_model=TaskResponse)
async def cancel_task(task_id: str, db: Session = Depends(get_db)):
    """
    Cancel a running task
    """
    db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check if task is already completed, failed, or cancelled
    if db_task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
        return get_task_response_from_db(db_task)
    
    # Mark task for cancellation
    with cancellation_lock:
        if task_id in active_tasks:
            active_tasks[task_id]['cancelled'] = True
            # Cancel the asyncio task if it exists
            task_obj = active_tasks[task_id].get('task_object')
            if task_obj and not task_obj.done():
                task_obj.cancel()
                print(f"Task {task_id} asyncio task cancelled")
            print(f"Task {task_id} marked for cancellation")
        else:
            # Task might not be in active_tasks if it's not currently processing
            # Directly update the database status
            db_task.status = TaskStatus.CANCELLED
            db_task.updated_at = datetime.utcnow()
            db.commit()
    
    return get_task_response_from_db(db_task)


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
        
        # Add task to active tasks with cancellation flag
        with cancellation_lock:
            active_tasks[task_id] = {'cancelled': False}
        
        # Close the database session to avoid issues with background tasks
        db.close()
        
        # Process the face swap
        from ..services.face_service import process_face_swap
        
        # Check for cancellation before processing
        with cancellation_lock:
            if active_tasks.get(task_id, {}).get('cancelled', False):
                print(f"Task {task_id} was cancelled before processing")
                # Update status to cancelled
                from ..database import SessionLocal
                new_db = SessionLocal()
                try:
                    db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                    if db_task:
                        db_task.status = TaskStatus.CANCELLED
                        db_task.updated_at = datetime.utcnow()
                        new_db.commit()
                    print(f"Task {task_id} marked as cancelled")
                finally:
                    new_db.close()
                return
        
        # Import the synchronous function here to avoid circular imports
        from ..services.face_service import process_face_swap_sync
        # Run the intensive face swap operation in a separate thread to avoid blocking the event loop
        import asyncio
        result_url = await asyncio.to_thread(process_face_swap_sync, request.source_url, request.target_url, task_id)
        
        # Check for cancellation after processing
        with cancellation_lock:
            if active_tasks.get(task_id, {}).get('cancelled', False):
                print(f"Task {task_id} was cancelled after processing")
                # Update status to cancelled
                from ..database import SessionLocal
                new_db = SessionLocal()
                try:
                    db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                    if db_task:
                        db_task.status = TaskStatus.CANCELLED
                        db_task.updated_at = datetime.utcnow()
                        new_db.commit()
                    print(f"Task {task_id} marked as cancelled")
                finally:
                    new_db.close()
                return
        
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
    
    except asyncio.CancelledError:
        # Task was cancelled via asyncio cancellation
        print(f"Task {task_id} was cancelled (asyncio cancellation)")
        from ..database import SessionLocal
        new_db = SessionLocal()
        try:
            db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
            if db_task:
                db_task.status = TaskStatus.CANCELLED
                db_task.updated_at = datetime.utcnow()
                new_db.commit()
            print(f"Task {task_id} marked as cancelled")
        finally:
            new_db.close()
    except Exception as e:
        # Check if the task was cancelled
        with cancellation_lock:
            is_cancelled = active_tasks.get(task_id, {}).get('cancelled', False)
        
        if is_cancelled:
            # Task was cancelled, update status accordingly
            from ..database import SessionLocal
            new_db = SessionLocal()
            try:
                db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                if db_task:
                    db_task.status = TaskStatus.CANCELLED
                    db_task.updated_at = datetime.utcnow()
                    new_db.commit()
                print(f"Task {task_id} marked as cancelled")
            finally:
                new_db.close()
        else:
            # Regular error handling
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
    
    finally:
        # Remove task from active tasks
        with cancellation_lock:
            active_tasks.pop(task_id, None)