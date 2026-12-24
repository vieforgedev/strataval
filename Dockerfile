FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copy only MIT-safe runtime application files (zero third-party pip deps)
COPY core/ ./core/
COPY web/ ./web/
COPY server.py ./server.py
COPY LICENSE ./LICENSE

# Run as non-root user
RUN useradd --create-home --shell /usr/sbin/nologin appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import os, urllib.request; p=os.environ.get('PORT','10000'); urllib.request.urlopen(f'http://127.0.0.1:{p}/health', timeout=3)"

CMD ["sh", "-c", "python server.py --host 0.0.0.0 --port ${PORT:-10000}"]
