from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.settings import UserSettingsDB, UserSettingsRequest, UserSettingsResponse

router = APIRouter()


@router.get("/settings/", response_model=UserSettingsResponse)
async def get_settings(user_id: str = "default", db: Session = Depends(get_db)):
    """Get user settings"""
    settings = db.query(UserSettingsDB).filter(UserSettingsDB.user_id == user_id).first()
    
    if not settings:
        # Return default settings if none exist
        return UserSettingsResponse(
            swapIntensity=80,
            quality="medium",
            detectionThreshold=0.5,
            autoDownload=False,
            emailNotification=False,
            gpuAcceleration=True,
            saveLocation="local",
            language="en",
            enableFaceEnhancement=True,
            preserveOriginalColors=False,
            timeout=300,
            updatedAt=None
        )
    
    return UserSettingsResponse(
        swapIntensity=settings.swap_intensity,
        quality=settings.quality,
        detectionThreshold=settings.detection_threshold,
        autoDownload=settings.auto_download,
        emailNotification=settings.email_notification,
        gpuAcceleration=settings.gpu_acceleration,
        saveLocation=settings.save_location,
        language=settings.language,
        enableFaceEnhancement=settings.enable_face_enhancement,
        preserveOriginalColors=settings.preserve_original_colors,
        timeout=settings.timeout,
        updatedAt=settings.updated_at
    )


@router.put("/settings/", response_model=UserSettingsResponse)
async def update_settings(
    settings_request: UserSettingsRequest,
    user_id: str = "default",
    db: Session = Depends(get_db)
):
    """Update user settings"""
    settings = db.query(UserSettingsDB).filter(UserSettingsDB.user_id == user_id).first()
    
    if not settings:
        # Create new settings if none exist
        settings = UserSettingsDB(
            user_id=user_id,
            swap_intensity=settings_request.swapIntensity,
            quality=settings_request.quality,
            detection_threshold=settings_request.detectionThreshold,
            auto_download=settings_request.autoDownload,
            email_notification=settings_request.emailNotification,
            gpu_acceleration=settings_request.gpuAcceleration,
            save_location=settings_request.saveLocation,
            language=settings_request.language,
            enable_face_enhancement=settings_request.enableFaceEnhancement,
            preserve_original_colors=settings_request.preserveOriginalColors,
            timeout=settings_request.timeout
        )
        db.add(settings)
    else:
        # Update existing settings
        settings.swap_intensity = settings_request.swapIntensity
        settings.quality = settings_request.quality
        settings.detection_threshold = settings_request.detectionThreshold
        settings.auto_download = settings_request.autoDownload
        settings.email_notification = settings_request.emailNotification
        settings.gpu_acceleration = settings_request.gpuAcceleration
        settings.save_location = settings_request.saveLocation
        settings.language = settings_request.language
        settings.enable_face_enhancement = settings_request.enableFaceEnhancement
        settings.preserve_original_colors = settings_request.preserveOriginalColors
        settings.timeout = settings_request.timeout
    
    db.commit()
    db.refresh(settings)
    
    return UserSettingsResponse(
        swapIntensity=settings.swap_intensity,
        quality=settings.quality,
        detectionThreshold=settings.detection_threshold,
        autoDownload=settings.auto_download,
        emailNotification=settings.email_notification,
        gpuAcceleration=settings.gpu_acceleration,
        saveLocation=settings.save_location,
        language=settings.language,
        enableFaceEnhancement=settings.enable_face_enhancement,
        preserveOriginalColors=settings.preserve_original_colors,
        timeout=settings.timeout,
        updatedAt=settings.updated_at
    )


@router.delete("/settings/")
async def reset_settings(user_id: str = "default", db: Session = Depends(get_db)):
    """Reset user settings to defaults"""
    settings = db.query(UserSettingsDB).filter(UserSettingsDB.user_id == user_id).first()
    
    if settings:
        db.delete(settings)
        db.commit()
    
    return {"message": "Settings reset to defaults"}
