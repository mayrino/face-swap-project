#!/bin/bash

# Complete script to start the full development environment

echo "Starting Complete Face Swap Development Environment"

# First start the dependencies
echo "Starting development dependencies (PostgreSQL, Redis, MinIO)..."

docker-compose up -d postgres redis minio

# Wait for services to start
echo "Waiting for services to start..."
sleep 10

# Check if services are running
if [ "$(docker-compose ps -q postgres | wc -l)" -eq 0 ] || [ "$(docker-compose ps postgres | grep -c 'Up')" -eq 0 ]; then
    echo "PostgreSQL failed to start"
    exit 1
fi

if [ "$(docker-compose ps -q redis | wc -l)" -eq 0 ] || [ "$(docker-compose ps redis | grep -c 'Up')" -eq 0 ]; then
    echo "Redis failed to start"
    exit 1
fi

if [ "$(docker-compose ps -q minio | wc -l)" -eq 0 ] || [ "$(docker-compose ps minio | grep -c 'Up')" -eq 0 ]; then
    echo "MinIO failed to start"
    exit 1
fi

echo "Development dependencies started successfully!"

# Activate conda environment and start the backend
echo "Activating conda environment: face-swap-env"
source $(conda info --base)/etc/profile.d/conda.sh
conda activate face-swap-env

if [ $? -ne 0 ]; then
    echo "Error: Could not activate conda environment. Please make sure you have run setup_conda_env.sh first."
    # Stop the docker-compose services
    docker compose down
    exit 1
fi

echo "Conda environment activated successfully"

# Start the backend server in the background
echo "Starting backend server..."

cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Give the backend some time to start
sleep 5

# Check if backend started successfully
if kill -0 $BACKEND_PID 2>/dev/null; then
    echo "Backend server started successfully on PID $BACKEND_PID"
else
    echo "Failed to start backend server"
    
    docker  compose down
    exit 1
fi

# Start Celery worker in the background
echo "Starting Celery worker..."

source $(conda info --base)/etc/profile.d/conda.sh
conda activate face-swap-env
cd backend
celery -A celery_app.celery_app worker --loglevel=info --concurrency=1 &
CELERY_WORKER_PID=$!

# Give Celery worker some time to start
sleep 3

# Check if Celery worker started successfully
if kill -0 $CELERY_WORKER_PID 2>/dev/null; then
    echo "Celery worker started successfully on PID $CELERY_WORKER_PID"
else
    echo "Failed to start Celery worker"
    kill $BACKEND_PID 2>/dev/null
   
    docker compose down
    exit 1
fi

# Start frontend development server in the background
echo "Starting frontend development server..."

cd frontend
npm install  # Install frontend dependencies if not already installed
npm run dev &
FRONTEND_PID=$!

# Check if frontend started successfully
if kill -0 $FRONTEND_PID 2>/dev/null; then
    echo "Frontend development server started successfully on PID $FRONTEND_PID"
else
    echo "Failed to start frontend development server"
    # Kill backend and Celery if frontend failed
    kill $BACKEND_PID 2>/dev/null
    kill $CELERY_WORKER_PID 2>/dev/null
 
    docker compose down
    exit 1
fi

echo "==========================================="
echo "All services started successfully!"
echo "Development Environment is ready:"
echo "  - Backend API: http://localhost:8000"
echo "  - Frontend: http://localhost:3000"
echo "  - PostgreSQL: localhost:5432"
echo "  - Redis: localhost:6379"
echo "  - MinIO: localhost:9000"
echo "  - MinIO Console: http://localhost:9001"
echo "==========================================="
echo ""
echo "Press Ctrl+C to stop all services"

# Function to handle cleanup on exit
cleanup() {
    echo ""
    echo "Stopping all services..."
    kill $BACKEND_PID $CELERY_WORKER_PID $FRONTEND_PID 2>/dev/null
    backend
    docker-compose down
    echo "All services stopped."
    exit 0
}

# Set up signal trapping
trap cleanup INT TERM

# Wait for all processes
wait $BACKEND_PID $CELERY_WORKER_PID $FRONTEND_PID