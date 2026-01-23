#!/bin/bash

# Script to run the face swap project in development mode

echo "Starting Face Swap Project in Development Mode"

# Check if conda command is available
if ! command -v conda &> /dev/null; then
    echo "Error: conda command not found. Please install Anaconda or Miniconda first."
    echo "Visit https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html for installation instructions."
    exit 1
fi

# Check if face-swap-env environment exists
if ! conda env list | grep -q "^face-swap-env "; then
    echo "Error: conda environment 'face-swap-env' not found."
    echo "Please run 'cd backend && ./setup_conda_env.sh' from the project root directory to create the environment first."
    exit 1
fi

# Activate conda environment
echo "Activating conda environment: face-swap-env"

# Initialize conda for the shell session
# 这个语句就像是在告诉你的Shell："嘿，我要用Conda了，请帮我设置好所有Conda需要的东西。"
eval "$(conda shell.bash hook)"

conda activate face-swap-env

if [ $? -ne 0 ]; then
    echo "Error: Could not activate 'face-swap-env' conda environment. Please make sure you have run setup_conda_env.sh in the backend directory before running this script."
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

# Return to project root and start frontend development server in the background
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