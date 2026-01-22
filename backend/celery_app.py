from celery import Celery
from .app.core.config import settings

# Create Celery instance
celery_app = Celery(__name__)

# Configure Celery
celery_app.conf.broker_url = settings.CELERY_BROKER_URL
celery_app.conf.result_backend = settings.CELERY_RESULT_BACKEND

# Import tasks (will be created separately)
try:
    from .app.tasks import process_face_swap_task
except ImportError:
    # Tasks module may not exist yet
    pass

# Auto-discover tasks
celery_app.autodiscover_tasks(['app'])

if __name__ == '__main__':
    celery_app.start()