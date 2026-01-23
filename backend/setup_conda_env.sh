#!/bin/bash

# Script to create and setup conda environment for face swap project
set -e  # Exit on any error

echo "Setting up conda environment: face-swap-env"

# Ensure conda is initialized
if ! command -v conda &> /dev/null; then
    echo "Error: conda is not installed or not in PATH"
    exit 1
fi

# Initialize conda for bash shell if needed
# 这个语句就像是在告诉你的Shell："嘿，我要用Conda了，请帮我设置好所有Conda需要的东西。"
eval "$(conda shell.bash hook)" 2>/dev/null || true

# Create conda environment with Python 3.10
if conda env list | grep -q "^face-swap-env "; then
    echo "Environment face-swap-env already exists. Updating..."
    conda env update -n face-swap-env -f environment.yml --prune
else
    echo "Creating new conda environment: face-swap-env"
    conda env create -n face-swap-env -f environment.yml
fi

# Activate the environment and install packages
echo "Activating conda environment: face-swap-env"
#source $(conda info --base)/etc/profile.d/conda.sh
conda activate face-swap-env

# Install packages from requirements.txt
echo "Installing additional packages from requirements.txt"
pip install -r requirements.txt

echo "Conda environment setup complete!"
echo "To activate this environment in the future, run: conda activate face-swap-env"