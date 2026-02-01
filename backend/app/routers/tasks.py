from fastapi import APIRouter, HTTPException, Depends, Query, Request
from ..core.i18n import _
from typing import List, Optional
from uuid import uuid4, UUID
from datetime import datetime, date
import asyncio
import cv2
import numpy as np
from urllib.parse import urlparse
import threading
import concurrent.futures
import math

from ..models.tasks import TaskCreateRequest, TaskResponse, Task, TaskStatus, TaskDB, TaskListResponse, get_china_time
from ..database import get_db, SessionLocal
from ..services.video_service import process_video_task
from ..utils.storage import storage_manager
from ..utils.face_utils import detect_faces_cv2, detect_faces_dlib, detect_faces_comprehensive, detect_faces_for_validation
from ..face_swap import FaceSwap
import os
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

# Global dictionary to track active asyncio tasks
active_tasks = {}
cancellation_lock = threading.Lock()

# Thread pool executor for running tasks
executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

router = APIRouter()


def validate_uuid(task_id: str) -> bool:
    """Validate if the given string is a valid UUID format"""
    try:
        UUID(task_id)
        return True
    except ValueError:
        return False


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
    
    # Handle thumbnail URLs
    source_thumbnail_url = storage_manager.get_full_url(task_db.source_thumbnail_url) if task_db.source_thumbnail_url else None
    target_thumbnail_url = storage_manager.get_full_url(task_db.target_thumbnail_url) if task_db.target_thumbnail_url else None
    result_thumbnail_url = storage_manager.get_full_url(task_db.result_thumbnail_url) if task_db.result_thumbnail_url else None
    
    return TaskResponse(
        id=str(task_db.external_id),
        source_url=source_url,
        target_url=target_url,
        result_url=result_url,
        source_thumbnail_url=source_thumbnail_url,
        target_thumbnail_url=target_thumbnail_url,
        result_thumbnail_url=result_thumbnail_url,
        status=TaskStatus(task_db.status) if task_db.status else TaskStatus.PENDING,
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
            "message": _('validating_files'),
            "progress": 5 if file_type == "source" else 10
        })

    # Download the file
    file_path = urlparse(file_url).path.lstrip('/')
    file_data = storage_manager.download_file(file_path)
    
    if not file_data:
        error_msg = _('download_failed', error=f"{'source' if file_type == 'source' else 'target'} file")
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
            raise HTTPException(status_code=400, detail=_('face_detection_error'))
        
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
            error_key = 'no_faces_source' if file_type == 'source' else 'no_faces_target'
            error_msg = _(error_key)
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
                raise HTTPException(status_code=400, detail=_('unsupported_format'))
            
            # Check first frame with InsightFace
            has_faces = False
            if engine.analyser:
                faces = engine.analyser.get(frame)
                has_faces = len(faces) > 0
            else:
                has_faces = detect_faces_for_validation(frame)
                
            if not has_faces:
                warning_msg = _('video_no_faces_warning')
                if task_id:
                    await update_task_progress(task_id, {"status": "validating", "message": warning_msg})
        except Exception as e:
            if os.path.exists(temp_path): os.unlink(temp_path)
            raise HTTPException(status_code=400, detail=_('task_failed', error=str(e)))
    
    if task_id:
        await update_task_progress(task_id, {
            "status": "validating",
            "message": _('validating_files'),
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
        "message": _('starting_swap')
    })

    # Validate files with SSE reporting
    await validate_face_containment(request.source_url, "source", task_id)
    await validate_face_containment(request.target_url, "target", task_id)
    
    # Extract first frame for video target
    target_thumbnail_url = None
    target_path = urlparse(request.target_url).path
    target_ext = target_path.lower().split('.')[-1]
    is_video = target_ext in ['mp4', 'avi', 'mov', 'mpg', 'mpeg', 'wmv', 'flv', 'webm']
    
    if is_video:
        try:
            from ..utils.video_utils import extract_first_frame_from_bytes
            target_rel_path = storage_manager.get_relative_path(request.target_url)
            target_data = storage_manager.download_file(target_rel_path)
            if target_data:
                frame_bytes = extract_first_frame_from_bytes(target_data, target_ext)
                if frame_bytes:
                    thumbnail_filename = f"thumb_{task_id}_target.jpg"
                    target_thumbnail_url = storage_manager.upload_file(frame_bytes, thumbnail_filename, "uploads")
        except Exception as e:
            print(f"Failed to extract target video thumbnail: {e}")
    
    # Create database task object
    db_task = TaskDB(
        external_id=task_id,
        source_url=storage_manager.get_relative_path(request.source_url),
        target_url=storage_manager.get_relative_path(request.target_url),
        target_thumbnail_url=target_thumbnail_url,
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
        raise HTTPException(status_code=404, detail="任务未找到")
    
    return get_task_response_from_db(db_task)


@router.get("/tasks/", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, description="Filter by status"),
    start_date: Optional[date] = Query(None, description="Filter by start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="Filter by end date (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    List all tasks with pagination and filtering
    """
    # Build base query
    query = db.query(TaskDB)
    
    # Apply status filter
    if status:
        try:
            status_enum = TaskStatus(status)
            query = query.filter(TaskDB.status == status_enum.value)
        except ValueError:
            pass  # Invalid status, ignore filter
    
    # Apply date range filter
    from ..models.tasks import CHINA_TZ
    if start_date:
        start_datetime = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=CHINA_TZ)
        query = query.filter(TaskDB.created_at >= start_datetime)
    if end_date:
        end_datetime = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=CHINA_TZ)
        query = query.filter(TaskDB.created_at <= end_datetime)
    
    # Get total count
    total = query.count()
    
    # Calculate pagination
    skip = (page - 1) * limit
    total_pages = math.ceil(total / limit) if total > 0 else 1
    
    # Get paginated results
    db_tasks = query.order_by(desc(TaskDB.created_at)).offset(skip).limit(limit).all()
    tasks = [get_task_response_from_db(task) for task in db_tasks]
    
    return TaskListResponse(
        tasks=tasks,
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages
    )


@router.put("/tasks/{task_id}/cancel", response_model=TaskResponse)
async def cancel_task(task_id: str, db: Session = Depends(get_db)):
    """
    Cancel a running task
    """
    db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="任务未找到")
    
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
            db_task.updated_at = get_china_time()
            db.commit()
    
    return get_task_response_from_db(db_task)


@router.post("/tasks/{task_id}/retry", response_model=TaskResponse)
async def retry_task(task_id: str, db: Session = Depends(get_db)):
    """
    Retry a failed or cancelled task by re-processing the same task (not creating a new one)
    """
    # Validate UUID format first
    if not validate_uuid(task_id):
        raise HTTPException(status_code=404, detail=f"任务ID格式无效: {task_id[:8] if len(task_id) > 8 else task_id}")
    
    db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id[:8]}")
    
    # Only allow retry for failed or cancelled tasks
    if db_task.status not in [TaskStatus.FAILED, TaskStatus.CANCELLED]:
        raise HTTPException(status_code=400, detail="只有失败或已取消的任务才能重试")
    
    # Check if source file exists
    if not db_task.source_url:
        raise HTTPException(status_code=404, detail="任务的源文件路径为空")
    source_exists = storage_manager.file_exists(db_task.source_url)
    if not source_exists:
        raise HTTPException(status_code=404, detail=f"源文件不存在: {db_task.source_url}")
    
    # Check if target file exists
    if not db_task.target_url:
        raise HTTPException(status_code=404, detail="任务的目标文件路径为空")
    target_exists = storage_manager.file_exists(db_task.target_url)
    if not target_exists:
        raise HTTPException(status_code=404, detail=f"目标文件不存在: {db_task.target_url}")
    
    # Get original source and target URLs
    source_url = storage_manager.get_full_url(db_task.source_url)
    target_url = storage_manager.get_full_url(db_task.target_url)
    
    # Reset the task status and clear previous result/error
    db_task.status = TaskStatus.PROCESSING
    db_task.error_message = None
    db_task.result_url = None
    db_task.result_thumbnail_url = None
    db_task.updated_at = get_china_time()
    db.commit()
    db.refresh(db_task)
    
    # Initialize the SSE state
    from .sse import update_task_progress
    await update_task_progress(task_id, {
        "status": "processing",
        "progress": 0,
        "message": _('starting_swap')
    })
    
    # Create request object for processing
    request = TaskCreateRequest(source_url=source_url, target_url=target_url)
    
    # Process the task in the background (using the same task_id)
    task_obj = asyncio.create_task(process_task(task_id, request, db))
    with cancellation_lock:
        active_tasks[task_id] = {'task_object': task_obj, 'cancelled': False}
    
    return get_task_response_from_db(db_task)


@router.post("/tasks/{task_id}/execute", response_model=TaskResponse)
async def execute_task(task_id: str, db: Session = Depends(get_db)):
    """
    Execute a pending task - start processing it
    """
    # Validate UUID format first
    if not validate_uuid(task_id):
        raise HTTPException(status_code=404, detail=f"任务ID格式无效: {task_id[:8] if len(task_id) > 8 else task_id}")
    
    db_task = db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id[:8]}")
    
    # Only allow execute for pending tasks
    if db_task.status != TaskStatus.PENDING:
        raise HTTPException(status_code=400, detail="只有待处理状态的任务才能执行")
    
    # Check if source file exists
    if not db_task.source_url:
        raise HTTPException(status_code=404, detail="任务的源文件路径为空")
    source_exists = storage_manager.file_exists(db_task.source_url)
    if not source_exists:
        raise HTTPException(status_code=404, detail=f"源文件不存在: {db_task.source_url}")
    
    # Check if target file exists
    if not db_task.target_url:
        raise HTTPException(status_code=404, detail="任务的目标文件路径为空")
    target_exists = storage_manager.file_exists(db_task.target_url)
    if not target_exists:
        raise HTTPException(status_code=404, detail=f"目标文件不存在: {db_task.target_url}")
    
    # Get source and target URLs
    source_url = storage_manager.get_full_url(db_task.source_url)
    target_url = storage_manager.get_full_url(db_task.target_url)
    
    # Initialize the SSE state
    from .sse import update_task_progress
    await update_task_progress(task_id, {
        "status": "processing",
        "progress": 0,
        "message": _('starting_swap')
    })
    
    # Create request object for processing
    request = TaskCreateRequest(source_url=source_url, target_url=target_url)
    
    # Process the task in the background
    task_obj = asyncio.create_task(process_task(task_id, request, db))
    with cancellation_lock:
        active_tasks[task_id] = {'task_object': task_obj, 'cancelled': False}
    
    # Update status to processing
    db_task.status = TaskStatus.PROCESSING
    db_task.updated_at = get_china_time()
    db.commit()
    db.refresh(db_task)
    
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
            db_task.updated_at = get_china_time()
            db.commit()
            
            # Update initial progress via SSE
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "processing",
                "progress": 5,
                "message": _('starting_swap')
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
                        db_task.updated_at = get_china_time()
                        new_db.commit()
                finally:
                    new_db.close()
                return
        
        # Import the synchronous function here to avoid circular imports
        from ..services.face_service import process_face_swap_sync
        # Extract settings from request
        settings = {
            'swap_intensity': request.swap_intensity,
            'quality': request.quality,
            'detection_threshold': request.detection_threshold,
            'gpu_acceleration': request.gpu_acceleration,
            'enable_face_enhancement': request.enable_face_enhancement,
            'preserve_original_colors': request.preserve_original_colors,
            'timeout': request.timeout
        }
        # Run the intensive face swap operation in a separate thread
        result_data = await asyncio.to_thread(process_face_swap_sync, request.source_url, request.target_url, task_id, None, settings)
        result_url = result_data.get("result_url")
        result_thumbnail_url = result_data.get("result_thumbnail_url")
        
        # Check for cancellation after processing
        with cancellation_lock:
            if active_tasks.get(task_id, {}).get('cancelled', False):
                from ..database import SessionLocal
                new_db = SessionLocal()
                try:
                    db_task = new_db.query(TaskDB).filter(TaskDB.external_id == task_id).first()
                    if db_task:
                        db_task.status = TaskStatus.CANCELLED
                        db_task.updated_at = get_china_time()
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
                db_task.result_thumbnail_url = result_thumbnail_url
                db_task.updated_at = get_china_time()
                new_db.commit()
            
            print(f"Task {task_id} completed successfully")
            
            # Update progress via SSE
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "completed",
                "progress": 100,
                "message": _('task_completed'),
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
                db_task.updated_at = get_china_time()
                new_db.commit()
            
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "cancelled",
                "progress": 0,
                "message": _('task_cancelled')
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
                db_task.updated_at = get_china_time()
                new_db.commit()
            
            from .sse import update_task_progress
            await update_task_progress(task_id, {
                "status": "cancelled" if is_cancelled else "failed",
                "progress": 0,
                "message": _('task_cancelled') if is_cancelled else _('task_failed', error=str(e))
            })
        finally:
            new_db.close()
    
    finally:
        # DO NOT pop from active_tasks here. 
        # The worker thread (process_face_swap_sync) will pop it when it truly finishes,
        # ensuring the cancellation flag remains visible until the thread terminates.
        pass
