# The demo server (serve.py) with the MSSQL driver. The database runs in its own container.
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pymssql==2.3.* tzdata
COPY . .
# Listen on every interface inside the container; compose publishes it on this computer only.
ENV ISYS_HOST=0.0.0.0 PYTHONUNBUFFERED=1
EXPOSE 8190
CMD ["python", "serve.py"]
