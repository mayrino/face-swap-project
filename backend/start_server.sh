#!/bin/bash

# Script to start the face swap backend server in conda environment
# Navigate to the backend directory
# under the backend directory, run the following commands

# Activate the conda environment
echo "Activating conda environment: face-swap-env"

# Initialize conda for bash shell if needed
# 这个语句就像是在告诉你的Shell："嘿，我要用Conda了，请帮我设置好所有Conda需要的东西。"
eval "$(conda shell.bash hook)" 2>/dev/null || true


conda activate face-swap-env



# Start the FastAPI server
echo "Starting Face Swap API server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload