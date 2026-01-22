FROM continuumio/miniconda3

WORKDIR /app

# Copy environment file
COPY environment.yml .

# Create conda environment
RUN conda env create -f environment.yml

# Make RUN commands use the new environment
SHELL ["/bin/bash", "-c"]
RUN source activate face-swap-env && python --version

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    cmake \
    libdlib-dev \
    libopenblas-dev \
    liblapack-dev \
    libjpeg-dev \
    zlib1g-dev \
    ffmpeg \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy and install requirements using conda environment
COPY requirements.txt .
RUN /opt/conda/envs/face-swap-env/bin/pip install --no-cache-dir -r requirements.txt

COPY . .

# Download models during build
RUN python download_models.py

# Download OpenCV face detection models if they don't exist
RUN wget -O opencv_face_detector_uint8.pb https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20180205_fp16/opencv_face_detector_uint8.pb || echo "Could not download opencv_face_detector_uint8.pb"
RUN wget -O opencv_face_detector.pbtxt https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/opencv_face_detector.pbtxt || echo "Could not download opencv_face_detector.pbtxt"

# Activate environment and expose port
ENV PATH /opt/conda/envs/face-swap-env/bin:$PATH

EXPOSE 8000

CMD ["bash", "-c", "source activate face-swap-env && uvicorn app.main:app --host 0.0.0.0 --port 8000"]