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
    # Extract relative paths first (to handle both old absolute URLs and new relative paths)
    source_rel = storage_manager.get_relative_path(task_db.source_url)
    target_rel = storage_manager.get_relative_path(task_db.target_url)
    result_rel = storage_manager.get_relative_path(task_db.result_url)
    
    # Convert to full URLs for the frontend using current BASE_URL
    source_url = storage_manager.get_full_url(source_rel)
    target_url = storage_manager.get_full_url(target_rel)
    result_url = storage_manager.get_full_url(result_rel)
    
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


async def validate_face_containment(file_url: str, file_type: str, task_id: str = None):
    """
    Strict validation using the primary InsightFace engine.
    If InsightFace fails to detect a face in an image, the task is aborted.
    """
    from .sse import update_task_progress
    from ..face_swap import FaceSwap
    import os
    
    # Notify start of validation
    if task_id:
        await update_task_progress(task_id, {
            "status": "validating",
            "message": f"Rigorous validation of {file_type} file...",
            "progress": 5 if file_type == "source" else 10
        })

    # Download the file
    file_path = urlparse(file_url).path.lstrip('/')
    file_data = storage_manager.download_file(file_path)
    
    if not file_data:
        error_msg = f"Could not download {file_type} file"
        if task_id: await update_task_progress(task_id, {"status": "failed", "message": error_msg})
        raise HTTPException(status_code=400, detail=error_msg)
    
    is_image = file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff'))
    is_video = file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mpg', '.mpeg', '.wmv', '.flv', '.webm'))

    # Initialize FaceSwap engine for rigorous validation
    model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'models', 'inswapper_128.onnx')
    if not os.path.exists(model_path): model_path = None
    engine = FaceSwap(model_path=model_path)

    if is_image:
        nparr = np.frombuffer(file_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(status_code=400, detail=f"Could not decode {file_type} image")
        
        # Priority 1: Use InsightFace Analyser if loaded
        has_faces = False
        if engine.analyser:
            faces = engine.analyser.get(img)
            has_faces = len(faces) > 0
            detection_method = "InsightFace"
        else:
            # Fallback to comprehensive if InsightFace is not available
            has_faces = detect_faces_for_validation(img)
            detection_method = "Comprehensive (CV2/Dlib)"
            
        if not has_faces:
            error_msg = f"No faces detected in {file_type} image using {detection_method}. Please upload a clear image containing a face."
            if task_id:
                await update_task_progress(task_id, {"status": "failed", "message": error_msg})
            raise HTTPException(status_code=400, detail=error_msg)
            
    elif is_video:
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_path.split('.')[-1]}") as temp_file:
            temp_file.write(file_data)
            temp_path = temp_file.name
        
        try:
            cap = cv2.VideoCapture(temp_path)
            ret, frame = cap.read()
            cap.release()
            os.unlink(temp_path)
            
            if not ret:
                raise HTTPException(status_code=400, detail=f"Could not read {file_type} video")
            
            # Check first frame with InsightFace
            has_faces = False
            if engine.analyser:
                faces = engine.analyser.get(frame)
                has_faces = len(faces) > 0
            else:
                has_faces = detect_faces_for_validation(frame)
                
            if not has_faces:
                warning_msg = f"Warning: {detection_method if engine.analyser else 'InsightFace'} could not detect a face in the first frame of {file_type} video. We will proceed, but accuracy may be low."
                if task_id:
                    await update_task_progress(task_id, {"status": "validating", "message": warning_msg})
        except Exception as e:
            if os.path.exists(temp_path): os.unlink(temp_path)
            raise HTTPException(status_code=400, detail=f"Error validating {file_type} video: {str(e)}")
    
    if task_id:
        await update_task_progress(task_id, {
            "status": "validating",
            "message": f"{file_type.capitalize()} verified with {detection_method if is_image and engine.analyser else 'Rigorous check'}.",
            "progress": 10 if file_type == "source" else 15
        })


@router.post("/tasks/", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest, db: Session = Depends(get_db)):
    """
    Create a new face swap task.
    Validation results are now pushed via SSE.
    """
    task_id = str(uuid4())
    
    # Initialize the SSE state immediately so the frontend can connect
    from .sse import update_task_progress
    await update_task_progress(task_id, {
        "status": "pending",
        "progress": 0,
        "message": "Task received, starting validation..."
    })

    # Validate files with SSE reporting
    await validate_face_containment(request.source_url, "source", task_id)
    await validate_face_containment(request.target_url, "target", task_id)
    
    # Create database task object
    db_task = TaskDB(
        external_id=task_id,
        source_url=storage_manager.get_relative_path(request.source_url),
        target_url=storage_manager.get_relative_path(request.target_url),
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
            
            # Update initial progress via SSE
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "processing",
                "progress": 5,
                "message": "Preparing task..."
            })
        
        # The cancellation flag is already initialized in create_task.
        # We don't need to reset it here, which would cause a race condition
        # if the user cancels the task before it reaches this point.
        
        # Close the database session to avoid issues with background tasks
        db.close()
        
        # Check for cancellation before processing
        with cancellation_lock:
            if active_tasks.get(task_id, {}).get('cancelled', False):
                from ..database import SessionLocal
                new_db = SessionLocal()
                try:
                    db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                    if db_task:
                        db_task.status = TaskStatus.CANCELLED
                        db_task.updated_at = datetime.utcnow()
                        new_db.commit()
                finally:
                    new_db.close()
                return
        
        # Import the synchronous function here to avoid circular imports
        from ..services.face_service import process_face_swap_sync
        # Run the intensive face swap operation in a separate thread
        result_url = await asyncio.to_thread(process_face_swap_sync, request.source_url, request.target_url, task_id)
        
        # Check for cancellation after processing
        with cancellation_lock:
            if active_tasks.get(task_id, {}).get('cancelled', False):
                from ..database import SessionLocal
                new_db = SessionLocal()
                try:
                    db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                    if db_task:
                        db_task.status = TaskStatus.CANCELLED
                        db_task.updated_at = datetime.utcnow()
                        new_db.commit()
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
            
            # Update progress via SSE
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "completed",
                "progress": 100,
                "message": "Task completed successfully",
                "result_url": storage_manager.get_full_url(result_url)
            })
        finally:
            new_db.close()
    
    except asyncio.CancelledError:
        from ..database import SessionLocal
        new_db = SessionLocal()
        try:
            db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
            if db_task:
                db_task.status = TaskStatus.CANCELLED
                db_task.updated_at = datetime.utcnow()
                new_db.commit()
            
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "cancelled",
                "progress": 0,
                "message": "Task was cancelled"
            })
        finally:
            new_db.close()
    except Exception as e:
        with cancellation_lock:
            is_cancelled = active_tasks.get(task_id, {}).get('cancelled', False)
        
        from ..database import SessionLocal
        new_db = SessionLocal()
        try:
            db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
            if db_task:
                if is_cancelled:
                    db_task.status = TaskStatus.CANCELLED
                else:
                    db_task.status = TaskStatus.FAILED
                    db_task.error_message = str(e)
                db_task.updated_at = datetime.utcnow()
                new_db.commit()
            
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "cancelled" if is_cancelled else "failed",
                "progress": 0,
                "message": f"Task failed: {str(e)}"
            })
        finally:
            new_db.close()
    
    finally:
        # DO NOT pop from active_tasks here. 
        # The worker thread (process_face_swap_sync) will pop it when it truly finishes,
        # ensuring the cancellation flag remains visible until the thread terminates.
        pass
