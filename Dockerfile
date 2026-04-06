FROM python:3.11-slim
LABEL maintainer="jfarfan@ejemplo.com"
LABEL description="TikTok Video Downloader - convierte TikTok a MP4"
LABEL version="1.0.0"
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 5000
CMD ["python", "app.py"]
