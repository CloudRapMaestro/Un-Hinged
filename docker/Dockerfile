# docker/Dockerfile
FROM python:3.9-slim

# Install system dependencies for OCR, spaCy, etc.
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    libssl-dev \
    wget \
    tesseract-ocr \
    libtesseract-dev \
    && rm -rf /var/lib/apt/lists/*

# Add apt-get instructions to install libGL and other OpenCV dependencies
RUN apt-get update && \
    apt-get install -y libgl1 libglib2.0-0 libsm6 libxrender1 libxext6 && \
    rm -rf /var/lib/apt/lists/*

# Install ADB into container
RUN apt-get update && apt-get install -y \
    adb \
    # plus any other dependencies
    && rm -rf /var/lib/apt/lists/*

# Make work directoy
WORKDIR /app

# Create images directory for screenshots
RUN mkdir -p images
COPY app/requirements.txt requirements.txt

COPY .env .env

# Install all Python dependencies (numpy is now in requirements.txt for proper dependency resolution)
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ /app/

# Copy template images if they exist (heart1.png, like2.jpeg, dislike.jpeg)
# These help detect UI elements for accurate button clicking

# Download spaCy English model
RUN python -m spacy download en_core_web_sm

EXPOSE 8000

# Note: Run with: docker run --add-host=host.docker.internal:host-gateway my-ocr-bot
CMD ["bash", "-c", "adb start-server && python main.py"]