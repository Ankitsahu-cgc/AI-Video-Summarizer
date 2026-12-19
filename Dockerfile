FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 app
WORKDIR /srv/app
COPY pyproject.toml README.md LICENSE ./
COPY videosummarizer ./videosummarizer
RUN python -m pip install --no-cache-dir '.[media]'
USER app
EXPOSE 8000
CMD ["uvicorn", "videosummarizer.api:app", "--host", "0.0.0.0", "--port", "8000"]
