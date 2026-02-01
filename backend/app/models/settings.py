from pydantic import BaseModel
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text
from ..database import Base as SQLAlchemyBase


# UTC+8 timezone (Asia/Shanghai)
CHINA_TZ = timezone(timedelta(hours=8))


def get_china_time():
    """Get current datetime in UTC+8 (China timezone)"""
    return datetime.now(CHINA_TZ)


class UserSettingsDB(SQLAlchemyBase):
    __tablename__ = "user_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True, default="default")
    swap_intensity = Column(Integer, default=80)
    quality = Column(String(20), default="medium")
    detection_threshold = Column(Float, default=0.5)
    auto_download = Column(Boolean, default=False)
    email_notification = Column(Boolean, default=False)
    gpu_acceleration = Column(Boolean, default=True)
    save_location = Column(String(20), default="local")
    language = Column(String(10), default="en")
    enable_face_enhancement = Column(Boolean, default=True)
    preserve_original_colors = Column(Boolean, default=False)
    timeout = Column(Integer, default=300)
    created_at = Column(DateTime(timezone=True), default=get_china_time)
    updated_at = Column(DateTime(timezone=True), default=get_china_time, onupdate=get_china_time)


class UserSettingsRequest(BaseModel):
    swapIntensity: int = 80
    quality: str = "medium"
    detectionThreshold: float = 0.5
    autoDownload: bool = False
    emailNotification: bool = False
    gpuAcceleration: bool = True
    saveLocation: str = "local"
    language: str = "en"
    enableFaceEnhancement: bool = True
    preserveOriginalColors: bool = False
    timeout: int = 300


class UserSettingsResponse(BaseModel):
    swapIntensity: int
    quality: str
    detectionThreshold: float
    autoDownload: bool
    emailNotification: bool
    gpuAcceleration: bool
    saveLocation: str
    language: str
    enableFaceEnhancement: bool
    preserveOriginalColors: bool
    timeout: int
    updatedAt: Optional[datetime] = None

    class Config:
        from_attributes = True
