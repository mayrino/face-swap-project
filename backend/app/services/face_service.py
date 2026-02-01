import asyncio
from typing import Optional
import cv2
import numpy as np
from urllib.parse import urlparse
from ..face_swap import FaceSwap
from ..utils.storage import storage_manager
from ..database import get_db
from ..models.tasks import TaskDB, TaskStatus
from ..core.i18n import _
from sqlalchemy.orm import Session
from .video_service import extract_frames, reconstruct_video
import threading


def process_face_swap_sync(source_url: str, target_url: str, task_id: str = None, db_session: Session = None, settings: dict = None) -> dict:
    """
    Synchronous face swap operation supporting both images and videos
    
    Args:
        source_url: URL to source image containing face to swap
        target_url: URL to target image/video containing face to replace
        task_id: ID of the task for cancellation checking
        db_session: Database session
        settings: Processing settings dict with keys:
            - swap_intensity: int (0-100)
            - quality: str ('low', 'medium', 'high')
            - detection_threshold: float (0.1-0.9)
            - gpu_acceleration: bool
            - enable_face_enhancement: bool
            - preserve_original_colors: bool
            - timeout: int (seconds)
        
    Returns:
        Dictionary with result_url and optionally result_thumbnail_url
    """
    # Default settings if not provided
    if settings is None:
        settings = {}
    
    swap_intensity = settings.get('swap_intensity', 80)
    quality = settings.get('quality', 'medium')
    detection_threshold = settings.get('detection_threshold', 0.5)
    gpu_acceleration = settings.get('gpu_acceleration', True)
    enable_face_enhancement = settings.get('enable_face_enhancement', True)
    preserve_original_colors = settings.get('preserve_original_colors', False)
    
    print(f"Processing face swap: {source_url} -> {target_url}")
    print(f"Settings: intensity={swap_intensity}, quality={quality}, threshold={detection_threshold}, gpu={gpu_acceleration}, enhancement={enable_face_enhancement}, preserve_colors={preserve_original_colors}")
    
    # Import here to avoid circular imports
    from ..routers.tasks import active_tasks, cancellation_lock
    from ..routers.sse import update_task_progress_sync
    
    # helper function to update progress via SSE
    def set_progress(progress: int, message: str, status: str = "processing"):
        if task_id:
            update_task_progress_sync(task_id, {
                "status": status,
                "progress": progress,
                "message": message
            })

    def check_cancellation():
        if task_id:
            with cancellation_lock:
                task_info = active_tasks.get(task_id)
                if task_info and task_info.get('cancelled', False):
                    print(f"Task {task_id} was cancelled")
                    raise asyncio.CancelledError("Task cancelled")

    try:
        # Initial progress
        set_progress(5, _('initializing_engine'))
        check_cancellation()
        
        # Determine if target is image or video
        target_path = urlparse(target_url).path
        target_ext = target_path.lower().split('.')[-1]
        is_video = target_ext in ['mp4', 'avi', 'mov', 'mpg', 'mpeg', 'wmv', 'flv', 'webm']
        
        # Initialize face swap engine with model path
        import os
        # Look for model in the backend root models directory
        model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'models', 'inswapper_128.onnx')
        if not os.path.exists(model_path):
            print(f"Model not found at {model_path}, using basic face swap")
            model_path = None
        
        check_cancellation()
        face_swapper = FaceSwap(
            model_path=model_path, 
            use_gpu=gpu_acceleration, 
            detection_threshold=detection_threshold,
            swap_intensity=swap_intensity,
            quality=quality,
            enable_face_enhancement=enable_face_enhancement,
            preserve_original_colors=preserve_original_colors
        )
        check_cancellation()
        
        # Download source file from storage
        source_data = storage_manager.download_file(urlparse(source_url).path.lstrip('/'))
        if not source_data:
            raise ValueError(_('download_failed', error='source file'))
        
        check_cancellation()
        
        # Convert source data to OpenCV image
        source_nparr = np.frombuffer(source_data, np.uint8)
        source_img = cv2.imdecode(source_nparr, cv2.IMREAD_COLOR)
        
        if source_img is None:
            raise ValueError(_('decode_failed', error='source image'))
        
        # Detect faces in source image
        set_progress(10, _('detecting_faces'))
        check_cancellation()
        source_faces = face_swapper.detect_faces(source_img)
        print(f"Detected {len(source_faces)} faces in source image")
        
        if len(source_faces) == 0:
            raise ValueError(_('no_faces_source'))
        
        check_cancellation()
        
        if is_video:
            # Process video target
            print("Processing video target...")
            set_progress(15, _('downloading_target'))
            check_cancellation()
            
            # Download target video file
            target_data = storage_manager.download_file(urlparse(target_url).path.lstrip('/'))
            if not target_data:
                raise ValueError(_('download_failed', error='target video'))
            
            check_cancellation()
            
            # Save target video temporarily
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{target_ext}") as temp_target:
                temp_target.write(target_data)
                temp_target_path = temp_target.name
            
            try:
                # Get video info to validate duration
                set_progress(20, _('analyzing_video'))
                check_cancellation()
                from ..utils.video_utils import get_video_info, extract_audio, merge_audio_with_video
                video_info = get_video_info(temp_target_path)
                duration = video_info['duration']
                
                if duration > 15:
                    raise ValueError(_('video_too_long'))
                
                check_cancellation()
                
                # Extract audio from original video if present
                original_audio_path = None
                try:
                    check_cancellation()
                    audio_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.aac')
                    audio_temp.close()
                    original_audio_path = extract_audio(temp_target_path, audio_temp.name)
                    check_cancellation()
                    if original_audio_path:
                        print("Original audio extracted successfully")
                    else:
                        print("No audio found in original video")
                except Exception as e:
                    print(f"Could not extract audio: {e}")
                
                check_cancellation()
                
                # Extract frames from target video
                with tempfile.TemporaryDirectory() as temp_dir:
                    print(f"Extracting frames from video...")
                    set_progress(25, _('extracting_frames'))
                    check_cancellation()
                    frame_paths = extract_frames(temp_target_path, temp_dir, cancellation_callback=check_cancellation)
                    
                    total_frames = len(frame_paths)
                    print(f"Processing {total_frames} frames...")
                    
                    # Process each frame
                    for i, frame_path in enumerate(frame_paths):
                        # Check for cancellation during processing
                        check_cancellation()
                        
                        # High-accuracy progress reporting: 25% to 85% range for frames
                        progress = 25 + int((i / total_frames) * 60)
                        set_progress(progress, _('processing_frames', current=i+1, total=total_frames))
                        
                        print(f"Processing frame {i+1}/{total_frames}")
                        
                        # Load frame
                        frame = cv2.imread(frame_path)
                        if frame is None:
                            print(f"Warning: Could not read frame {frame_path}")
                            continue
                        
                        # Detect faces in the frame
                        target_faces = face_swapper.detect_faces(frame)
                        
                        # Perform face swap on frame if faces are detected
                        if len(target_faces) > 0:
                            try:
                                swapped_frame = face_swapper.swap_faces(source_img, frame)
                                # Save swapped frame with verification
                                success = cv2.imwrite(frame_path, swapped_frame)
                                if not success:
                                    print(f"Warning: Could not write processed frame {frame_path}")
                            except ValueError as e:
                                print(f"Error swapping faces in frame {i+1}: {e}")
                                # Keep original frame if swap fails
                                continue
                        else:
                            print(f"No faces detected in frame {i+1}, keeping original")
                    
                    # Check for cancellation before video reconstruction
                    check_cancellation()
                    
                    # Create output video from processed frames
                    result_filename = f"result_{abs(hash(source_url + target_url)) % 1000000}_temp.mp4"
                    result_path = os.path.join(os.path.dirname(temp_target_path), result_filename)
                    
                    fps = video_info.get('fps', 30)  # Use original FPS or default to 30
                    print(f"Reconstructing video with FPS: {fps}")
                    set_progress(85, _('reconstructing_video'))
                    reconstruct_video(temp_dir, fps, result_path, cancellation_callback=check_cancellation)
                    
                    # Check for cancellation after reconstruction
                    check_cancellation()
                    
                    # Verify that the result video was created successfully
                    if not os.path.exists(result_path):
                        raise ValueError(_('task_failed', error='reconstruction failed'))
                    print(f"Video reconstruction completed successfully: {result_path}")
                    
                    # If original audio exists, merge it with the processed video
                    final_result_path = result_path
                    if original_audio_path:
                        print("Merging audio with processed video...")
                        set_progress(90, _('merging_audio'))
                        final_result_filename = f"result_{abs(hash(source_url + target_url)) % 1000000}.mp4"
                        final_result_path = os.path.join(os.path.dirname(temp_target_path), final_result_filename)
                        try:
                            final_result_path = merge_audio_with_video(result_path, original_audio_path, final_result_path)
                            print(f"Audio merged successfully: {final_result_path}")
                        except Exception as e:
                            print(f"Could not merge audio: {e}, using video without audio")
                            final_result_path = result_path
                    
                    # Check for cancellation before uploading result
                    check_cancellation()
                    
                    # Upload the final result video to storage
                    set_progress(95, _('uploading_result'))
                    with open(final_result_path, 'rb') as f:
                        result_bytes = f.read()
                    
                    result_filename_final = os.path.basename(final_result_path)
                    result_url = storage_manager.upload_file(result_bytes, result_filename_final, "results")
                    
                    # Extract first frame from result video as thumbnail
                    result_thumbnail_url = None
                    try:
                        from ..utils.video_utils import extract_first_frame
                        frame_bytes = extract_first_frame(final_result_path)
                        if frame_bytes:
                            thumbnail_filename = f"thumb_result_{abs(hash(source_url + target_url)) % 1000000}.jpg"
                            result_thumbnail_url = storage_manager.upload_file(frame_bytes, thumbnail_filename, "results")
                    except Exception as e:
                        print(f"Failed to extract result video thumbnail: {e}")
                    
            finally:
                # Clean up temporary files
                if os.path.exists(temp_target_path):
                    os.unlink(temp_target_path)
                # Clean up temporary result if different from final
                temp_result_path = os.path.join(os.path.dirname(temp_target_path), f"result_{abs(hash(source_url + target_url)) % 1000000}_temp.mp4")
                if 'final_result_path' in locals() and os.path.exists(temp_result_path) and temp_result_path != final_result_path:
                    os.unlink(temp_result_path)
                # Clean up audio temp file if it exists
                if 'original_audio_path' in locals() and original_audio_path and os.path.exists(original_audio_path):
                    os.unlink(original_audio_path)
            
            return {"result_url": result_url, "result_thumbnail_url": result_thumbnail_url}
        else:
            # Process image target
            print("Processing image target...")
            set_progress(30, _('downloading_target'))
            check_cancellation()
            
            # Download target file from storage
            target_data = storage_manager.download_file(urlparse(target_url).path.lstrip('/'))
            if not target_data:
                raise ValueError(_('download_failed', error='target image'))
            
            # Convert target data to OpenCV image
            target_nparr = np.frombuffer(target_data, np.uint8)
            target_img = cv2.imdecode(target_nparr, cv2.IMREAD_COLOR)
            
            if target_img is None:
                raise ValueError(_('decode_failed', error='target image'))
            
            print(f"Source image shape: {source_img.shape}, Target image shape: {target_img.shape}")
            
            # Detect faces in target image
            set_progress(50, _('detecting_faces'))
            target_faces = face_swapper.detect_faces(target_img)
            print(f"Detected {len(target_faces)} faces in target image")
            
            if len(target_faces) == 0:
                raise ValueError(_('no_faces_target'))
            
            # Perform face swap
            set_progress(70, _('processing_frames', current=1, total=1))
            result_img = face_swapper.swap_faces(source_img, target_img)
            
            # Check if result image is valid
            if result_img is None:
                raise ValueError(_('task_failed', error='face swap failed'))
            
            # Encode result image
            set_progress(85, _('encoding_result'))
            encode_success, result_encoded = cv2.imencode('.jpg', result_img)
            if not encode_success or result_encoded is None:
                raise ValueError(_('face_detection_error'))
            
            result_bytes = result_encoded.tobytes()
            
            # Upload result to storage
            set_progress(95, _('uploading_result'))
            result_filename = f"result_{abs(hash(source_url + target_url)) % 1000000}.jpg"
            result_url = storage_manager.upload_file(result_bytes, result_filename, "results")
            
            return {"result_url": result_url, "result_thumbnail_url": None}
    finally:
        # The thread itself should clean up its entry in active_tasks if it's the last one
        # to ensure the cancellation flag stays as long as the thread is alive
        if task_id:
            with cancellation_lock:
                # Only pop if it hasn't been popped by someone else
                # Actually, pop is safe
                active_tasks.pop(task_id, None)


