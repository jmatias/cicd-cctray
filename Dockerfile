FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1

COPY gh-cctray-python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY gh-cctray-python/gh_cctray ./gh_cctray

# default config path inside the container
ENV CONFIG_PATH=/etc/gh-cctray/config.yaml

EXPOSE 8080
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8080", "gh_cctray.app:app"]
