from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict
import uuid
import cv2
import numpy as np
import tempfile
import os
from ..core.config import settings
from ..utils.storage import storage_manager
from ..utils.face_utils import detect_faces_cv2, detect_faces_dlib, detect_faces_comprehensive, detect_faces_for_validation
from ..utils.video_utils import get_video_info
from ..face_swap import FaceSwap
import os

router = APIRouter()


@router.post("/upload/")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload media file
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "video/mp4", "video/avi", "video/mov", "video/mpeg"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    # Read file content
    content = await file.read()
    
    # Check if the file contains faces if it's an image
    if file.content_type.startswith('image/'):
        # Decode the image
        nparr = np.frombuffer(content, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is not None:
            # Use validation-specific face detection for consistency with actual processing
            has_faces = detect_faces_for_validation(img)
            
            # Check if any faces were detected
            if not has_faces:
                raise HTTPException(status_code=400, detail="No faces detected in the uploaded image. Please upload an image containing a face.")
            else:
                print(f"Faces detected in image using comprehensive detection")
        else:
            raise HTTPException(status_code=400, detail="Could not decode the uploaded image.")
    
    # For video files, we'll just check if they can be opened
    elif file.content_type.startswith('video/'):
        # For now, we'll just check if we can read the first frame
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # Check video duration
            video_info = get_video_info(temp_path)
            duration = video_info['duration']
            
            # Check if video duration exceeds 15 seconds
            if duration > 15:
                os.unlink(temp_path)
                raise HTTPException(status_code=400, 
                                  detail=f"Video duration ({duration:.2f}s) exceeds the maximum allowed length of 15 seconds. Please use video editing software to split long videos into 15-second segments.")
            
            cap = cv2.VideoCapture(temp_path)
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                os.unlink(temp_path)
                raise HTTPException(status_code=400, detail="Could not read frames from the uploaded video.")
            
            # Use validation-specific face detection for consistency with actual processing
            has_faces = detect_faces_for_validation(frame)
            
            # Check if any faces were detected
            if not has_faces:
                print(f"No faces detected in the first frame of the video. Video processing will continue but face swap may fail if no faces appear in other frames.")
            else:
                print(f"Faces detected in video first frame using comprehensive detection")
            
            os.unlink(temp_path)
        except Exception as e:
            os.unlink(temp_path)
            raise HTTPException(status_code=400, detail=f"Error processing video file: {str(e)}")
    
    # Generate unique filename
    file_extension = file.filename.split(".")[-1]
    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
    
    # Upload file using storage manager (now returns relative path)
    relative_path = storage_manager.upload_file(content, unique_filename, "uploads")
    
    # Get full URL for frontend display
    full_url = storage_manager.get_full_url(relative_path)
    
    return {
        "filename": unique_filename,
        "original_filename": file.filename,
        "file_size": len(content),
        "content_type": file.content_type,
        "url": full_url,
        "relative_path": relative_path
    }