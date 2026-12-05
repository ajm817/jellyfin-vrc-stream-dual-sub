FROM python:3.11-slim

WORKDIR /app

# FFmpeg with libass is required only for the optional dual-subtitle VOD path.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY proxy.py .
COPY dual_subtitles.py .
COPY static/ ./static/

RUN mkdir -p /tmp/hls-cache && chmod 777 /tmp/hls-cache

EXPOSE 8000
CMD ["python", "proxy.py"]