async def process_face_swap(source_url: str, target_url: str, task_id: str = None) -> dict:
    """
    Process face swap operation
    
    Args:
        source_url: URL to source image/video containing face to swap
        target_url: URL to target image/video containing face to replace
        task_id: ID of the task for cancellation checking
        
    Returns:
        Dictionary with result_url and optionally result_thumbnail_url
    """
    # Note: This function would typically receive db_session from the caller
    # For this implementation, we're focusing on the core face swap logic
    print(f"Processing face swap: {source_url} -> {target_url}")
    
    # Call the synchronous function which handles both image and video targets
    result_data = process_face_swap_sync(source_url, target_url, task_id, None)
    return result_data


def validate_media_file(file_path: str) -> bool:
    """
    Validate if the media file is suitable for face swapping
    
    Args:
        file_path: Path to the media file
        
    Returns:
        True if valid, False otherwise
    """
    # In actual implementation, this would check:
    # - File format
    # - File size
    # - Quality of faces in the image/video
    # - Other constraints
    
    valid_extensions = ['.jpg', '.jpeg', '.png', '.mp4', '.avi', '.mov', '.mpg', '.mpeg']
    file_ext = file_path.lower()
    for ext in valid_extensions:
        if file_ext.endswith(ext):
            return True
    
    return False


async def download_file(url: str, destination_path: str) -> bool:
    """
    Download a file from URL to destination path
    
    Args:
        url: Source URL
        destination_path: Local path to save the file
        
    Returns:
        True if successful, False otherwise
    """
    # Download file from storage (either local or MinIO)
    parsed_url = urlparse(url)
    file_path = parsed_url.path.lstrip('/')
    file_data = storage_manager.download_file(file_path)
    
    if file_data:
        with open(destination_path, 'wb') as f:
            f.write(file_data)
        return True
    
    return False