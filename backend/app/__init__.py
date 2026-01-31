from fastapi import FastAPI
from .core.config import settings
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os



def create_app():
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, replace with specific origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
   
    
    # Ensure models are imported to register with SQLAlchemy
    from .models import tasks  # noqa: F401
    
    # Mount static directories
    import os
    from pathlib import Path
    
    # Get the backend root directory (go up one level from app module)
    backend_root = Path(__file__).parent.parent  # Go from app/__init__.py to backend/
    
    # Create uploads and results directories if they don't exist
    uploads_path = backend_root / "uploads"
    results_path = backend_root / "results"
    uploads_path.mkdir(exist_ok=True)
    results_path.mkdir(exist_ok=True)
    
    # Mount static file directories
    app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")
    app.mount("/results", StaticFiles(directory=str(results_path)), name="results")
    
    # 导入并注册路由
    from .routers import upload, tasks, sse
    app.include_router(upload.router, prefix="/api/v1", tags=["upload"])
    app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])
    # SSE router without /api/v1 prefix - frontend calls /sse/history directly
    app.include_router(sse.router, tags=["sse"])
    
    return app