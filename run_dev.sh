#!/bin/bash

# Script to run the face swap project in development mode

echo "Starting Face Swap Project in Development Mode"

# Activate conda environment
echo "Activating conda environment: face-swap-env"

conda activate face-swap-env

if [ $? -ne 0 ]; then
    echo "Error: Could not activate conda environment. Please make sure you have run backend/setup_conda_env.sh first."
    exit 1
fi

echo "Conda environment activated successfully"

# Start the backend server in the background
echo "Starting backend server..."
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Give the backend some time to start
sleep 3

# Check if backend started successfully
if kill -0 $BACKEND_PID 2>/dev/null; then
    echo "Backend server started successfully on PID $BACKEND_PID"
else
    echo "Failed to start backend server"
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
    # Kill backend if frontend failed
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo "Both servers started successfully!"
echo "Backend API: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID