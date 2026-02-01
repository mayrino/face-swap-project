from fastapi import FastAPI, Request
from .core.config import settings
from .core.i18n import set_language
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os



def create_app():
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION
    )
    
    # Add i18n middleware
    @app.middleware("http")
    async def i18n_middleware(request: Request, call_next):
        accept_language = request.headers.get("accept-language", "en")
        set_language(accept_language)
        response = await call_next(request)
        return response
    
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
    from .models import settings as settings_model  # noqa: F401
    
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
    from .routers import settings as settings_router
    app.include_router(upload.router, prefix="/api/v1", tags=["upload"])
    app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])
    app.include_router(settings_router.router, prefix="/api/v1", tags=["settings"])
    # SSE router with /api/v1 prefix
    app.include_router(sse.router, prefix="/api/v1", tags=["sse"])
    
    return app