import asyncio
from typing import Optional
import cv2
import numpy as np
from urllib.parse import urlparse
from ..face_swap import FaceSwap
from ..utils.storage import storage_manager
from ..database import get_db
from ..models.tasks import TaskDB, TaskStatus
from sqlalchemy.orm import Session


def process_face_swap_sync(source_url: str, target_url: str, db_session: Session = None) -> str:
    """
    Synchronous face swap operation (simplified for images)
    
    Args:
        source_url: URL to source image containing face to swap
        target_url: URL to target image containing face to replace
        db_session: Database session
        
    Returns:
        URL to the result image
    """
    print(f"Processing face swap: {source_url} -> {target_url}")
    
    # Initialize face swap engine with model path
    import os
    # Look for model in the backend root models directory
    model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'models', 'inswapper_128.onnx')
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}, using basic face swap")
        model_path = None
    face_swapper = FaceSwap(model_path=model_path)
    
    # Download source and target files from storage
    source_data = storage_manager.download_file(urlparse(source_url).path.lstrip('/'))
    target_data = storage_manager.download_file(urlparse(target_url).path.lstrip('/'))
    
    if not source_data or not target_data:
        raise ValueError("Failed to download source or target file")
    
    # Convert data to OpenCV images
    source_nparr = np.frombuffer(source_data, np.uint8)
    target_nparr = np.frombuffer(target_data, np.uint8)
    source_img = cv2.imdecode(source_nparr, cv2.IMREAD_COLOR)
    target_img = cv2.imdecode(target_nparr, cv2.IMREAD_COLOR)
    
    if source_img is None or target_img is None:
        raise ValueError("Failed to decode source or target image")
    
    print(f"Source image shape: {source_img.shape}, Target image shape: {target_img.shape}")
    
    # Detect faces before swapping
    source_faces = face_swapper.detect_faces(source_img)
    target_faces = face_swapper.detect_faces(target_img)
    
    print(f"Detected {len(source_faces)} faces in source image and {len(target_faces)} faces in target image")
    
    if len(source_faces) == 0:
        raise ValueError("No faces detected in source image")
    if len(target_faces) == 0:
        raise ValueError("No faces detected in target image")
    
    # Perform face swap
    result_img = face_swapper.swap_faces(source_img, target_img)
    
    # Check if result image is valid
    if result_img is None:
        raise ValueError("Face swap resulted in None image")
    
    # Encode result image
    _, result_encoded = cv2.imencode('.jpg', result_img)
    if result_encoded is None:
        raise ValueError("Failed to encode result image")
    
    result_bytes = result_encoded.tobytes()
    
    # Upload result to storage
    result_filename = f"result_{abs(hash(source_url + target_url)) % 1000000}.jpg"
    result_url = storage_manager.upload_file(result_bytes, result_filename, "results")
    
    return result_url


async def process_face_swap(source_url: str, target_url: str) -> str:
    """
    Process face swap operation
    
    Args:
        source_url: URL to source image/video containing face to swap
        target_url: URL to target image/video containing face to replace
        
    Returns:
        URL to the result image/video
    """
    # Note: This function would typically receive db_session from the caller
    # For this implementation, we're focusing on the core face swap logic
    print(f"Processing face swap: {source_url} -> {target_url}")
    
    # Actually call the synchronous function for image processing
    # Pass None for db_session as it's not used in the current implementation
    result_url = process_face_swap_sync(source_url, target_url, None)
    return result_url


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