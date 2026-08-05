FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 3500
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3500/health')" || exit 1
CMD ["gunicorn", "--bind", "0.0.0.0:3500", "--workers", "2", "--timeout", "120", "app:app"]
