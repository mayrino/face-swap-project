import os
import uuid
from typing import Optional
from io import BytesIO
from minio import Minio
from minio.error import S3Error
from ..core.config import settings


class StorageManager:
    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE.lower()
        
        # Ensure local upload directory exists
        if self.storage_type != 'minio':
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            os.makedirs(settings.RESULT_DIR, exist_ok=True)
        
        if self.storage_type == 'minio':
            self.minio_client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE
            )
            
            # 尝试创建bucket（如果不存在）
            try:
                if not self.minio_client.bucket_exists(settings.MINIO_BUCKET_NAME):
                    self.minio_client.make_bucket(settings.MINIO_BUCKET_NAME)
            except S3Error as e:
                print(f"Error initializing MinIO bucket: {e}")
    
    def upload_file(self, file_data: bytes, filename: str = None, folder: str = "") -> str:
        """上传文件并返回URL"""
        if not filename:
            ext = ".tmp"
            filename = f"{uuid.uuid4()}{ext}"
        else:
            ext = os.path.splitext(filename)[1]
        
        filepath = f"{folder}/{filename}" if folder else filename
        
        if self.storage_type == 'minio':
            # 使用MinIO上传
            file_obj = BytesIO(file_data)
            self.minio_client.put_object(
                settings.MINIO_BUCKET_NAME,
                filepath,
                file_obj,
                len(file_data),
                content_type=self._get_content_type(filename)
            )
            # 返回预签名URL
            return self.minio_client.presigned_get_object(
                settings.MINIO_BUCKET_NAME,
                filepath
            )
        else:
            # 使用本地存储
            # Determine the correct directory based on the folder parameter
            if folder == 'uploads':
                base_dir = settings.UPLOAD_DIR
            elif folder == 'results':
                base_dir = settings.RESULT_DIR
            else:
                base_dir = settings.UPLOAD_DIR  # Default to upload dir
            
            # Store file directly in the appropriate directory
            full_path = os.path.join(base_dir, filename)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            with open(full_path, 'wb') as f:
                f.write(file_data)
            
            # Return the relative path for database storage (without domain)
            if folder == 'results':
                return f"results/{filename}"
            else:
                return f"uploads/{filename}"
    
    def download_file(self, file_path: str) -> Optional[bytes]:
        """下载文件内容"""
        if self.storage_type == 'minio':
            try:
                response = self.minio_client.get_object(settings.MINIO_BUCKET_NAME, file_path)
                return response.read()
            except S3Error:
                return None
        else:
            # Determine the correct directory based on the file_path
            if file_path.startswith('results/'):
                # File is in results directory
                actual_file_path = file_path[len('results/'):]  # Remove results/ prefix
                base_dir = settings.RESULT_DIR
            elif file_path.startswith('uploads/'):
                # File is in uploads directory
                actual_file_path = file_path[len('uploads/'):]  # Remove uploads/ prefix
                base_dir = settings.UPLOAD_DIR
            else:
                # Assume it's in uploads directory by default
                actual_file_path = file_path
                base_dir = settings.UPLOAD_DIR
            
            full_path = os.path.join(base_dir, actual_file_path)
            if os.path.exists(full_path):
                with open(full_path, 'rb') as f:
                    return f.read()
            return None
    
    def delete_file(self, file_path: str) -> bool:
        """删除文件"""
        if self.storage_type == 'minio':
            try:
                self.minio_client.remove_object(settings.MINIO_BUCKET_NAME, file_path)
                return True
            except S3Error:
                return False
        else:
            # Determine the correct directory based on the file_path
            if file_path.startswith('results/'):
                # File is in results directory
                actual_file_path = file_path[len('results/'):]  # Remove results/ prefix
                base_dir = settings.RESULT_DIR
            elif file_path.startswith('uploads/'):
                # File is in uploads directory
                actual_file_path = file_path[len('uploads/'):]  # Remove uploads/ prefix
                base_dir = settings.UPLOAD_DIR
            else:
                # Assume it's in uploads directory by default
                actual_file_path = file_path
                base_dir = settings.UPLOAD_DIR
            
            full_path = os.path.join(base_dir, actual_file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
                return True
            return False
    
    def file_exists(self, file_path: str) -> bool:
        """检查文件是否存在"""
        if not file_path:
            return False
        
        if self.storage_type == 'minio':
            try:
                self.minio_client.stat_object(settings.MINIO_BUCKET_NAME, file_path)
                return True
            except S3Error:
                return False
        else:
            # Determine the correct directory based on the file_path
            if file_path.startswith('results/'):
                actual_file_path = file_path[len('results/'):]
                base_dir = settings.RESULT_DIR
            elif file_path.startswith('uploads/'):
                actual_file_path = file_path[len('uploads/'):]
                base_dir = settings.UPLOAD_DIR
            else:
                actual_file_path = file_path
                base_dir = settings.UPLOAD_DIR
            
            full_path = os.path.join(base_dir, actual_file_path)
            return os.path.exists(full_path)
    
    def _get_content_type(self, filename: str) -> str:
        """根据文件扩展名获取内容类型"""
        ext = os.path.splitext(filename)[1].lower()
        content_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.mp4': 'video/mp4',
            '.avi': 'video/x-msvideo',
            '.mov': 'video/quicktime',
            '.mkv': 'video/x-matroska'
        }
        return content_types.get(ext, 'application/octet-stream')
    
    def get_full_url(self, relative_path: str) -> str:
        """Convert relative path to full URL based on current environment settings"""
        if not relative_path:
            return ""
        if relative_path.startswith('http'):
            return relative_path
            
        if self.storage_type == 'minio':
            try:
                # Generate a presigned URL for MinIO
                return self.minio_client.presigned_get_object(
                    settings.MINIO_BUCKET_NAME,
                    relative_path
                )
            except Exception as e:
                print(f"Error generating presigned URL: {e}")
                return relative_path
        
        return f"{settings.BASE_URL}/{relative_path.lstrip('/')}"
    
    def get_relative_path(self, url: str) -> str:
        """Extract relative path from a full URL by removing BASE_URL"""
        if not url:
            return ""
        if url.startswith(settings.BASE_URL):
            # Remove BASE_URL and the following slash if present
            relative = url[len(settings.BASE_URL):]
            return relative.lstrip('/')
        return url


# 创建全局存储实例
storage_manager = StorageManager()