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

# Check if conda command is available
if ! command -v conda &> /dev/null; then
    echo "Error: conda command not found. Please install Anaconda or Miniconda first."
    echo "Visit https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html for installation instructions."
    docker-compose down
    exit 1
fi

# Check if face-swap-env environment exists
if ! conda env list | grep -q "^face-swap-env "; then
    echo "Error: conda environment 'face-swap-env' not found."
    echo "Please run 'setup_conda_env.sh' in the backend directory, before running this script to create the environment."
    docker-compose down
    exit 1
fi

# Activate conda environment and start the backend
echo "Activating conda environment: face-swap-env"

# Initialize conda for the shell session
eval "$(conda shell.bash hook)"

conda activate face-swap-env

if [ $? -ne 0 ]; then
    echo "Error: Could not activate 'face-swap-env' conda environment. Please make sure you have run setup_conda_env.sh in the backend directory before running this script."
    # Stop the docker-compose services
    docker-compose down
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
    
    docker-compose down
    exit 1
fi

# Start Celery worker in the background
echo "Starting Celery worker..."

# Ensure conda environment is activated
# Initialize conda for the shell session
# 这个语句就像是在告诉你的Shell："嘿，我要用Conda了，请帮我设置好所有Conda需要的东西。"
eval "$(conda shell.bash hook)"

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
   
    docker-compose down
    exit 1
fi

# Start frontend development server in the background
echo "Starting frontend development server..."

cd ../frontend
yarn install  # Install frontend dependencies if not already installed
yarn dev &
FRONTEND_PID=$!

# Check if frontend started successfully
if kill -0 $FRONTEND_PID 2>/dev/null; then
    echo "Frontend development server started successfully on PID $FRONTEND_PID"
else
    echo "Failed to start frontend development server"
    # Kill backend and Celery if frontend failed
    kill $BACKEND_PID 2>/dev/null
    kill $CELERY_WORKER_PID 2>/dev/null
 
    docker-compose down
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
    
    cd ..
    docker-compose down
    echo "All services stopped."
    exit 0
}

# Set up signal trapping
trap cleanup INT TERM

# Wait for all processes
wait $BACKEND_PID $CELERY_WORKER_PID $FRONTEND_PID