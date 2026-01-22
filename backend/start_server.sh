#!/bin/bash

# Script to start the face swap backend server in conda environment
# Navigate to the backend directory
# under the backend directory, run the following commands

# Activate the conda environment
echo "Activating conda environment: face-swap-env"
conda activate face-swap-env



# Start the FastAPI server
echo "Starting Face Swap API server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload