# Face Swap Project

## Setup with Conda

This project uses a conda environment named `face-swap-env` and implements a face swap solution with simplified architecture for initial development:

- **Backend**: FastAPI + OpenCV DNN + Simplified Roop/SimSwap approach + OpenCV/ffmpeg
- **Database**: PostgreSQL for task state storage
- **Storage**: MinIO/S3 for file storage
- **Asynchronous Processing**: Celery/Redis for background tasks
- **Frontend**: Vue.js with Pinia for state management

The implementation starts with image-based face swapping and will be extended to video processing.

## System Architecture

The application follows a microservices architecture with the following components:

- **API Gateway**: FastAPI handles REST API requests
- **Face Detection & Analysis**: InsightFace for face detection and landmark extraction
- **Face Swapping**: Integration with SimSwap/Roop models for face replacement
- **Video Processing**: OpenCV and ffmpeg for video frame manipulation
- **Task Queue**: Celery with Redis backend for processing long-running tasks
- **Data Persistence**: PostgreSQL for structured data, MinIO for unstructured media files

Follow these steps to set up the project:

### 1. Create and Setup Conda Environment

Run the setup script to create the conda environment and install all dependencies:

```bash
# change to backend as current work directory
cd backend
./setup_conda_env.sh
```

Alternatively, you can manually create the environment:

```bash
# change to backend as current work directory
# Create the conda environment
conda env create -f environment.yml

# Activate the environment
conda activate face-swap-env

# Install additional packages if needed
pip install -r requirements.txt
```

### 2. Running the Backend Server

To start the backend server:

```bash
./start_server.sh
```

Or manually:

```bash
conda activate face-swap-env
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 3. Running in Development Mode

To run the full development environment with all services:

```bash
# First, make sure dependencies are running
./start_dev_dependencies.sh

# Then run the full development stack
./start_dev_full.sh
```

This will start:
- Backend API server on http://localhost:8000
- Frontend development server on http://localhost:3000
- PostgreSQL database on http://localhost:5432
- Redis for Celery and caching on http://localhost:6379
- MinIO for file storage on http://localhost:9000
- Celery worker for background tasks

To run just the frontend and backend (without separate database/storage services):

```bash
./run_dev.sh
```

### 5. Using Docker

To run the complete project with Docker (from project root):

```bash
docker compose up --build
```

This will start all services:
- Frontend on http://localhost:3000
- Backend API on http://localhost:8000
- Redis for caching and Celery broker
- Celery workers for background tasks
- PostgreSQL for data persistence
- MinIO for file storage

Note: The docker-compose.yml in the root directory builds from the backend and frontend subdirectories.

## Model Downloads

The application will automatically download the required SimSwap model (inswapper_128.onnx) during the Docker build process. If running locally without Docker, you can manually download the models using:

```bash
python download_models.py
```

### 6. Activating the Environment

To activate the conda environment in your terminal:

```bash
conda activate face-swap-env
```

To deactivate:

```bash
conda deactivate
```

## Project Structure

```
face-swap-project/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── face_swap.py
│   │   ├── models/
│   │   ├── routers/
│   │   ├── core/
│   │   ├── services/
│   │   └── utils/
│   ├── celery_app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── docker-compose.yml
├── frontend/
├── environment.yml
├── setup_conda_env.sh
├── start_server.sh
└── README.md
```