from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict
import uuid
from ..core.config import settings
from ..utils.storage import storage_manager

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
    
    # Generate unique filename
    file_extension = file.filename.split(".")[-1]
    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
    
    # Upload file using storage manager
    file_url = storage_manager.upload_file(content, unique_filename, "uploads")
    
    return {
        "filename": unique_filename,
        "original_filename": file.filename,
        "file_size": len(content),
        "content_type": file.content_type,
        "url": file_url
    }