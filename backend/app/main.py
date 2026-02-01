from fastapi import FastAPI
from . import create_app
from .core.config import settings
from .database import engine
from .models import tasks  # Import models to register them with SQLAlchemy
from .models import settings as settings_model  # Import settings model

app = create_app()

def create_tables():
    """Create database tables on startup"""
    from .database import Base
    # Import all models to ensure they are registered with SQLAlchemy
    from .models import tasks  # noqa: F401
    from .models import settings as settings_model  # noqa: F401
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully!")
    except Exception as e:
        print(f"Error creating database tables: {e}")
        raise

# Create tables on startup
@app.on_event("startup")
def startup_event():
    create_tables()

@app.get("/")
async def root():
    return {"message": "Face Swap API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )