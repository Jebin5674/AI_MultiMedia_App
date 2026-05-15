# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Install system dependencies (ffmpeg is required for moviepy)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Copy requirements and install them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Create necessary folders for data persistence
RUN mkdir -p temp_storage chroma_db

# Expose port 8000
EXPOSE 8000

# Command to run the application
CMD ["python", "-m", "app.main"]