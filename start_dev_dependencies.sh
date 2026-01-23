#!/bin/bash

# Script to start development dependencies (PostgreSQL, Redis, MinIO) using Docker Compose

echo "Starting development dependencies..."

# Start PostgreSQL, Redis, and MinIO using docker-compose

docker compose up -d postgres redis minio

if [ $? -eq 0 ]; then
    echo "Development dependencies started successfully!"
    echo "PostgreSQL: localhost:5432"
    echo "Redis: localhost:6379"
    echo "MinIO: localhost:9000 (console: localhost:9001)"
    echo ""
    echo "To stop the services, please run: docker compose down"
else
    echo "Failed to start development dependencies"
    exit 1
fi